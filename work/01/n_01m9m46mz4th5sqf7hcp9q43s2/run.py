"""Rebuild evidence in the offline runner from the city's archived JSON tables."""
import csv
import hashlib
import json
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

OUT = Path('/out')


def read_tables():
    with open('sources.tsv') as f:
        index = {r['sha256']: r for r in csv.DictReader(f, delimiter='\t')}
    tables = {}
    for item in json.loads(Path('/inputs/manifest.json').read_text()):
        digest = item['sha256']
        raw = (Path('/inputs') / digest).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == digest
        assert index[digest]['query'] == item['canonicalId']
        if index[digest]['table'] == 'rates':
            # Page 20 is read manually. Verify the archived edition without a PDF parser.
            assert raw.startswith(b'%PDF-')
            tables['rates'] = raw
            continue
        data = json.loads(raw)
        args = parse_qs(urlsplit(item['canonicalId']).query)
        assert isinstance(data, list) and 0 < len(data) < int(args['$limit'][0])
        tables[index[digest]['table']] = data
    assert len(tables) == len(index)
    return tables


def cents(value):
    amount = Decimal(value) * 100
    assert amount == int(amount)
    return int(amount)


def money(n):
    return f'{n / 100:.2f}'


def export(name, rows):
    with (OUT / name).open('w', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def save(result):
    (OUT / 'result.json').write_text(json.dumps(result, sort_keys=True, indent=2) + '\n')


data = read_tables()

contracts = {r['contract_no']: r for r in data['contracts']}
assert len(contracts) == len(data['contracts']) == 6
orders, vouchers, commodity = data['orders'], data['vouchers'], data['lines']
assert all(r['department_code'] == 'LIB' and r['project_team_constituent'] == 'Prime Contractor'
           for r in contracts.values())
assert all(r['department_code'] == 'LIB' and r['purchase_order'].isdigit()
           and len(r['purchase_order']) == 12 and r['contract_number'] in contracts
           and not cents(r['vouchers_pending']) and not cents(r['vouchers_pending_retainage'])
           for r in vouchers + orders)
assert all(r['sub_object'] == 'Electronic Collection-LIB Only' for r in orders)


def fiscal_key(r):
    return r['contract_number'], r['purchase_order'], r['fiscal_year']


def by_year(rows):
    totals = defaultdict(int)
    for r in rows:
        totals[fiscal_key(r)] += cents(r['vouchers_paid'])
    return totals


book = by_year(orders)
assert book == by_year(vouchers)
# Join to the commodity register only where each base PO has a single line.
lines = {(r['agreement_no'], r['purchase_order']): r for r in commodity}
assert len(lines) == len(commodity) and all(len(k[1]) == 10 for k in lines)
paid, outstanding, keys = defaultdict(int), defaultdict(int), defaultdict(set)
for r in orders:
    k = r['contract_number'], r['purchase_order'][:10]
    assert lines[k]['po_dt'][:10] == r['purchase_order_date'][:10]
    keys[k].add(r['purchase_order'])
    paid[k] += cents(r['vouchers_paid'])
    outstanding[k] += cents(r['encumbrance_balance'])
assert set(lines) == set(paid)
for contract, row in contracts.items():
    p = sum(v for (cid, _), v in paid.items() if cid == contract)
    b = sum(v for (cid, _), v in outstanding.items() if cid == contract)
    assert p == cents(row['pmt_amt']) and b == cents(row['consumed_amt'])
    assert p + b + cents(row['remaining_amt']) == cents(row['agreed_amt'])

export('vouchers.csv', [dict(contract=r['contract_number'], po=r['purchase_order'], fy=r['fiscal_year'],
                             voucher=r['voucher'], updated=r['data_as_of'][:10], paid=r['vouchers_paid'])
                        for r in vouchers])

def line_total(rows):
    return sum(cents(row['encumbered_amount']) for row in rows)


def final_balance(rows):
    return sum(cents(row['vouchers_paid']) + cents(row['encumbrance_balance']) for row in rows)


details = []
for k, line in sorted(lines.items()):
    value = cents(line['encumbered_amount'])
    diff = value - paid[k] - outstanding[k]
    details.append(dict(contract=k[0], order=k[1], date=line['po_dt'][:10], line=line['purchase_order_line'],
                        payment_keys=' '.join(sorted(keys[k])), commodity=money(value), paid=money(paid[k]),
                        open=money(outstanding[k]), gap=money(diff)))
export('orders.csv', details)
summary = []
for cid, row in sorted(contracts.items()):
    face = line_total(r for k, r in lines.items() if k[0] == cid)
    amount = cents(row['agreed_amt'])
    book_value = cents(row['pmt_amt']) + cents(row['consumed_amt'])
    summary.append(dict(contract=cid, supplier=row['prime_contractor'], ceiling=amount,
                        commodity=face, paid=cents(row['pmt_amt']), open=cents(row['consumed_amt']),
                        gap=face-book_value, commodity_minus_award=face-amount, unused=amount-book_value))

# An exploratory rate selected from the large residual. Is it unique among Library POs?
def grouped(records, field):
    result = defaultdict(list)
    for r in records:
        if len(r['purchase_order']) in (10, 12) and r['purchase_order'].isdigit():
            result[r[field], r['purchase_order'][:10]].append(r)
    return result


def markup(value, rate='0.08625'):
    return int((Decimal(value) * Decimal(rate)).quantize(Decimal(1), rounding=ROUND_HALF_UP))


pool = grouped(data['controlpo'], 'contract_number')
other = grouped(data['controllines'], 'agreement_no')
assert lines.keys() <= pool.keys() & other.keys()
control = defaultdict(int, {'matches_0.085': 0, 'matches_0.0875': 0})
replications = []
for k in sorted(pool.keys() & other.keys()):
    group, register = pool[k], other[k]
    value = final_balance(group)
    face = line_total(register)
    if k in lines:
        assert value == paid[k] + outstanding[k]
        assert face == cents(lines[k]['encumbered_amount'])
        continue
    control['joined'] += 1
    if len(register) != 1 or value <= 0 or face <= 0:
        continue
    day = register[0]['po_dt'][:10]
    if any(r['purchase_order_date'][:10] != day or cents(r['vouchers_pending'])
           or cents(r['vouchers_pending_retainage']) for r in group):
        continue
    control['eligible'] += 1
    if day == lines['1000020535', '0000687815']['po_dt'][:10]:
        control['same_day'] += 1
    if '2023-04-01' <= day <= '2023-06-30':
        control['quarter'] += 1
        if face - value == markup(value) and face > value:
            control['quarter_rate'] += 1
    for alt in ('0.085', '0.0875'):
        if face - value == markup(value, alt) and face > value:
            control['matches_' + alt] += 1
    delta = face - value
    if delta == 0:
        control['equal'] += 1
    elif delta < 0:
        control['lower'] += 1
    else:
        control['higher'] += 1
        if delta == markup(value):
            control['rate_matches'] += 1
            replications.append(dict(contract=k[0], order=k[1], date=day, paid_open=money(value),
                                     commodity=money(face), gap=money(delta)))
            if day == lines['1000020535', '0000687815']['po_dt'][:10]:
                control['rate_same_day'] += 1
control['po_only'] = len(pool.keys() - other.keys())
control['commodity_only'] = len(other.keys() - pool.keys())
control['excluded_unnumbered_rows'] = len(data['controlpo']) - sum(map(len, pool.values()))
if replications:
    export('rate_matches.csv', replications)
gaps = [d for d in details if cents(d['gap'])]
for d in gaps:
    d['matches_rate'] = cents(d['gap']) == markup(cents(d['paid']) + cents(d['open']))
save(dict(unit='USD cents except decimal text in order records', contracts=summary, residuals=gaps,
          control=dict(control), order_count=len(lines), order_keys=len({r["purchase_order"] for r in orders}),
          fiscal_cells=len(book), voucher_rows=len(vouchers), distinct_vouchers=len({r['voucher'] for r in vouchers}),
          paid_cents=sum(paid.values()), outstanding_cents=sum(outstanding.values()),
          no_extra_paid=all(c['unused'] >= 0 for c in summary)))
# Diverging bars show the comparison on the same scale without truncating a dollar axis.
case = next(c for c in summary if c['contract'] == '1000020535')
a, b = case['commodity_minus_award'], -case['unused']
assert a > 0 > b
scale = max(abs(a), abs(b)) * 1.1
pieces = ['<svg xmlns="http://www.w3.org/2000/svg" width="1060" height="480" viewBox="0 0 1060 480" role="img">',
          '<title>How the library order totals compare to the award</title>',
          '<rect width="1060" height="480" fill="#fbfaf7"/>',
          '<g font-family="Arial, sans-serif" fill="#142e33">',
          '<text x="42" y="58" font-size="34" font-weight="bold">Two ways to read the same library license</text>',
          f'<text x="42" y="100" font-size="22">OverDrive · Contract {case["contract"]} · Recorded award ${case["ceiling"]/100:,.0f}</text>',
          '<path d="M534 153V363" stroke="#839798" stroke-width="2"/>',
          '<text x="534" y="144" text-anchor="middle" font-size="18">Award</text>']
for y, label, val, color in [(215, 'Order lines', a, '#ac5628'), (330, 'Paid plus open orders', b, '#087562')]:
    width = abs(val) * 400 / scale
    x = 534 if val > 0 else 534 - width
    pieces.extend([f'<rect x="{x:.2f}" y="{y-29}" width="{width:.2f}" height="36" rx="3" fill="{color}"/>',
                   f'<text x="42" y="{y-20}" font-size="22">{label}</text>',
                   f'<text x="42" y="{y+16}" font-size="25" font-weight="bold" fill="{color}">${abs(val)/100:,.2f} {"above" if val>0 else "below"}</text>'])
pieces += ['<path d="M42 389H1018" stroke="#bdcdce"/>',
           f'<text x="42" y="433" font-size="22">Two orders account for the ${case["gap"]/100:,.2f} gap. The ledger shows no excess payment.</text>',
           '</g></svg>']
(OUT / 'chart.svg').write_text('\n'.join(pieces))
