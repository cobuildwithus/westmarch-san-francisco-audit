"""Rebuild evidence in the offline runner from the city's archived JSON tables."""
import csv
import hashlib
import json
from collections import defaultdict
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

years = list(range(2018, 2027))
groups = ('MT', 'OD', 'Other')


def index(table):
    rows = data[table]
    assert all(r['sub_object_code'] == '549720' and r['sub_object'] == 'Electronic Collection-LIB Only'
               for r in rows)
    result = {(int(r['fiscal_year']), r['payee']): r for r in rows}
    assert len(result) == len(rows)
    assert set(result) == {(y, g) for y in years for g in groups}
    return result


payments = index('payments')
obligations = index('obligations')
aliases = {(int(r['fiscal_year']), r['payee']): r for r in data['aliases']}
assert set(aliases) == {(y, g) for y in years for g in ('OD', 'MT')}
for k, row in aliases.items():
    assert row['names'] == '1' and row['lines'] == payments[k]['lines']
    assert cents(row['paid']) == cents(payments[k]['paid'])
annual = {int(r['fiscal_year']): r for r in data['net']}
routes = defaultdict(list)
for r in data['payment_routes']:
    routes[int(r['fiscal_year']), r['payee']].append(r)
assert set(routes) == set(payments)
assert set(annual) == set(years) and len(data['net']) == len(years)
def amounts(rows):
    values = defaultdict(int)
    check = defaultdict(int)
    for r in rows:
        k = int(r['fiscal_year']), r['payee']
        check[k] += cents(r['paid'])
        if r['purchase_order'] != 'Direct Payments':
            assert r['purchase_order'].isdigit()
            values[k + (r.get('contract_number'), r['purchase_order'])] += cents(r['paid'])
    return check, values


vc, vn = amounts(data['payment_ids'])
oc, on = amounts(data['order_ids'])
assert vn == on
assert vc == {k: cents(r['paid']) for k, r in payments.items()}
assert oc == {k: cents(r['paid']) for k, r in obligations.items()}
comparison = []
for k in sorted(payments):
    year, group = k
    rows = routes[k]
    net = cents(payments[k]['paid'])
    orders = cents(obligations[k]['paid'])
    assert sum(cents(r['paid']) for r in rows) == net
    assert sum(int(r['lines']) for r in rows) == int(payments[k]['lines'])
    direct = sum(cents(r['paid']) for r in rows if r['route'] == 'direct')
    assert all(r['route'] in ('order', 'direct') for r in rows)
    comparison.append(dict(fy=year, group=group, vouchers=money(net), po_summary=money(orders),
                           difference=money(net-orders), direct=money(direct),
                           order_linked_difference=money(net-direct-orders)))
export('reconciliation.csv', comparison)
totals = {}
for y in years:
    row = annual[y]
    values = {g: cents(payments[y, g]['paid']) for g in groups}
    count = sum(int(payments[y, g]['lines']) for g in groups)
    assert count == int(row['lines']) and sum(values.values()) == cents(row['paid'])
    assert sum(cents(r['credits']) for g in groups for r in routes[y, g]) == cents(row['credits'])
    pair = values['MT'] + values['OD']
    totals[y] = dict(midwest=values['MT'], overdrive=values['OD'], pair=pair, other=values['Other'],
                     total=sum(values.values()), share_pct=round(100*pair/sum(values.values()), 4),
                     negative=cents(row['credits']), voucher_lines=count, suppliers=int(row['names']),
                     no_contract=cents(row['unlinked']))
export('annual.csv', [dict(fiscal_year=y, **{k: money(v) if k not in ('share_pct', 'voucher_lines', 'suppliers')
                                           else v for k, v in row.items()}) for y, row in totals.items()])


def period(start, end, positives_only=False):
    pair = total = 0
    for y in range(start, end+1):
        for g in groups:
            for r in routes[y, g]:
                amount = cents(r['paid']) - (cents(r['credits']) if positives_only else 0)
                total += amount
                if g != 'Other':
                    pair += amount
    return dict(years=[start, end], pair=pair, total=total, share=round(100*pair/total, 4))


def change(first, last):
    total = last['total'] - first['total']
    pair = last['pair'] - first['pair']
    return dict(initial=first, final=last, pair_change=pair, other_change=total-pair,
                total_change=total, pair_pct_of_change=round(100*pair/total, 4) if total else None)


tests = [change(period(a, b), period(c, d)) for a, b, c, d in [
    (2018, 2018, 2026, 2026), (2019, 2019, 2026, 2026), (2018, 2018, 2025, 2025),
    (2018, 2020, 2024, 2026), (2018, 2020, 2023, 2025), (2023, 2023, 2026, 2026), (2025, 2025, 2026, 2026)]]
save(dict(money_unit='USD cents', annual=totals, sensitivity=tests,
          lines=sum(v['voucher_lines'] for v in totals.values()),
          numbered_groups=len(vn), numbered_net_cents=sum(vn.values()),
          gross=change(period(2018, 2018, True), period(2026, 2026, True)),
          po_discrepancies=sum(cents(x['difference']) != 0 for x in comparison)))
chart('Two suppliers reached two thirds of digital spending',
      'OverDrive and Midwest Tape combined · Share of San Francisco Library electronic collection payments',
      [(f'FY {y}', row['share_pct']/100, f"{row['share_pct']:.2f}%") for y, row in totals.items()],
      'Controller voucher ledger  /  Account 549720  /  Net of credits  /  Each track represents 100%.')
