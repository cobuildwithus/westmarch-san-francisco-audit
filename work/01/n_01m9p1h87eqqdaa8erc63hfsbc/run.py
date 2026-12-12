"""Reconcile payments on two $9.9M San Francisco contracts against their recorded award.

Offline: reads pinned inputs listed in /inputs/manifest.json and writes evidence to /out.
"""
import csv
import hashlib
import io
import json
import re
import sys
import zlib
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

PARENT = "n_01m9k8dev36gc8gkxpdasq9enx"
OUT = Path("/out")
HERE = Path(__file__).resolve().parent
CEILING = Decimal("9900000")
CHARTER_BOARD = Decimal("10000000")
CHARTER_MOD = Decimal("500000")

TARGETS = {
    "1000022021": {"label": "Public Health · Cross Country Staffing Inc. (nursing assistants)",
                   "dept": "DPH", "supplier": "CROSS COUNTRY STAFFING INC"},
    "1000021398": {"label": "City Administrator · Enterprise Rent-A-Car Co. of SF (citywide rentals)",
                   "dept": "ADM", "supplier": "ENTERPRISE RENT-A-CAR COMPANY OF SF LLC"},
}


def D(x):
    return Decimal(str(x)) if x not in (None, "") else Decimal("0")


def money(x):
    return f"{Decimal(x):.2f}"


def load_inputs():
    manifest = json.loads(Path("/inputs/manifest.json").read_text())
    lock = json.loads((HERE / "inputs.lock").read_text())
    with (HERE / "sources.tsv").open() as f:
        roles = {r["origin"]: r for r in csv.DictReader(f, delimiter="\t")}
    expected = {v["canonicalId"]: v for v in lock}
    assert len(expected) == len(manifest) == len(roles), (len(expected), len(manifest), len(roles))
    data = {}
    for item in manifest:
        url, digest = item["canonicalId"], item["sha256"]
        assert expected[url]["sha256"] == roles[url]["sha256"] == digest, url
        raw = (Path("/inputs") / digest).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == digest, url
        data[roles[url]["role"]] = {"raw": raw, "sha256": digest, "url": url}
    return data


def pdf_text(raw):
    """Decompress FlateDecode streams and return the shown text strings (stdlib only)."""
    parts = []
    for m in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", raw, re.S):
        try:
            parts.append(zlib.decompress(m.group(1)))
        except zlib.error:
            continue
    blob = b"".join(parts)
    strings = re.findall(rb"\(((?:\\.|[^\\)])*)\)\s*Tj", blob, re.S)
    out = []
    for s in strings:
        s = s.replace(b"\\\r", b"").replace(b"\\\n", b"")
        s = re.sub(rb"\\([()\\])", rb"\1", s)
        out.append(s.decode("latin-1"))
    return " ".join(out)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    data = load_inputs()
    contracts = json.loads(data["contracts"]["raw"])
    vouchers = json.loads(data["vouchers"]["raw"])
    orders = json.loads(data["orders"]["raw"])
    ethics_hist = json.loads(data["ethics_hist"]["raw"])
    ethics_cur = json.loads(data["ethics_current"]["raw"])
    minutes = pdf_text(data["bos_minutes"]["raw"])

    reg = {}
    for r in contracts:
        if r.get("project_team_constituent", "Prime Contractor") != "Prime Contractor":
            continue
        reg.setdefault(r["contract_no"], []).append(r)
    snapshot = sorted({r["data_as_of"] for r in contracts})

    results = {}
    excess_rows = []
    fy_rows = []
    sibling_rows = []
    series = {}
    for cno, meta in TARGETS.items():
        rows = reg[cno]
        assert len(rows) == 1, (cno, len(rows))
        c = rows[0]
        assert c["department_code"] == meta["dept"] and c["prime_contractor"] == meta["supplier"]
        agreed, reg_paid, consumed, remaining = (D(c[k]) for k in ("agreed_amt", "pmt_amt", "consumed_amt", "remaining_amt"))
        term_start, term_end = c["term_start_date"][:10], c["term_end_date"][:10]

        v = [r for r in vouchers if r["contract_number"] == cno]
        v.sort(key=lambda r: (r["data_as_of"], r["voucher"], r["purchase_order"], D(r["vouchers_paid"])))
        paid = sum(D(r["vouchers_paid"]) for r in v)
        credits = [r for r in v if D(r["vouchers_paid"]) < 0]
        pending = sum(D(r.get("vouchers_pending")) + D(r.get("vouchers_pending_retainage")) for r in v)
        by_fy = defaultdict(lambda: [0, Decimal(0)])
        by_dept = defaultdict(lambda: [0, Decimal(0)])
        for r in v:
            by_fy[r["fiscal_year"]][0] += 1
            by_fy[r["fiscal_year"]][1] += D(r["vouchers_paid"])
            by_dept[r["department_code"]][0] += 1
            by_dept[r["department_code"]][1] += D(r["vouchers_paid"])
        for fy in sorted(by_fy):
            fy_rows.append({"contract_no": cno, "fiscal_year": fy, "voucher_lines": by_fy[fy][0],
                            "paid_usd": money(by_fy[fy][1])})

        # Cumulative path by source-update timestamp (approximate payment timing).
        cum = Decimal(0)
        crossings = {}
        pts = []
        for r in v:
            cum += D(r["vouchers_paid"])
            day = r["data_as_of"][:10]
            for name, th in (("ceiling_9_9M", CEILING), ("charter_10M", CHARTER_BOARD)):
                if cum > th and name not in crossings:
                    crossings[name] = {"date_updated": day, "fiscal_year": r["fiscal_year"],
                                       "purchase_order": r["purchase_order"], "voucher": r["voucher"]}
            if cum > CEILING:
                excess_rows.append({"contract_no": cno, "date_updated": day, "fiscal_year": r["fiscal_year"],
                                    "department": r["department_code"], "purchase_order": r["purchase_order"],
                                    "voucher": r["voucher"], "paid_usd": money(D(r["vouchers_paid"])),
                                    "cumulative_usd": money(cum)})
            if pts and pts[-1][0] == day:
                pts[-1] = (day, cum)
            else:
                pts.append((day, cum))
        series[cno] = pts
        after_term = sum(D(r["vouchers_paid"]) for r in v if r["data_as_of"][:10] > term_end)
        by_term_end = paid - after_term

        o = [r for r in orders if r["contract_number"] == cno]
        po_paid = sum(D(r.get("paid")) for r in o)
        po_open = sum(D(r.get("open_balance")) for r in o)
        last_upd_by_po = defaultdict(str)
        for r in v:
            last_upd_by_po[r["purchase_order"]] = max(last_upd_by_po[r["purchase_order"]], r["data_as_of"][:10])
        po_after_term = [r for r in o if r["purchase_order_date"][:10] > term_end]
        po_date_after_last_payment = [r["purchase_order"] for r in o
                                      if last_upd_by_po.get(r["purchase_order"])
                                      and r["purchase_order_date"][:10] > last_upd_by_po[r["purchase_order"]]]

        # Same supplier, same department, overlapping term.
        sibs = []
        for sno, srows in reg.items():
            s = srows[0]
            if sno == cno or s["prime_contractor"] != meta["supplier"]:
                continue
            overlap = s["term_start_date"][:10] <= term_end and s["term_end_date"][:10] >= term_start
            sibs.append(s)
            sibling_rows.append({"target": cno, "contract_no": sno, "department": s["department_code"],
                                 "title": s["contract_title"], "term_start": s["term_start_date"][:10],
                                 "term_end": s["term_end_date"][:10], "agreed_usd": money(D(s["agreed_amt"])),
                                 "paid_usd": money(D(s["pmt_amt"])), "remaining_usd": money(D(s["remaining_amt"])),
                                 "overlaps_target_term": overlap})
        same_dept_overlap = [s for s in sibs if s["department_code"] == meta["dept"]
                             and s["term_start_date"][:10] <= term_end and s["term_end_date"][:10] >= term_start]
        successor = [s["contract_no"] for s in sibs if s["department_code"] == meta["dept"]
                     and s["term_start_date"][:10] > term_start and s["term_start_date"][:10] <= term_end
                     and s["term_end_date"][:10] > term_end]

        results[cno] = {
            "group": meta["label"],
            "department": meta["dept"],
            "title": c["contract_title"],
            "purchasing_authority": c["purchasing_authority"],
            "term": [term_start, term_end],
            "register": {"agreed_usd": money(agreed), "paid_usd": money(reg_paid),
                         "open_orders_usd": money(consumed), "remaining_usd": money(remaining),
                         "remaining_recomputed_usd": money(agreed - reg_paid - consumed)},
            "vouchers": {"lines": len(v), "distinct_vouchers": len({r["voucher"] for r in v}),
                         "paid_usd": money(paid), "credit_lines": len(credits),
                         "credits_usd": money(sum(D(r["vouchers_paid"]) for r in credits)),
                         "pending_usd": money(pending), "paying_departments": len(by_dept),
                         "by_department": {k: {"lines": n, "paid_usd": money(s)} for k, (n, s) in sorted(by_dept.items())}},
            "orders": {"purchase_order_lines": len(o), "paid_usd": money(po_paid), "open_balance_usd": money(po_open),
                       "po_dated_after_term_end": len(po_after_term),
                       "paid_on_po_dated_after_term_end_usd": money(sum(D(r.get("paid")) for r in po_after_term)),
                       "po_date_later_than_last_voucher_update": len(po_date_after_last_payment),
                       "po_date_later_examples": po_date_after_last_payment[-3:]},
            "reconciliation": {"vouchers_minus_register_usd": money(paid - reg_paid),
                               "orders_minus_vouchers_usd": money(po_paid - paid)},
            "excess_over_award_usd": money(paid - agreed),
            "excess_pct_of_award": float(round((paid - agreed) / agreed * 100, 2)),
            "excess_over_charter_modification_threshold": (paid - agreed) > CHARTER_MOD,
            "total_over_charter_10M": paid >= CHARTER_BOARD,
            "crossings_by_update_date": crossings,
            "paid_updated_after_term_end_usd": money(after_term),
            "paid_updated_by_term_end_usd": money(by_term_end),
            "excess_by_term_end_usd": money(by_term_end - agreed),
            "same_supplier_same_department_overlapping": [
                {"contract_no": s["contract_no"], "agreed_usd": money(D(s["agreed_amt"])),
                 "paid_usd": money(D(s["pmt_amt"])), "remaining_usd": money(D(s["remaining_amt"])),
                 "term": [s["term_start_date"][:10], s["term_end_date"][:10]], "title": s["contract_title"]}
                for s in same_dept_overlap],
            "later_same_dept_contracts_starting_within_term": successor,
        }

    # Board file 210830: which register contract does its ceiling and term describe?
    seg_i = minutes.find("210830")
    seg = minutes[seg_i: seg_i + 1100] if seg_i >= 0 else ""
    head = minutes[max(0, seg_i - 200): seg_i] if seg_i >= 0 else ""
    m_amt = re.search(r"not to\s+exceed \$([\d,]+)", seg)
    m_term = re.search(r"term of (\w+ \d+, \d{4}), through (\w+ \d+, \d{4})", seg)
    m_res = re.search(r"Resolution No\.\s+(\d{3}-\d{2})", seg)
    bos_amt = D(m_amt.group(1).replace(",", "")) if m_amt else None
    matches = []
    if bos_amt is not None:
        for sno, srows in reg.items():
            s = srows[0]
            if D(s["agreed_amt"]) == bos_amt:
                matches.append({"contract_no": s["contract_no"], "term": [s["term_start_date"][:10], s["term_end_date"][:10]],
                                "department": s["department_code"]})
    board = {"file": "210830", "found_in_minutes": seg_i >= 0,
             "resolution": m_res.group(1) if m_res else None,
             "not_to_exceed_usd": money(bos_amt) if bos_amt is not None else None,
             "term_text": list(m_term.groups()) if m_term else None,
             "mentions_cross_country": "Cross Country" in seg and "Cross Country" in head,
             "register_contracts_with_same_amount": matches,
             "covers_1000022021": any(x["contract_no"] == "1000022021" for x in matches)}

    # Ethics filings (corporate fields only).
    def norm(x):
        return (x or "").upper()
    eth = []
    for r in ethics_hist:
        text = " ".join(norm(r.get(k)) for k in ("contractdescription", "amendmentdescription", "descriptionofamount", "bidrfpnumber"))
        eth.append({"dataset": "ite2-5y3b", "contractor": r.get("contractorname"), "date": (r.get("contractdate") or "")[:10],
                    "board_file": r.get("contractfilenumber"), "board": r.get("boardname"),
                    "description": r.get("contractdescription"),
                    "cites_target_id_or_scope": any(t in text for t in ("1000022021", "1000021398", "68117", "NURSING ASSIST", "PCA", "VEHICLE RENTAL"))})
    for r in ethics_cur:
        text = " ".join(norm(r.get(k)) for k in ("contract_description", "amendment_description", "bid_rfp_number"))
        eth.append({"dataset": "jfh2-v623", "contractor": r.get("contractor_name"), "date": (r.get("contract_approval_date") or "")[:10],
                    "board_file": r.get("file_number_bos"), "board": None, "description": r.get("contract_description"),
                    "cites_target_id_or_scope": any(t in text for t in ("1000022021", "1000021398", "68117", "NURSING ASSIST", "PCA", "VEHICLE RENTAL"))})

    cc = results["1000022021"]
    combined = None
    if cc["same_supplier_same_department_overlapping"]:
        big = [s for s in cc["same_supplier_same_department_overlapping"] if s["term"][1] == cc["term"][1]]
        if big:
            auth = sum(D(s["agreed_usd"]) for s in big) + CEILING
            pd = sum(D(s["paid_usd"]) for s in big) + D(cc["vouchers"]["paid_usd"])
            combined = {"contracts": [s["contract_no"] for s in big] + ["1000022021"],
                        "combined_authority_usd": money(auth), "combined_paid_usd": money(pd),
                        "combined_remaining_usd": money(auth - pd),
                        "note": "Same supplier, department and end date. A coding explanation, not verified."}

    tests = [
        {"id": "register_overrun", "question": "Does the City's own register record negative remaining authority?",
         "outcome": all(D(r["register"]["remaining_usd"]) < 0 for r in results.values())},
        {"id": "credits", "question": "Do credits or pending items erase the excess?",
         "outcome": not any(D(r["excess_over_award_usd"]) <= 0 for r in results.values())},
        {"id": "excess_in_all_three_files", "question": "Is the excess over $9.9M present in the register, the voucher file and the PO summary alike?",
         "outcome": all(D(r["register"]["paid_usd"]) > CEILING and D(r["vouchers"]["paid_usd"]) > CEILING and D(r["orders"]["paid_usd"]) > CEILING for r in results.values()),
         "detail": {k: r["reconciliation"] for k, r in results.items()}},
        {"id": "late_runoff", "question": "Is the whole excess explained by payments updated after the term ended?",
         "outcome": any(D(r["excess_by_term_end_usd"]) <= 0 for r in results.values()),
         "detail": {k: r["excess_by_term_end_usd"] for k, r in results.items()}},
        {"id": "board_210830_covers_target", "question": "Does Board file 210830 describe contract 1000022021?",
         "outcome": board["covers_1000022021"]},
        {"id": "ethics_id_link", "question": "Does any contract-approval filing cite either ID, TC68117 or the nursing-assistant/rental scope?",
         "outcome": any(e["cites_target_id_or_scope"] for e in eth)},
    ]
    supported = (tests[0]["outcome"] and tests[1]["outcome"] and tests[2]["outcome"]
                 and not tests[3]["outcome"] and not tests[4]["outcome"] and not tests[5]["outcome"])

    result = {
        "claimedState": "supported" if supported else "ruled_out",
        "claim": "Payments recorded against two $9.9M contracts exceed their recorded award in the City's own register; "
                 "no ID-linked public amendment or Board approval was found. Not evidence of loss or wrongdoing.",
        "parent": PARENT,
        "register_snapshot": snapshot,
        "contracts": results,
        "cross_country_combined_registry_authority": combined,
        "board_file_210830": board,
        "ethics_filings": {"rows": len(eth), "current_dataset_rows": len(ethics_cur), "filings": eth},
        "tests": tests,
        "denominators": {"voucher_lines": len(vouchers), "po_lines": len(orders),
                         "register_rows_same_suppliers": len(contracts)},
        "unknowns": [
            "Executed agreements and any amendment for 1000022021 or 1000021398 are not in open data.",
            "data_as_of is the last source update, not a payment or invoice date; timing is approximate.",
            "purchase_order_date can post-date every payment on a PO, so it reflects a later revision.",
        ],
        "inputs": {k: {"sha256": v["sha256"], "url": v["url"]} for k, v in data.items()},
    }
    (OUT / "result.json").write_text(json.dumps(result, indent=1))

    def write_csv(name, rows):
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=list(rows[0].keys()), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
        (OUT / name).write_text(buf.getvalue())

    write_csv("excess_vouchers.csv", excess_rows)
    write_csv("fiscal_year_payments.csv", fy_rows)
    write_csv("same_supplier_contracts.csv", sibling_rows)
    (OUT / "chart.svg").write_text(chart(series, results))
    print(json.dumps({"claimedState": result["claimedState"],
                      "excess": {k: r["excess_over_award_usd"] for k, r in results.items()}}))
    return 0


def chart(series, results):
    W, H, L, R, T, B = 720, 430, 70, 20, 40, 100
    allpts = [p for s in series.values() for p in s]
    days = sorted({d for d, _ in allpts} | {r["term"][1] for r in results.values()})

    def dnum(d):
        y, m, dd = map(int, d.split("-"))
        return y * 372 + (m - 1) * 31 + dd
    x0, x1 = dnum(days[0]), dnum(days[-1])
    ymax = 11_000_000

    def X(d):
        return L + (dnum(d) - x0) / (x1 - x0) * (W - L - R)

    def Y(v):
        return T + (1 - float(v) / ymax) * (H - T - B)
    colors = {"1000022021": "#1f77b4", "1000021398": "#d95f02"}
    names = {"1000022021": "Cross Country Staffing · DPH · 1000022021",
             "1000021398": "Enterprise rentals · citywide · 1000021398"}
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="sans-serif" font-size="12">',
           f'<rect width="{W}" height="{H}" fill="white"/>',
           f'<text x="{L}" y="22" font-size="14" font-weight="bold">Cumulative payments vs the $9.9M recorded award</text>']
    for v in range(0, ymax + 1, 2_000_000):
        out.append(f'<line x1="{L}" x2="{W-R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#eee"/>')
        out.append(f'<text x="{L-6}" y="{Y(v)+4:.1f}" text-anchor="end">${v/1e6:.0f}M</text>')
    for yr in range(int(days[0][:4]), int(days[-1][:4]) + 1):
        d = f"{yr}-01-01"
        if days[0] <= d <= days[-1]:
            out.append(f'<text x="{X(d):.1f}" y="{H-B+18}" text-anchor="middle">{yr}</text>')
    out.append(f'<line x1="{L}" x2="{W-R}" y1="{Y(CEILING):.1f}" y2="{Y(CEILING):.1f}" stroke="#c00" stroke-dasharray="5,3"/>')
    out.append(f'<text x="{L+4}" y="{Y(CEILING)-5:.1f}" fill="#c00">Recorded award $9.9M</text>')
    for i, (cno, pts) in enumerate(series.items()):
        path = " ".join(f"{'M' if j == 0 else 'L'}{X(d):.1f},{Y(v):.1f}" for j, (d, v) in enumerate(pts))
        out.append(f'<path d="{path}" fill="none" stroke="{colors[cno]}" stroke-width="2"/>')
        te = results[cno]["term"][1]
        out.append(f'<line x1="{X(te):.1f}" x2="{X(te):.1f}" y1="{T}" y2="{H-B}" stroke="{colors[cno]}" stroke-dasharray="2,3"/>')
        out.append(f'<text x="{X(te)-4:.1f}" y="{Y(400000 + 700000 * i):.1f}" text-anchor="end" fill="{colors[cno]}">term ends {te}</text>')
        out.append(f'<rect x="{L}" y="{H-B+34+18*i}" width="12" height="3" fill="{colors[cno]}"/>')
        out.append(f'<text x="{L+18}" y="{H-B+39+18*i}">{names[cno]}: ${float(results[cno]["vouchers"]["paid_usd"])/1e6:.2f}M paid</text>')
    out.append(f'<text x="{L}" y="{H-8}" fill="#555" font-size="11">x = voucher source-update date (approximate payment timing). Source: data.sf.gov n9pm-xkyq, cqi5-hm2d.</text>')
    out.append("</svg>")
    return "\n".join(out)


if __name__ == "__main__":
    sys.exit(main())
