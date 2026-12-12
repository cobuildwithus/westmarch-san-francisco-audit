"""Rebuild evidence in the offline runner from the city's archived JSON tables."""
import csv
import hashlib
import json
from collections import defaultdict
from datetime import date
from decimal import Decimal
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


def chart(title, subtitle, rows, foot, color='#087562'):
    """Each row contains a label, proportional length, and exact value."""
    height = 205 + 53 * len(rows)
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1060 {height}" width="1060" height="{height}" role="img">',
           f'<title>{title}</title><rect width="1060" height="{height}" fill="#fbfaf7"/>',
           '<g font-family="Arial, sans-serif" fill="#142e33">',
           f'<text x="36" y="51" font-size="31" font-weight="bold">{title}</text>',
           f'<text x="36" y="88" font-size="20">{subtitle}</text>']
    for i, (label, fraction, value) in enumerate(rows):
        y = 143 + i * 53
        assert 0 <= fraction <= 1
        svg += [f'<text x="36" y="{y}" font-size="21">{label}</text>',
                f'<rect x="305" y="{y-20}" width="490" height="22" rx="3" fill="#e0e8e6"/>',
                f'<rect x="305" y="{y-20}" width="{490*fraction:.2f}" height="22" rx="3" fill="{color}"/>',
                f'<text x="1023" y="{y}" text-anchor="end" font-size="21" font-weight="bold">{value}</text>']
    svg += [f'<path d="M36 {height-70}h987" stroke="#ccd4d5"/>',
            f'<text x="36" y="{height-32}" font-size="18">{foot}</text>', '</g></svg>']
    (OUT / 'chart.svg').write_text('\n'.join(svg))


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

dates = {(r['contract_number'], r['purchase_order']): r['purchase_order_date'][:10] for r in orders}
assert all(dates[fiscal_key(r)[:2]] == r['purchase_order_date'][:10] for r in orders)
assert all(r['post_date_original'][:10] == r['po_dt'][:10] for r in commodity)
assert all(cents(r['vouchers_paid']) > 0 for r in vouchers)


def period_end(row):
    return row['fiscal_year'] + '-06-30'


def early(row):
    return period_end(row) < dates[fiscal_key(row)[:2]]


def amount(rows):
    return sum(cents(r['vouchers_paid']) for r in rows)


def summarize(rows):
    return dict(lines=len(rows), vouchers=len({r['voucher'] for r in rows}),
                base_orders=len({r['purchase_order'][:10] for r in rows}),
                order_keys=len({r['purchase_order'] for r in rows}), paid_cents=amount(rows))


by_order = defaultdict(list)
by_contract = defaultdict(list)
for r in vouchers:
    by_order[fiscal_key(r)[:2]].append(r)
    by_contract[r['contract_number']].append(r)
before = [r for r in vouchers if early(r)]
updated = [r for r in vouchers if r['data_as_of'][:10] < dates[fiscal_key(r)[:2]]]
periods = []
for (cid, key, fy), value in sorted(book.items()):
    po = dates[cid, key]
    rows = [r for r in by_order[cid, key] if r['fiscal_year'] == fy]
    prior = [r for r in rows if r['data_as_of'][:10] < po]
    periods.append(dict(contract=cid, po_key=key, date=po, fiscal_year=fy, amount=money(value),
                        earlier_fy=int(early(rows[0])), earlier_updates=money(amount(prior)),
                        lines=len(rows), first_update=min(r['data_as_of'][:10] for r in rows),
                        last_update=max(r['data_as_of'][:10] for r in rows)))
export('periods.csv', periods)

pairs = []
for supplier in sorted({c['prime_contractor'] for c in contracts.values()}):
    series = sorted((c for c in contracts.values() if c['prime_contractor'] == supplier),
                    key=lambda c: c['term_start_date'])
    for left, right in zip(series, series[1:]):
        old, new = left['contract_no'], right['contract_no']
        start, end = right['term_start_date'][:10], left['term_end_date'][:10]
        d = (date.fromisoformat(end) - date.fromisoformat(start)).days + 1
        newer = min(day for (cid, _), day in dates.items() if cid == new)
        last_old = max(day for (cid, _), day in dates.items() if cid == old)
        old_window = [r for r in by_contract[old] if start <= dates[fiscal_key(r)[:2]] <= end]
        new_window = [r for r in by_contract[new] if start <= dates[fiscal_key(r)[:2]] <= end]
        last_update = max(r['data_as_of'][:10] for r in by_contract[old])
        first_update = min(r['data_as_of'][:10] for r in by_contract[new])
        y = int(start[:4]) - int(start[5:7] < '07')
        prior_years = {r['fiscal_year'] for r in by_contract[old] if period_end(r) < start}
        # Use only a fiscal year wholly within the old term, and ending before the new one.
        prior_paid = None
        if str(y) in prior_years and left['term_start_date'][:10] <= f'{y-1}-07-01':
            prior_paid = amount([r for r in by_contract[old] if r['fiscal_year'] == str(y)])
        length = (date.fromisoformat(right['term_end_date'][:10]) - date.fromisoformat(start)).days + 1
        pairs.append(dict(old=old, new=new, overlap_start=start, old_end=end, overlap_days=max(0, d),
                          old_window=summarize(old_window), new_window=summarize(new_window),
                          old_window_prior_years=summarize([r for r in old_window if period_end(r) < start]),
                          old_window_prior_updates=summarize([r for r in old_window if r['data_as_of'][:10] < start]),
                          last_old_po=last_old, first_new_po=newer, last_old_update=last_update,
                          first_new_update=first_update, old_paid_cents=amount(by_contract[old]),
                          old_ceiling_cents=cents(left['agreed_amt']), prior_fiscal_year=y,
                          prior_full_year_paid_cents=prior_paid,
                          new_annualized_ceiling_cents=round(cents(right['agreed_amt']) * 365 / length)))

controls = {}
for area in ('library', 'outside'):
    groups = [r for r in data['citywide'] if r['area'] == area]
    assert {r['fiscal_year'] for r in groups} == {str(y) for y in range(2019, 2027)}
    controls[area] = {}
    for timing in ('later', 'other', 'missing'):
        sample = [r for r in groups if r['timing'] == timing]
        controls[area][timing] = dict(rows=sum(int(r['rows']) for r in sample),
                                     net_cents=sum(cents(r['paid']) for r in sample),
                                     positive_rows=sum(int(r['positive_rows']) for r in sample),
                                     positive_cents=sum(cents(r['positive']) for r in sample))
export('comparison.csv', data['citywide'])
save(dict(all=summarize(vouchers), fiscal_before_order=summarize(before),
          updated_before_order=summarize(updated), fiscal_buckets=len(book),
          prior_buckets=sum(x['earlier_fy'] for x in periods), transitions=pairs,
          background=controls))
bars = []
for cid, c in sorted(contracts.items(), key=lambda item: item[1]['term_start_date']):
    rows = by_contract[cid]
    vol = amount([r for r in rows if early(r)])
    pct = vol / amount(rows)
    label = ('OverDrive' if 'OVERDRIVE' in c['prime_contractor'] else 'Midwest Tape') + ' · ' + c['term_start_date'][:4]
    bars.append((label, pct, f'${vol/100:,.2f}'))
chart('When the purchase order date comes later',
      'Share of paid dollars booked in fiscal years that ended before the listed order date',
      bars, 'San Francisco Public Library  /  Six digital agreements  /  Order dates do not establish delivery dates.')
