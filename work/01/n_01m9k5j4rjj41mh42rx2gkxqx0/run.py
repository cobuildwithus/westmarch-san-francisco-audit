"""Reconcile reported awards, dated purchase orders and all signed voucher lines offline."""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

INPUTS = Path("/inputs")
OUT = Path("/out")
THRESHOLD = Decimal("10000000")
SUPPLIER = "OVERDRIVE INC"


def load_pins():
    data, origins = {}, {}
    locked = json.loads(Path("inputs.lock").read_bytes())
    manifest = json.loads((INPUTS / "manifest.json").read_bytes())
    assert {(r["canonicalId"], r["sha256"]) for r in manifest} == {
        (r["canonicalId"], r["sha256"]) for r in locked
    }
    for item in manifest:
        digest = item["sha256"]
        raw = (INPUTS / digest).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == digest
        rows = json.loads(raw)
        url = urlsplit(item["canonicalId"])
        assert url.scheme == "https" and url.netloc == "data.sf.gov"
        dataset = Path(url.path).stem
        query = parse_qs(url.query)
        selection = query["$select"][0]
        roles = {
            "p5r5-fd7g": "orders", "ebsh-uavg": "commodities",
            "wjvm-98qr": "paper", "jfh2-v623": "current",
            "cqi5-hm2d": "contracts" if "department_code" in selection else "construction",
            "n9pm-xkyq": "payments" if "voucher," in selection else "vendor_scope",
            "ite2-5y3b": "historical" if "count(*)" in selection else "precedents",
            "cubx-fb3q": "coverage" if "asset_description" in selection else "dictionary",
        }
        role = roles[dataset]
        assert role not in data and rows
        limit = int(query["$limit"][0])
        if role == "construction":  # An intentionally selected single counterexample.
            assert len(rows) == limit == 1
        else:
            assert len(rows) < limit
        data[role] = rows
        origins[role] = {"sha256": digest, "url": item["canonicalId"]}
    return data, origins


def total(rows, field):
    return sum((Decimal(r[field]) for r in rows), Decimal(0))


def money(value):
    assert value == value.quantize(Decimal("0.01"))
    return format(value, ".2f")


def by(rows, field):
    groups = defaultdict(list)
    for row in rows:
        groups[row.get(field)].append(row)
    return groups


def voucher_summary(rows):
    paid = [Decimal(r["vouchers_paid"]) for r in rows]
    credits = [v for v in paid if v < 0]
    return {
        "lines": len(rows), "voucher_ids": len(by(rows, "voucher")),
        "po_numbers": len(by(rows, "purchase_order")),
        "positive_lines": sum(v > 0 for v in paid), "zero_lines": paid.count(0),
        "negative_lines": len(credits), "negative_paid": money(sum(credits, Decimal(0))),
        "gross_positive_paid": money(sum((v for v in paid if v > 0), Decimal(0))),
        "net_paid": money(sum(paid, Decimal(0))),
        "pending": money(total(rows, "vouchers_pending")),
        "pending_retainage": money(total(rows, "vouchers_pending_retainage")),
    }


def check_orders(vouchers, orders):
    vgroups = by(vouchers, "purchase_order")
    ogroups = by(orders, "purchase_order")
    assert vgroups.keys() == ogroups.keys()
    details = []
    for po, rows in sorted(ogroups.items()):
        assert po.isdigit() and len(by(rows, "purchase_order_date")) == 1
        for field in ("vouchers_paid", "vouchers_pending", "vouchers_pending_retainage"):
            assert total(vgroups[po], field) == total(rows, field)
        details.append({
            "purchase_order": po, "po_date": rows[0]["purchase_order_date"][:10],
            "paid": money(total(rows, "vouchers_paid")),
            "open_balance": money(total(rows, "encumbrance_balance")),
        })
    return details


def contract_result(c, vouchers, orders, commodity):
    award = Decimal(c["agreed_amt"])
    paid = total(vouchers, "vouchers_paid")
    encumbered = total(orders, "encumbrance_balance")
    remaining = Decimal(c["remaining_amt"])
    assert paid == Decimal(c["pmt_amt"]) and encumbered == Decimal(c["consumed_amt"])
    assert award == paid + encumbered + remaining
    assert all(r["agreement_title"].casefold() == c["contract_title"].casefold() for r in commodity)
    dates = sorted(r["data_as_of"][:10] for r in vouchers if Decimal(r["vouchers_paid"]) > 0)
    return {
        "contract_no": c["contract_no"], "title": c["contract_title"],
        "type": c["contract_type"], "purchasing_authority": c["purchasing_authority"],
        "term_start": c["term_start_date"][:10], "term_end": c["term_end_date"][:10],
        "register_update": c["data_as_of"], "award": money(award),
        "gap_to_10m": money(THRESHOLD - award), "net_paid": money(paid),
        "unpaid_part_of_award": money(award - paid), "outstanding_pos": money(encumbered),
        "remaining": money(remaining), "payments_above_award": paid > award,
        "vouchers": voucher_summary(vouchers),
        "paid_by_fiscal_year": {fy: money(total(rows, "vouchers_paid"))
                                for fy, rows in sorted(by(vouchers, "fiscal_year").items())},
        "first_positive_voucher_update": dates[0], "last_positive_voucher_update": dates[-1],
        "orders": check_orders(vouchers, orders), "commodity_groups": commodity,
    }


def overlap(left, right):
    start, end = right["term_start"], left["term_end"]
    days = (date.fromisoformat(end) - date.fromisoformat(start)).days + 1
    assert days > 0
    return {
        "older": left["contract_no"], "newer": right["contract_no"],
        "start": start, "end": end, "inclusive_days": days,
        "orders_dated_in_overlap": {
            c["contract_no"]: [o["purchase_order"] for o in c["orders"] if start <= o["po_date"] <= end]
            for c in (left, right)
        },
        "older_last_positive_voucher_update": left["last_positive_voucher_update"],
        "newer_first_positive_voucher_update": right["first_positive_voucher_update"],
    }


def write_vouchers(rows):
    keys = ("contract_number", "fiscal_year", "data_as_of", "voucher", "purchase_order",
            "vouchers_paid", "vouchers_pending", "vouchers_pending_retainage")
    with (OUT / "vouchers.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(keys)
        for r in sorted(rows, key=lambda r: tuple(r[k] for k in keys)):
            writer.writerow([r[k] if k not in keys[5:] else money(Decimal(r[k])) for k in keys])


def timeline(licenses):
    start, end = date(2018, 1, 1), date(2029, 1, 1)
    def x(d):
        return 205 + 635 * (date.fromisoformat(d) - start).days / (end - start).days

    parts = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1040 360" role="img" aria-labelledby="t d">',
             '<title id="t">OverDrive online-content contracts at the Public Library</title>',
             '<desc id="d">Four license terms overlap in succession. Each carries an award just below ten million dollars. Dots mark distinct purchase order dates.</desc>',
             '<rect width="1040" height="360" fill="#fafaf6"/>',
             '<g font-family="Arial, sans-serif" fill="#193949">',
             '<text x="28" y="44" font-weight="bold" font-size="26">When the Library’s OverDrive licenses overlapped</text>',
             '<text x="28" y="73" font-size="16">Each bar spans one recorded term. Dots mark dates on purchase orders.</text>',
             '<text x="28" y="114" font-size="15">Contract number</text>',
             '<text x="1008" y="114" text-anchor="end" font-size="15">Recorded award</text>']
    for year in range(2018, 2030, 2):
        pos = x(f"{year}-01-01")
        parts.append(f'<path d="M{pos:.2f} 125v172" stroke="#ced6d6"/>')
        parts.append(f'<text x="{pos:.2f}" y="320" text-anchor="middle" font-size="14">{year}</text>')
    for i, c in enumerate(licenses):
        y = 142 + 43 * i
        left, right = x(c["term_start"]), x(c["term_end"])
        parts += [f'<text x="28" y="{y+8}" font-size="17">{c["contract_no"]}</text>',
                  f'<rect x="{left:.2f}" y="{y-7}" width="{right-left:.2f}" height="24" rx="3" fill="#8cc7bd"/>',
                  f'<text x="1008" y="{y+8}" text-anchor="end" font-size="17">${Decimal(c["award"]):,.0f}</text>']
        for d in sorted({o["po_date"] for o in c["orders"]}):
            parts.append(f'<circle cx="{x(d):.2f}" cy="{y+5}" r="4" fill="#0c514f"/>')
    (OUT / "timeline.svg").write_text("\n".join(parts + ["</g></svg>"]) + "\n")


def main():
    data, origins = load_pins()
    contracts = sorted(data["contracts"], key=lambda c: c["term_start_date"])
    assert all(c["project_team_constituent"] == "Prime Contractor" and
               c["prime_contractor"] == c["project_team_supplier"] == SUPPLIER and
               c["department_code"] == "LIB" for c in contracts)
    ids = {c["contract_no"] for c in contracts}
    assert len(ids) == len(contracts) == 5
    vouchers, orders = data["payments"], data["orders"]
    assert all(r["department_code"] == "LIB" and r["vendor"] == SUPPLIER for r in vouchers + orders)
    assert {r["sub_object"] for r in orders} == {"Electronic Collection-LIB Only"}
    vg, og, cg = by(vouchers, "contract_number"), by(orders, "contract_number"), by(data["commodities"], "agreement_no")
    assert ids == vg.keys() == og.keys() == cg.keys()
    # Independent exact-payee fiscal-year totals also expose rows whose contract number is blank.
    scoped = by(data["vendor_scope"], "contract_number")
    assert scoped.keys() == ids | {None}
    for no in ids:
        annual = by(vg[no], "fiscal_year")
        assert annual.keys() == {r["fiscal_year"] for r in scoped[no]}
        for r in scoped[no]:
            rows = annual[r["fiscal_year"]]
            assert int(r["line_count"]) == len(rows) and Decimal(r["paid"]) == total(rows, "vouchers_paid")
    measured = [contract_result(c, vg[c["contract_no"]], og[c["contract_no"]], cg[c["contract_no"]])
                for c in contracts]
    licenses = [c for c in measured if c["title"].casefold() == "license for online content"
                and c["term_start"] >= "2017-07-01"]
    assert len(licenses) == 4
    license_ids = {c["contract_no"] for c in licenses}
    selected = [r for r in vouchers if r["contract_number"] in license_ids]
    assert all(0 < Decimal(c["gap_to_10m"]) <= 10_000 and not c["payments_above_award"] for c in licenses)
    overlaps = [overlap(a, b) for a, b in zip(licenses, licenses[1:])]
    assert all(all(pair["orders_dated_in_overlap"].values()) for pair in overlaps)
    counts = Counter(r["voucher"] for r in selected)
    repeated = [r for r in selected if counts[r["voucher"]] > 1]
    comparison = data["construction"][0]
    assert Decimal(comparison["agreed_amt"]) < 0 == Decimal(comparison["pmt_amt"])
    assert all(Decimal(c["award"]) > 0 and "Construction" not in c["type"] for c in licenses)
    filings = {k: int(data[k][0][k + "_filings"]) for k in ("historical", "current", "paper")}
    assert not any(filings.values())
    assert any("ten million dollar purchasing limit" in r["contractdescription"] for r in data["precedents"])
    assert any("9.118(b)" in r["contractdescription"] for r in data["precedents"])
    result = {
        "claimedState": "supported", "supplier": SUPPLIER, "department": contracts[0]["department"],
        "scope": "Post-conversion prime contracts titled License for Online Content, ignoring case.",
        "licenses": licenses, "threshold_usd": money(THRESHOLD),
        "totals": {k: money(total(licenses, k)) for k in ("award", "net_paid", "outstanding_pos", "remaining")},
        "signed_voucher_totals": voucher_summary(selected), "term_overlaps": overlaps,
        "shared_po_ids_across_licenses": sorted(k for k, rows in by(selected, "purchase_order").items()
                                                if len(by(rows, "contract_number")) > 1),
        "repeated_voucher_lines": repeated,
        "legacy_comparison": [c for c in measured if c["contract_no"] not in license_ids],
        "blank_contract_for_same_payee": {
            "lines": sum(int(r["line_count"]) for r in scoped[None]),
            "paid": money(total(scoped[None], "paid")), "by_fiscal_year": scoped[None]},
        "construction_sign_control": comparison, "ethics_filing_matches": filings,
        "approval_context_examples": data["precedents"],
        "date_basis": "Purchase order dates and contract terms are separately recorded. Voucher data_as_of dates are updates. Invoice, service and bank settlement dates are unavailable.",
        "limit": "Reported award amounts and contract-linked payments are observable. Executed terms, amendments, Board action, distinct content rights and the reason for choosing these amounts remain unresolved.",
        "input_origins": origins,
    }
    (OUT / "result.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    write_vouchers(vouchers)
    timeline(licenses)


if __name__ == "__main__":
    main()
