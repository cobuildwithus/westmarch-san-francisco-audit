"""Citywide card-processor fees FY2020-FY2026: Direct Payments vs purchase orders, by department and vendor.

Inputs (all pinned, see inputs.lock):
  * n9pm-xkyq fee-code extract: every voucher line FY2020-FY2026 whose sub-object is a bank/card fee code.
  * n9pm-xkyq processor extract: every other voucher line for named payment processors (FY2020-FY2026),
    plus every line, any year, linked to six processor contracts. The two voucher extracts are disjoint.
  * cqi5-hm2d contract register rows for the processors and the operator contracts seen on fee lines.
  * Parent node n_01m9k122fa34mp7jxvz25tdg0z result.json (MTA / CityBase FY2024-FY2026 card fees).
"""
from collections import Counter, defaultdict
from decimal import Decimal
import csv
import hashlib
import io
import json
import os
from pathlib import Path
from urllib.parse import parse_qs, urlparse

INPUTS = Path(os.environ.get("WM_INPUTS", "/inputs"))
OUT = Path(os.environ.get("WM_OUT", "/out"))
PARENT = "n_01m9k122fa34mp7jxvz25tdg0z"
DIRECT = "Direct Payments"
CARD_CODES = ("Credit Card Processing Fees", "Bank Merchant Fee", "Credit Card Fee Capacity Chrgs")
BANK_CODE = "Bank Service Fee"
YEARS = [str(y) for y in range(2020, 2027)]
CITYBASE = "CityBase Inc."
# Vendors whose business on these lines is card acquiring, a payment gateway, or card-network fees.
PROCESSORS = {
    "CityBase Inc.": "CityBase (payment gateway)",
    "BANK OF AMERICA NT & SA": "Bank of America (acquirer)",
    "First Data Merchant Services LLC": "First Data (acquirer)",
    "AMERICAN EXPRESS CO": "American Express (card network)",
}
# Name patterns searched in both registers (SoQL upper(...) LIKE). Order is reporting order.
PATTERNS = ["%CITYBASE%", "%FIRST DATA%", "%FISERV%", "%ELAVON%", "%STRIPE%", "SQUARE%", "%LINK2GOV%",
            "%OFFICIAL PAYMENT%", "%KUBRA%", "%PAYMENTUS%", "%PAYMENTECH%", "%HEARTLAND%", "%AMERICAN EXPRESS%",
            "%GLOBAL PAYMENT%", "%TSYS%", "%WORLDPAY%", "%PAYPAL%", "%MERCHANT SERVICES%"]
FOCUS_CONTRACTS = ["1000009944", "1000013663", "1000032495", "1000009213", "1000000219", "1000035008"]


def D(x):
    return Decimal(x or "0")


def usd(value):
    assert value == value.quantize(Decimal("0.01")), value
    return format(value, ".2f")


def like(pattern, text):
    text, core = text.upper(), pattern.strip("%")
    if pattern.startswith("%") and pattern.endswith("%"):
        return core in text
    if pattern.endswith("%"):
        return text.startswith(core)
    return text == core


def read_pins():
    pins = {}
    for item in json.loads((INPUTS / "manifest.json").read_bytes()):
        raw = (INPUTS / item["sha256"]).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == item["sha256"]
        if item["archiveId"] == "r2":
            assert item.get("sourceNodeId") == PARENT
            pins["parent"] = (json.loads(raw), item["sha256"], item["canonicalId"])
            continue
        url = urlparse(item["canonicalId"])
        assert url.scheme == "https" and url.netloc == "data.sf.gov", url.netloc
        query = parse_qs(url.query)
        rows = json.loads(raw)
        assert 0 < len(rows) < int(query["$limit"][0]), "row limit reached"
        where = query["$where"][0]
        if url.path.endswith("cqi5-hm2d.json"):
            key = "contracts_prime" if "upper(prime_contractor)" in where else "contracts_team"
        elif "NOT (" in where:
            key = "processor_other"
        else:
            key = "fee_codes"
        assert key not in pins
        pins[key] = (rows, item["sha256"], item["canonicalId"])
    assert set(pins) == {"parent", "contracts_prime", "contracts_team", "processor_other", "fee_codes"}, sorted(pins)
    # The register search is split in two pins (prime-contractor names + contract IDs; team-supplier names)
    # to keep each locator under 2,048 characters. Merge them, dropping exact duplicate rows.
    merged, seen = [], set()
    for key in ("contracts_prime", "contracts_team"):
        for row in pins[key][0]:
            ident = json.dumps(row, sort_keys=True)
            if ident not in seen:
                seen.add(ident)
                merged.append(row)
    pins["contracts"] = (merged, {"prime": pins["contracts_prime"][1], "team": pins["contracts_team"][1]}, None)
    return pins


def stats(rows):
    paid = sum((D(r["vouchers_paid"]) for r in rows), Decimal(0))
    direct = [r for r in rows if r.get("purchase_order") == DIRECT]
    po = [r for r in rows if r.get("purchase_order") != DIRECT]
    return {
        "lines": len(rows),
        "distinct_voucher_ids": len({r["voucher"] for r in rows}),
        "paid_usd": usd(paid),
        "direct_lines": len(direct),
        "direct_paid_usd": usd(sum((D(r["vouchers_paid"]) for r in direct), Decimal(0))),
        "po_lines": len(po),
        "po_paid_usd": usd(sum((D(r["vouchers_paid"]) for r in po), Decimal(0))),
        "contract_linked_lines": sum(bool(r.get("contract_number")) for r in rows),
        "contract_linked_paid_usd": usd(sum((D(r["vouchers_paid"]) for r in rows if r.get("contract_number")), Decimal(0))),
        "negative_lines": sum(D(r["vouchers_paid"]) < 0 for r in rows),
        "pending_usd": usd(sum((D(r["vouchers_pending"]) for r in rows), Decimal(0))),
    }


def direct_share(s):
    paid = D(s["paid_usd"])
    return None if paid == 0 else format((D(s["direct_paid_usd"]) / paid * 100).quantize(Decimal("0.01")), "f")


def by(rows, keyf):
    groups = defaultdict(list)
    for r in rows:
        groups[keyf(r)].append(r)
    return groups


def by_year(rows):
    g = by(rows, lambda r: r["fiscal_year"])
    return {y: stats(g.get(y, [])) for y in YEARS}


def esc(text):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def draw_chart(dept_rows, totals, rest_note):
    """Horizontal stacked bars: card-fee dollars by department, Direct Payments vs purchase order."""
    W, left, right, top, bar_h, gap = 920, 250, 150, 150, 22, 12
    plot_w = W - left - right
    maximum = max(D(s["paid_usd"]) for _, _, s in dept_rows)
    ticks = 4
    step = Decimal(5_000_000) * ticks
    ceiling = ((maximum / step).to_integral_value(rounding="ROUND_CEILING")) * step
    H = top + len(dept_rows) * (bar_h + gap) + 78
    blue, orange = "#257de0", "#f47230"
    ink, ink2, grid, surface = "#191919", "#666666", "#e3e3e3", "#ffffff"
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-labelledby="t d">',
         '<title id="t">San Francisco card-processing fees by department, FY2020 to FY2026</title>',
         '<desc id="d">Stacked bars split each department\'s card-fee payments into Direct Payments (no purchase order) and payments under a purchase order.</desc>',
         f'<rect width="{W}" height="{H}" fill="{surface}"/>',
         f'<g font-family="Arial, Helvetica, sans-serif" fill="{ink}">',
         f'<text x="24" y="34" font-size="13" fill="{ink2}" letter-spacing="1">SAN FRANCISCO VENDOR PAYMENTS  /  FY2020–FY2026</text>',
         '<text x="24" y="66" font-size="24" font-weight="bold">Card fees are paid without a purchase order almost everywhere</text>',
         f'<text x="24" y="92" font-size="14" fill="{ink2}">Card-processing fee payments by department. ${D(totals["direct_paid_usd"]) / 1_000_000:,.1f}M of '
         f'${D(totals["paid_usd"]) / 1_000_000:,.1f}M was recorded as Direct Payments.</text>',
         f'<text x="24" y="111" font-size="14" fill="{ink2}">PO-linked fees were passed through vendor contracts (MTA garages, meters, citations; TTX collections software).</text>',
         f'<rect x="24" y="124" width="12" height="12" rx="2" fill="{blue}"/><text x="42" y="135" font-size="13">Direct Payments (no PO, no contract number)</text>',
         f'<rect x="330" y="124" width="12" height="12" rx="2" fill="{orange}"/><text x="348" y="135" font-size="13">Paid under a purchase order</text>']
    for i in range(ticks + 1):
        x = left + plot_w * i / ticks
        val = ceiling * i / ticks / 1_000_000
        y_end = top + len(dept_rows) * (bar_h + gap) - gap + 6
        p.append(f'<line x1="{x:.1f}" y1="{top - 6}" x2="{x:.1f}" y2="{y_end}" stroke="{grid}" stroke-width="1"/>')
        p.append(f'<text x="{x:.1f}" y="{y_end + 18}" font-size="12" fill="{ink2}" text-anchor="middle">${val:,.0f}M</text>')
    for idx, (code, label, s) in enumerate(dept_rows):
        y = top + idx * (bar_h + gap)
        d_w = float(D(s["direct_paid_usd"]) / ceiling) * plot_w
        o_w = float(D(s["po_paid_usd"]) / ceiling) * plot_w
        p.append(f'<text x="{left - 10}" y="{y + 16}" font-size="13" text-anchor="end">{esc(label)} ({code})</text>')
        tip = f'{label}: direct ${D(s["direct_paid_usd"]):,.2f}; under PO ${D(s["po_paid_usd"]):,.2f}'
        p.append(f'<g><title>{esc(tip)}</title>')
        if d_w > 0:
            p.append(f'<rect x="{left}" y="{y}" width="{max(d_w, 1.5):.2f}" height="{bar_h}" rx="2" fill="{blue}"/>')
        if o_w > 0:
            p.append(f'<rect x="{left + d_w + 2:.2f}" y="{y}" width="{max(o_w, 1.5):.2f}" height="{bar_h}" rx="2" fill="{orange}"/>')
        p.append('</g>')
        end = left + d_w + (o_w + 2 if o_w > 0 else 0)
        share = direct_share(s)
        p.append(f'<text x="{end + 8:.2f}" y="{y + 16}" font-size="12">${D(s["paid_usd"]) / 1_000_000:,.2f}M · {share}% direct</text>')
    y_note = top + len(dept_rows) * (bar_h + gap) + 44
    p.append(f'<text x="24" y="{y_note}" font-size="12" fill="{ink2}">Source: SF Controller vendor payments (data.sf.gov n9pm-xkyq), sub-objects Credit Card Processing Fees, Bank Merchant Fee, Credit Card Fee Capacity Chrgs.</text>')
    p.append(f'<text x="24" y="{y_note + 18}" font-size="12" fill="{ink2}">Top {len(dept_rows)} departments by dollars shown. {esc(rest_note)}</text>')
    p.append('</g></svg>')
    return "\n".join(p) + "\n"


def main():
    pins = read_pins()
    fee_rows, fee_sha, _ = pins["fee_codes"]
    other_rows, other_sha, _ = pins["processor_other"]
    contracts, con_sha, _ = pins["contracts"]
    parent, parent_sha, _ = pins["parent"]

    # --- shape assertions -------------------------------------------------
    fee_codes = set(CARD_CODES) | {BANK_CODE}
    assert all(r["fiscal_year"] in YEARS and r["sub_object"] in fee_codes for r in fee_rows)
    assert not any(r["fiscal_year"] in YEARS and r["sub_object"] in fee_codes for r in other_rows)
    assert all(r.get("purchase_order") for r in fee_rows + other_rows), "blank PO field"
    assert all(r["purchase_order"] == DIRECT or r["purchase_order"].isdigit() for r in fee_rows)
    # A Direct Payments line never carries a contract number in either extract.
    assert not any(r["purchase_order"] == DIRECT and r.get("contract_number") for r in fee_rows + other_rows)

    card = [r for r in fee_rows if r["sub_object"] in CARD_CODES]
    bank = [r for r in fee_rows if r["sub_object"] == BANK_CODE]
    card_total = stats(card)

    # --- 1. citywide card fees by year and by department -------------------
    card_by_year = by_year(card)
    dept_names = {r["department_code"]: r["department"] for r in fee_rows}
    dept_groups = by(card, lambda r: r["department_code"])
    dept_table = []
    for code, rows in dept_groups.items():
        s = stats(rows)
        cb = [r for r in rows if r["vendor"] == CITYBASE]
        dept_table.append({"department_code": code, "department": dept_names[code], **s,
                           "direct_share_pct": direct_share(s),
                           "citybase_paid_usd": stats(cb)["paid_usd"],
                           "vendors": sorted({r["vendor"] for r in rows})})
    dept_table.sort(key=lambda d: (-D(d["paid_usd"]), d["department_code"]))
    depts_all_direct = [d["department_code"] for d in dept_table if d["po_lines"] == 0]

    # --- 2. by vendor: processors vs PO-linked contractors ------------------
    vendor_table = []
    for vendor, rows in by(card, lambda r: r["vendor"]).items():
        s = stats(rows)
        vendor_table.append({"vendor": vendor, "role": PROCESSORS.get(vendor, "other"), **s,
                             "direct_share_pct": direct_share(s),
                             "departments": len({r["department_code"] for r in rows}),
                             "contracts_on_lines": sorted({r["contract_number"] for r in rows if r.get("contract_number")}),
                             "by_year_paid_usd": {y: v["paid_usd"] for y, v in by_year(rows).items()}})
    vendor_table.sort(key=lambda v: (-D(v["paid_usd"]), v["vendor"]))
    proc_card = [r for r in card if r["vendor"] in PROCESSORS]
    nonproc_card = [r for r in card if r["vendor"] not in PROCESSORS]
    po_card = [r for r in card if r["purchase_order"] != DIRECT]
    po_card_vendors = sorted({r["vendor"] for r in po_card})
    po_card_contracts = sorted({r["contract_number"] for r in po_card if r.get("contract_number")})

    # --- 3. CityBase: does any non-MTA department match MTA's pattern? -------
    cb_card = [r for r in card if r["vendor"] == CITYBASE]
    cb_dept = []
    for code, rows in by(cb_card, lambda r: r["department_code"]).items():
        s = stats(rows)
        positive = [r for r in rows if D(r["vouchers_paid"]) > 0]
        years_active = sorted({r["fiscal_year"] for r in positive})
        months = {r["data_as_of"][:7] for r in positive}
        pattern = (s["po_lines"] == 0 and s["contract_linked_lines"] == 0 and len(years_active) >= 3)
        cb_dept.append({"department_code": code, "department": dept_names[code], **s,
                        "fiscal_years_with_positive_fees": years_active,
                        "distinct_update_months": len(months),
                        "matches_mta_pattern": pattern,
                        "by_year_paid_usd": {y: v["paid_usd"] for y, v in by_year(rows).items()}})
    cb_dept.sort(key=lambda d: (-D(d["paid_usd"]), d["department_code"]))
    cb_total = stats(cb_card)
    cb_mta = stats([r for r in cb_card if r["department_code"] == "MTA"])
    cb_nonmta_rows = [r for r in cb_card if r["department_code"] != "MTA"]
    cb_nonmta = stats(cb_nonmta_rows)
    cb_po_lines = [{k: r.get(k) for k in ("fiscal_year", "department_code", "voucher", "purchase_order",
                                          "contract_number", "sub_object", "vouchers_paid", "data_as_of")}
                   for r in cb_card if r["purchase_order"] != DIRECT]

    # --- 4. parent cross-check (MTA / CityBase FY2024-FY2026) ---------------
    parent_cards = [v for v in parent["vouchers"] if v["sub_object"] == "Credit Card Processing Fees"]
    mine = [r for r in cb_card if r["department_code"] == "MTA" and r["fiscal_year"] in ("2024", "2025", "2026")
            and r["sub_object"] == "Credit Card Processing Fees"]
    parent_ids = {v["voucher"] for v in parent_cards}
    mine_ids = {r["voucher"] for r in mine}
    mine_sum = sum((D(r["vouchers_paid"]) for r in mine), Decimal(0))
    parent_check = {
        "parent_card_fee_paid_usd": parent["card_processing"]["paid_usd"],
        "replayed_paid_usd": usd(mine_sum),
        "parent_voucher_ids": len(parent_ids), "replayed_voucher_ids": len(mine_ids),
        "ids_only_in_parent": sorted(parent_ids - mine_ids), "ids_only_in_replay": sorted(mine_ids - parent_ids),
        "match": parent_ids == mine_ids and usd(mine_sum) == parent["card_processing"]["paid_usd"],
    }
    assert parent_check["match"], parent_check

    # --- 5. Named processors in both registers ------------------------------
    all_v = fee_rows + other_rows
    processor_search = []
    for pat in PATTERNS:
        vrows = [r for r in all_v if r["fiscal_year"] in YEARS and like(pat, r["vendor"])]
        crow = [c for c in contracts if like(pat, c["prime_contractor"]) or like(pat, c.get("project_team_supplier", ""))]
        processor_search.append({
            "pattern": pat,
            "voucher_vendor_strings": sorted({r["vendor"] for r in vrows}),
            "fy2020_2026": stats(vrows) if vrows else None,
            "card_fee_paid_usd": usd(sum((D(r["vouchers_paid"]) for r in vrows if r["sub_object"] in CARD_CODES), Decimal(0))),
            "contracts": sorted({(c["contract_no"], c["department_code"], c["contract_title"]) for c in crow}),
        })

    # --- 6. Contract reconciliation for processor contracts -----------------
    con_by_no = {}
    for c in contracts:
        con_by_no.setdefault(c["contract_no"], c)
    linked_all = by([r for r in all_v if r.get("contract_number")], lambda r: r["contract_number"])
    reconciliation = []
    for no in FOCUS_CONTRACTS:
        c = con_by_no[no]
        lines = linked_all.get(no, [])
        linked_sum = sum((D(r["vouchers_paid"]) for r in lines), Decimal(0))
        reconciliation.append({
            "contract_no": no, "department_code": c["department_code"], "prime_contractor": c["prime_contractor"],
            "title": c["contract_title"], "term": [c["term_start_date"][:10], c["term_end_date"][:10]],
            "purchasing_authority": c.get("purchasing_authority"), "agreed_amt": c.get("agreed_amt"),
            "register_pmt_amt": c.get("pmt_amt"), "linked_voucher_lines": len(lines),
            "linked_voucher_paid_usd": usd(linked_sum),
            "register_equals_linked_vouchers": D(c.get("pmt_amt")) == linked_sum,
            "linked_sub_objects": dict(sorted(Counter(r["sub_object"] for r in lines).items())),
            "linked_card_fee_paid_usd": usd(sum((D(r["vouchers_paid"]) for r in lines if r["sub_object"] in CARD_CODES), Decimal(0))),
            "linked_fiscal_years": sorted({r["fiscal_year"] for r in lines}),
        })
    gateway = con_by_no["1000009944"]
    cb_in_gateway_term = [r for r in cb_card if gateway["term_start_date"][:10] <= r["data_as_of"][:10] <= gateway["term_end_date"][:10]]
    gateway_sensitivity = {
        "note": "Sensitivity only: what the gateway contract would show if FY2020-FY2026 CityBase card fees counted against it.",
        "agreed_amt": gateway["agreed_amt"], "register_pmt_amt": gateway["pmt_amt"],
        "citybase_card_fees_fy2020_2026_usd": cb_total["paid_usd"],
        "combined_usd": usd(D(gateway["pmt_amt"]) + D(cb_total["paid_usd"])),
        "combined_share_of_ceiling_pct": format(((D(gateway["pmt_amt"]) + D(cb_total["paid_usd"])) / D(gateway["agreed_amt"]) * 100).quantize(Decimal("0.01")), "f"),
        "citybase_card_lines_dated_inside_term": len(cb_in_gateway_term), "citybase_card_lines": len(cb_card),
    }

    # --- 7. Acquirer change: Bank of America -> First Data -------------------
    fd = [r for r in card if r["vendor"] == "First Data Merchant Services LLC"]
    boa = [r for r in card if r["vendor"] == "BANK OF AMERICA NT & SA"]
    fd_con = con_by_no["1000032495"]
    acquirer = {
        "first_data_contract": {"contract_no": "1000032495", "title": fd_con["contract_title"], "department_code": fd_con["department_code"],
                                "term": [fd_con["term_start_date"][:10], fd_con["term_end_date"][:10]],
                                "agreed_amt": fd_con["agreed_amt"], "register_pmt_amt": fd_con["pmt_amt"]},
        "first_data_card_fees": stats(fd),
        "first_data_first_update": min(r["data_as_of"][:10] for r in fd),
        "first_data_last_update": max(r["data_as_of"][:10] for r in fd),
        "first_data_lines_dated_inside_contract_term": sum(fd_con["term_start_date"][:10] <= r["data_as_of"][:10] <= fd_con["term_end_date"][:10] for r in fd),
        "first_data_departments": len({r["department_code"] for r in fd}),
        "first_data_by_year_paid_usd": {y: v["paid_usd"] for y, v in by_year(fd).items()},
        "bank_of_america_card_fees": stats(boa),
        "bank_of_america_last_update": max(r["data_as_of"][:10] for r in boa if D(r["vouchers_paid"]) != 0),
        "bank_of_america_by_year_paid_usd": {y: v["paid_usd"] for y, v in by_year(boa).items()},
        "bank_of_america_contracts_in_register_search": "not searched by name pattern (bank name matches debt-service and custody rows); no Bank of America line in the fee extract carries a contract number",
        "bank_of_america_fee_lines_with_contract": sum(bool(r.get("contract_number")) for r in boa),
    }

    # --- 8. Bank service fees (context) -------------------------------------
    bank_vendors = []
    for vendor, rows in by(bank, lambda r: r["vendor"]).items():
        s = stats(rows)
        if D(s["paid_usd"]) >= 1000:
            bank_vendors.append({"vendor": vendor, **s, "contracts_on_lines": sorted({r["contract_number"] for r in rows if r.get("contract_number")})})
    bank_vendors.sort(key=lambda v: -D(v["paid_usd"]))

    # --- 9. Non-card CityBase spending: how the gateway contract is used ---
    cb_other = [r for r in other_rows if r["vendor"] == CITYBASE and r["fiscal_year"] in YEARS]
    cb_other_by_sub = {}
    for sub, rows in sorted(by(cb_other, lambda r: r["sub_object"]).items()):
        cb_other_by_sub[sub] = stats(rows)
    cb_bank_fee = stats([r for r in bank if r["vendor"] == CITYBASE])

    # --- dated transaction list: non-MTA CityBase card-fee lines ----------
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["fiscal_year", "department_code", "source_update_date", "voucher", "purchase_order_field", "contract_number", "sub_object", "fund", "vouchers_paid"])
    for r in sorted(cb_nonmta_rows, key=lambda r: (r["department_code"], r["fiscal_year"], r["data_as_of"], r["voucher"])):
        w.writerow([r["fiscal_year"], r["department_code"], r["data_as_of"][:10], r["voucher"], r["purchase_order"],
                    r.get("contract_number", ""), r["sub_object"], r["fund"], usd(D(r["vouchers_paid"]))])
    (OUT / "citybase_non_mta_card_fee_lines.csv").write_text(buf.getvalue())

    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["fiscal_year", "department_code", "source_update_date", "voucher", "purchase_order_field", "contract_number", "sub_object", "fund", "vouchers_paid"])
    for r in sorted(fd, key=lambda r: (r["department_code"], r["fiscal_year"], r["data_as_of"], r["voucher"])):
        w.writerow([r["fiscal_year"], r["department_code"], r["data_as_of"][:10], r["voucher"], r["purchase_order"],
                    r.get("contract_number", ""), r["sub_object"], r["fund"], usd(D(r["vouchers_paid"]))])
    (OUT / "first_data_card_fee_lines.csv").write_text(buf.getvalue())

    # --- verdict --------------------------------------------------------------
    non_mta_matching = [d["department_code"] for d in cb_dept if d["matches_mta_pattern"] and d["department_code"] != "MTA"]
    result = {
        "node": "n_01m9kfn6cpexh8ssjzjyks22m6", "parent": PARENT,
        "scope": "All San Francisco departments, FY2020-FY2026 (fiscal_year field), Controller vendor-payment voucher lines.",
        "definitions": {
            "card_fee_codes": list(CARD_CODES), "bank_fee_code": BANK_CODE,
            "direct": "purchase_order field equals 'Direct Payments' (no PO number); such lines never carry a contract_number",
            "po": "purchase_order field is a numbered PO",
            "unit": "One voucher line as published. Paid amounts are vouchers_paid; pending balances are reported separately.",
            "date_basis": "data_as_of is the last source-system update for the line, not a payment or invoice date.",
            "mta_pattern": "CityBase card-fee lines in a department are 100% Direct Payments, none carries a contract number, and positive fees appear in at least 3 fiscal years.",
        },
        "input_sha256": {"fee_codes": fee_sha, "processor_other": other_sha, "contracts": con_sha, "parent_result": parent_sha},
        "headline": {
            "card_fees_all_vendors": card_total,
            "card_fees_direct_share_pct": direct_share(card_total),
            "processor_card_fees": stats(proc_card), "processor_direct_share_pct": direct_share(stats(proc_card)),
            "processor_po_lines": [{k: r.get(k) for k in ("fiscal_year", "department_code", "vendor", "voucher", "purchase_order", "contract_number", "vouchers_paid")}
                                   for r in proc_card if r["purchase_order"] != DIRECT],
            "non_processor_card_fees": stats(nonproc_card),
            "po_card_fee_vendors": po_card_vendors, "po_card_fee_contracts": po_card_contracts,
            "po_card_fee_departments": sorted({r["department_code"] for r in po_card}),
            "departments_with_card_fees": len(dept_table),
            "departments_100pct_direct": depts_all_direct,
            "citybase_card_fees": cb_total, "citybase_mta": cb_mta, "citybase_non_mta": cb_nonmta,
            "citybase_mta_share_pct": format((D(cb_mta["paid_usd"]) / D(cb_total["paid_usd"]) * 100).quantize(Decimal("0.01")), "f"),
            "citybase_departments": len(cb_dept),
            "non_mta_departments_matching_mta_pattern": non_mta_matching,
            "citybase_card_fee_po_lines": cb_po_lines,
        },
        "card_fees_by_year": card_by_year,
        "mta_po_card_fees_by_year": {y: v["paid_usd"] for y, v in by_year([r for r in po_card if r["department_code"] == "MTA"]).items()},
        "citybase_bank_service_fee_po_amounts_usd": sorted({usd(D(r["vouchers_paid"])) for r in bank if r["vendor"] == CITYBASE and r["purchase_order"] != DIRECT}, key=Decimal),
        "citybase_departments_after_top8": {
            "departments": [d["department_code"] for d in cb_dept[8:]],
            "paid_usd": usd(sum((D(d["paid_usd"]) for d in cb_dept[8:]), Decimal(0))),
            "lines": sum(d["lines"] for d in cb_dept[8:]),
            "matching_mta_pattern": sum(d["matches_mta_pattern"] for d in cb_dept[8:]),
        },
        "card_fees_by_department": dept_table,
        "card_fees_by_vendor": vendor_table,
        "citybase_card_fees_by_department": cb_dept,
        "citybase_other_spending_fy2020_2026_by_sub_object": cb_other_by_sub,
        "citybase_bank_service_fee": cb_bank_fee,
        "acquirer_change": acquirer,
        "processor_contract_reconciliation": reconciliation,
        "gateway_ceiling_sensitivity": gateway_sensitivity,
        "named_processor_search": processor_search,
        "bank_service_fees": {"all": stats(bank), "vendors_over_1000": bank_vendors},
        "parent_cross_check": parent_check,
    }
    (OUT / "result.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")

    top = [(d["department_code"], d["department"].split(" ", 1)[1] if " " in d["department"] else d["department"], d)
           for d in dept_table[:10]]
    rest = dept_table[10:]
    rest_po = [d for d in rest if d["po_lines"]]
    rest_note = (f"The other {len(rest)} departments: ${sum(D(d['paid_usd']) for d in rest):,.2f}, "
                 + ("all Direct Payments." if not rest_po else
                    "all Direct Payments except " + "; ".join(f"{d['po_lines']} PO line(s) in {d['department_code']} (${D(d['po_paid_usd']):,.2f})" for d in rest_po) + "."))
    (OUT / "chart.svg").write_text(draw_chart(top, card_total, rest_note))


if __name__ == "__main__":
    main()
