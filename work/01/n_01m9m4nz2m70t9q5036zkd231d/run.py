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
        if index[digest]['table'] == 'alt':
            data = list(csv.DictReader(raw.decode().splitlines()))
            assert len(data) < 2000
            tables['alt'] = data
            continue
        data = json.loads(raw)
        args = parse_qs(urlsplit(item['canonicalId']).query)
        assert isinstance(data, list) and 0 < len(data) < int(args['$limit'][0])
        tables[index[digest]['table']] = data
    assert len(tables) == len(index)
    return tables


def export(name, rows):
    with (OUT / name).open('w', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def save(result):
    (OUT / 'result.json').write_text(json.dumps(result, sort_keys=True, indent=2) + '\n')


data = read_tables()

# Voucher amounts include fractions of a cent. Preserve them through every comparison.
def total(rows, field='paid'):
    return sum((Decimal(r[field]) for r in rows), Decimal(0))


def group(row):
    return row['fiscal_year'], row.get('department_code', '')


def contract(row):
    return row.get('contract_number', '')


def unique(rows, key):
    result = {key(r): r for r in rows}
    assert len(result) == len(rows)
    return result


def annual(name):
    ans = unique(data[name], lambda r: r['fiscal_year'])
    assert set(ans) == {str(y) for y in range(2018, 2027)}
    return ans


# Derive the entire pattern from ONE department and fiscal year, including blank IDs.
sample = ('2018', 'AAM')
vp = data['case_vouchers']
pp = data['case_po']
assert all(r['purchase_order'] == 'Direct Payments' for r in vp + pp)
first = [r for r in vp if group(r) == sample]
assert len(first) == 1 and not contract(first[0])
unit = total(first, 'vouchers_paid')
raw = [r for r in pp if group(r) == sample]
assert all(r['sub_object_code'] == first[0]['sub_object_code'] for r in raw)
amounts, counts = defaultdict(int), defaultdict(int)
for r in raw:
    ratio = Decimal(r['vouchers_paid']) / unit
    assert ratio == int(ratio) and ratio > 0
    amounts[contract(r)] += int(ratio)
    counts[contract(r)] += 1
factor = sum(amounts.values())
# Tie-break on the public contract ID when several have unit weight.
ref = min(c for c in amounts if c and amounts[c] == counts[c] == 1)
po = unique(data['po_departments'], group)
v = unique(data['voucher_departments'], group)
by_group = defaultdict(dict)
for r in data['cross']:
    k, c = group(r), contract(r)
    assert c not in by_group[k]
    by_group[k][c] = r
assert by_group.keys() == po.keys()
alternate = unique(data['alt'], group)
assert alternate.keys() == po.keys()
fields = ['paid', 'positive', 'negative']
recon = []
for k, rows in sorted(by_group.items()):
    assert set(rows) == set(amounts)
    assert int(po[k]['contracts']) == len(amounts) - 1
    base = rows[ref]
    for c, obs in rows.items():
        assert int(obs['rows']) == int(base['rows']) * counts[c]
        for field in fields:
            assert Decimal(obs[field]) == Decimal(base[field]) * amounts[c]
    for field in fields:
        assert total(rows.values(), field) == Decimal(po[k][field])
    assert int(po[k]['rows']) == sum(int(x['rows']) for x in rows.values())
    assert alternate[k]['purchase_order'] == 'Direct Payments'
    assert int(alternate[k]['n']) == int(po[k]['rows'])
    assert Decimal(alternate[k]['total']) == Decimal(po[k]['paid'])
    net, underlying = Decimal(po[k]['paid']), Decimal(base['paid'])
    actual = Decimal(v[k]['paid']) if k in v else None
    recon.append(dict(fy=k[0], department=k[1], po_rows=po[k]['rows'], net=str(net),
                      base=str(underlying), voucher=str(actual) if actual is not None else '',
                      same_as_voucher=int(actual == underlying), same_pattern=1))
export('departments.csv', recon)
registry = unique(data['register'], lambda r: r['contract_no'])
assert set(registry) <= set(amounts)
matrix = unique(data['po_contracts'], contract)
assert set(matrix) == set(amounts)
weights = []
for c, n in sorted(amounts.items()):
    obs = matrix[c]
    assert total((r[c] for r in by_group.values())) == Decimal(obs['paid'])
    assert sum(int(r[c]['rows']) for r in by_group.values()) == int(obs['rows'])
    weights.append(dict(contract=c, rows_per_unit=counts[c], multiple=n, signed=obs['paid'],
                        rows=obs['rows'], registered_department=registry.get(c, {}).get('department_code', '')))
export('contract_weights.csv', weights)

# Independent annual and category requests prevent a truncated response looking complete.
years, vouchers = annual('city_po'), annual('city_voucher')
numbered, numbered_v = annual('orders_total'), annual('numbered_vouchers')
annual_rows = []
for y in sorted(years):
    for aggregate, entries in [(years[y], po), (vouchers[y], v)]:
        selected = [r for (year, _), r in entries.items() if year == y]
        assert sum(int(r['rows']) for r in selected) == int(aggregate['rows'])
        for field in fields:
            assert total(selected, field) == Decimal(aggregate[field])
        assert Decimal(aggregate['positive']) + Decimal(aggregate['negative']) == Decimal(aggregate['paid'])
    assert int(vouchers[y]['contracts']) == 0
    assert int(years[y]['contracts']) == len(amounts) - 1
    for table, direct, normal in [('po_recount', years[y], numbered[y]),
                                   ('v_recount', vouchers[y], numbered_v[y])]:
        category = unique([r for r in data[table] if r['fiscal_year'] == y], lambda r: r['kind'])
        for typ, record in [('direct', direct), ('numbered', normal)]:
            assert Decimal(category[typ]['dollars']) == Decimal(record['paid'])
            assert int(category[typ]['n']) == int(record['rows'])
    annual_rows.append(dict(fy=y, po_net=years[y]['paid'], voucher_net=vouchers[y]['paid'],
                            po_divided=str(Decimal(years[y]['paid'])/factor),
                            po_rows=years[y]['rows'], voucher_rows=vouchers[y]['rows'],
                            numbered_po=numbered[y]['paid'], numbered_voucher=numbered_v[y]['paid']))
export('annual.csv', annual_rows)
loaded = sorted({r['loaded'][:10] for table in ('po_recount', 'v_recount') for r in data[table]})
assert {r['data_loaded_at'][:10] for r in pp + vp} == set(loaded)

# Recheck all years available for AAM at the finer account level.
example = []
for r in vp + pp:
    is_detail = 'voucher' in r
    example.append(dict(table='voucher' if is_detail else 'summary', fy=r['fiscal_year'],
                        account=r['sub_object_code'], voucher=r.get('voucher', ''), contract=contract(r),
                        po_date=r.get('purchase_order_date', '')[:10], updated=r['data_as_of'][:10],
                        amount=r['vouchers_paid']))
export('museum.csv', example)
cases = []
for y, account in sorted({(r['fiscal_year'], r['sub_object_code']) for r in vp + pp}):
    def matches(table):
        return [r for r in table if r['fiscal_year'] == y and r['sub_object_code'] == account]
    underlying = total(matches(vp), 'vouchers_paid')
    summary = total(matches(pp), 'vouchers_paid')
    cases.append(dict(fy=y, account=account, voucher=str(underlying), summary=str(summary),
                      voucher_rows=len(matches(vp)), po_rows=len(matches(pp)),
                      matches=summary == factor * underlying))
assert all(c['matches'] for c in cases)

# Check the original Library discrepancy including missing and miscellaneous groups.
def library_totals(table):
    result = defaultdict(Decimal)
    marker = defaultdict(Decimal)
    for r in data[table]:
        if r['purchase_order'] == 'Direct Payments':
            marker[r['fiscal_year'], contract(r)] += Decimal(r['paid'])
        else:
            assert r['purchase_order'].isdigit()
            result[r['fiscal_year'], r['payee'], contract(r), r['purchase_order']] += Decimal(r['paid'])
    return result, marker


ledger, dr = library_totals('payment_ids')
orders, marked = library_totals('order_ids')
assert orders == ledger
library = []
for y in sorted(years):
    populated = {c: value for (year, c), value in marked.items() if year == y}
    if populated:
        assert set(populated) == set(amounts)
        assert all(value == populated[ref] * amounts[c] for c, value in populated.items())
    library.append(dict(fy=y, po_direct=str(sum(populated.values(), Decimal(0))),
                        unit=str(populated.get(ref, Decimal(0))),
                        voucher_direct=str(sum(value for (year, c), value in dr.items() if year == y))))
export('library.csv', library)


def stats(table):
    return dict(rows=sum(int(r['rows']) for r in data[table]),
                **{f: str(total(data[table], f)) for f in fields})


po_net = total(years.values())
v_net = total(vouchers.values())
save(dict(currency='USD, unrounded', observed_load_dates=loaded, direct_po=stats('city_po'),
          direct_vouchers=stats('city_voucher'), net_ratio=str(po_net / v_net), unit_sum=str(po_net / factor),
          numbered_po=str(total(numbered.values())), numbered_vouchers=str(total(numbered_v.values())),
          group_count=len(po), department_codes=len({dept for _, dept in po if dept}),
          missing_department_groups=sum(not dept for _, dept in po),
          nonzero_groups=sum(Decimal(r['net']) != 0 for r in recon),
          other_groups_tested=len(recon)-1, matches_after_division=sum(r['same_as_voucher'] for r in recon),
          nonzero_matches=sum(r['same_as_voucher'] for r in recon if Decimal(r['net']) != 0),
          voucher_only_groups=len(v.keys()-po.keys()), po_only_groups=len(po.keys()-v.keys()),
          reference_contract=ref, multiplier=factor, row_multiple=sum(counts.values()),
          contract_buckets=len(amounts), contract_matches=len(registry), museum=cases,
          library_numbered_matches=len(ledger), library_direct=library))

# A sequence of segments shows how one reference amount is repeated.
svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="535" viewBox="0 0 1120 535" role="img">',
       '<title>One voucher and its 25-row summary in San Francisco</title>',
       '<rect width="1120" height="535" fill="#fbfaf7"/>',
       '<g font-family="Arial, sans-serif" fill="#163338">',
       '<text x="48" y="61" font-size="35" font-weight="bold">One museum voucher, two very different totals</text>',
       '<text x="48" y="110" font-size="23">San Francisco · Asian Art Museum · FY2018 · Direct Payments</text>',
       '<text x="48" y="185" font-size="23">Voucher detail</text>',
       f'<text x="1070" y="185" font-size="26" font-weight="bold" text-anchor="end">${unit:,.0f}</text>',
       '<rect x="48" y="203" width="1024" height="33" fill="#e6eae8"/>',
       f'<rect x="48" y="203" width="{1024/factor:.3f}" height="33" fill="#086c62"/>',
       f'<text x="48" y="303" font-size="23">Order summary · {len(raw)} rows</text>',
       f'<text x="1070" y="303" font-size="26" font-weight="bold" text-anchor="end">${unit*factor:,.0f}</text>']
x = 48.0
for i, r in enumerate(sorted(raw, key=lambda r: -Decimal(r['vouchers_paid']))):
    width = float(Decimal(r['vouchers_paid']) / unit) * 1024 / factor
    color = '#934723' if i % 2 == 0 else '#c67342'
    svg.append(f'<rect x="{x:.3f}" y="323" width="{width:.3f}" height="52" fill="{color}" stroke="#fbfaf7"/>')
    if width > 58:
        svg.append(f'<text x="{x+width/2:.3f}" y="356" font-size="19" text-anchor="middle" fill="#fff">{int(Decimal(r["vouchers_paid"])/unit)}×</text>')
    x += width
svg += ['<text x="48" y="419" font-size="20">Each segment represents one summary row, scaled to its value.</text>',
        '<path d="M48 451H1072" stroke="#ced7d7"/>',
        '<text x="48" y="494" font-size="21" font-weight="bold">The two public tables disagree. The summary does not establish additional payments.</text>',
        '</g></svg>']
(OUT / 'chart.svg').write_text('\n'.join(svg))
