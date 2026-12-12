"""Do apparent contract overpayments in San Francisco's Supplier Contracts
register survive once subcontractor shares and the voucher ledger are counted?

Offline: reads pinned DataSF queries listed in /inputs/manifest.json, writes /out.
"""
import csv
import hashlib
import io
import json
import re
from collections import defaultdict
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

TOL = 1.0  # dollars
INP = Path("/inputs")
OUT = Path("/out")
assert OUT.is_dir()

# ---------------------------------------------------------------- inputs
team_rows, prime_attr, voucher_rows, voucher_lists = None, None, [], []
for item in json.loads((INP / "manifest.json").read_text()):
    raw = (INP / item["sha256"]).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == item["sha256"]
    cid = item["canonicalId"]
    q = parse_qs(urlsplit(cid).query)
    data = json.loads(raw)
    assert isinstance(data, list) and len(data) < int(q["$limit"][0]), "possible truncation"
    if "cqi5-hm2d" in cid and "project_team_constituent" in q["$group"][0]:
        team_rows = data
    elif "cqi5-hm2d" in cid:
        prime_attr = data
    elif "n9pm-xkyq" in cid:
        voucher_rows += data
        voucher_lists.append(re.findall(r"'(\d+)'", q["$where"][0]))
    else:
        raise SystemExit("unexpected input " + cid)
assert team_rows and prime_attr and voucher_rows

f = lambda v: float(v or 0)

# ---------------------------------------------------------------- contracts
C = defaultdict(lambda: defaultdict(float))
missing_no = 0
role_rows = defaultdict(int)
for r in team_rows:
    k = r.get("contract_no")
    role = r.get("project_team_constituent") or "Unspecified"
    role_rows[role] += int(r.get("n", 0))
    if not k:
        missing_no += int(r.get("n", 0))
        continue
    c = C[k]
    c["award"] += f(r.get("agreed"))
    if role == "Prime Contractor":
        c["prime_agreed"] += f(r.get("agreed"))
        c["prime_paid"] += f(r.get("pmt"))
        c["has_prime"] = 1
    else:
        c["others_agreed"] += f(r.get("agreed"))
        c["others_paid_by_prime"] += f(r.get("pmt"))
        c["n_others"] += int(r.get("n", 0))

attr = {}
for r in prime_attr:
    attr.setdefault(r.get("contract_no"), r)

CORP = re.compile(
    r"\b(INC|INCORPORATED|LLC|L\.L\.C|LLP|LP|L\.P|LTD|CORP|CORPORATION|CO|COMPANY|COMPANIES|JV|"
    r"JOINT VENTURE|GROUP|BUILDERS|CONSTRUCTION|CONSTRUCTORS|ENGINEERS|ENGINEERING|PARTNERS|ASSOCIATES|"
    r"SERVICES|INTERNATIONAL|AMERICA|USA|PIPELINE|PIPELINES|BROS|SYSTEMS|TECHNOLOGIES|ARCHITECTS|"
    r"CONTRACTORS|INFRASTRUCTURE|HOLDINGS|AUTHORITY|DISTRICT|FOUNDATION|CENTER|COUNCIL|UNIVERSITY)\b",
    re.I,
)


def entity(name):
    name = (name or "").strip()
    return name if name and CORP.search(name) else "[withheld: not clearly a company]"


# ---------------------------------------------------------------- tests
contracts = [k for k, c in C.items() if c["has_prime"]]
flagged = [k for k in contracts if C[k]["prime_paid"] > C[k]["prime_agreed"] + TOL]

expected_voucher_set = sorted(k for k in flagged if C[k]["prime_paid"] > C[k]["award"] + TOL)
pinned = sorted(x for lst in voucher_lists for x in lst)
assert pinned == expected_voucher_set, "voucher queries must cover exactly the residual contracts"

V = defaultdict(float)
VFY = defaultdict(list)
VN = defaultdict(int)
for r in voucher_rows:
    k = r["contract_number"]
    V[k] += f(r.get("paid"))
    VN[k] += int(r.get("n", 0))
    if r.get("fiscal_year"):
        VFY[k].append(int(r["fiscal_year"]))

rows = []
for k in flagged:
    c = C[k]
    excess = c["prime_paid"] - c["prime_agreed"]
    residual = max(0.0, c["prime_paid"] - max(c["award"], c["prime_agreed"]))
    if c["prime_paid"] <= c["award"] + TOL:
        cat = "A_within_whole_award"
    elif c["award"] <= 0:
        cat = "B0_nonpositive_award"
    else:
        v = V.get(k, 0.0)
        if VN.get(k, 0) == 0:
            cat = "B1_no_vouchers"
        elif v > c["award"] + TOL:
            cat = "B3_vouchers_also_exceed_award"
        else:
            cat = "B2_vouchers_within_award"
    a = attr.get(k, {})
    rows.append(
        dict(
            contract_no=k,
            department_code=a.get("department_code", ""),
            prime_contractor=entity(a.get("prime_contractor")),
            purchasing_authority=a.get("purchasing_authority", ""),
            sole_source_flg=a.get("sole_source_flg", ""),
            term_start=(a.get("term_start_date") or "")[:10],
            term_end=(a.get("term_end_date") or "")[:10],
            prime_agreed=round(c["prime_agreed"], 2),
            others_agreed=round(c["others_agreed"], 2),
            whole_award=round(c["award"], 2),
            register_prime_paid=round(c["prime_paid"], 2),
            excess_over_prime_share=round(excess, 2),
            excess_over_whole_award=round(residual, 2),
            voucher_paid=round(V[k], 2) if k in V else "",
            voucher_lines=VN.get(k, ""),
            voucher_fy=(f"{min(VFY[k])}-{max(VFY[k])}" if VFY.get(k) else ""),
            voucher_excess_over_award=(round(V[k] - c["award"], 2) if k in V and c["award"] > 0 else ""),
            category=cat,
        )
    )


def summarize(sel):
    out = {}
    for cat in sorted({r["category"] for r in sel}):
        g = [r for r in sel if r["category"] == cat]
        out[cat] = {
            "contracts": len(g),
            "excess_over_prime_share_usd": round(sum(r["excess_over_prime_share"] for r in g), 2),
            "excess_over_whole_award_usd": round(sum(r["excess_over_whole_award"] for r in g), 2),
        }
        if cat == "B3_vouchers_also_exceed_award":
            out[cat]["voucher_excess_over_award_usd"] = round(sum(r["voucher_excess_over_award"] for r in g), 2)
    return out


def h1_share(sel):
    ex = sum(r["excess_over_prime_share"] for r in sel)
    rem = sum(r["excess_over_whole_award"] for r in sel)
    return ex, rem, (1 - rem / ex) if ex else None


ex_all, rem_all, share_all = h1_share(rows)
pos = [r for r in rows if r["prime_agreed"] > 0 and r["whole_award"] > 0]
ex_pos, rem_pos, share_pos = h1_share(pos)

# primary population: positive allocations (non-positive ones are reported separately, per plan)
claimed = "ruled_out" if share_pos >= 0.90 else "supported"

b3 = sorted([r for r in rows if r["category"] == "B3_vouchers_also_exceed_award"],
            key=lambda r: -r["voucher_excess_over_award"])
dept = defaultdict(lambda: [0, 0.0])
for r in b3:
    dept[r["department_code"]][0] += 1
    dept[r["department_code"]][1] += r["voucher_excess_over_award"]
dept_table = [
    {"department_code": d, "contracts": n, "voucher_excess_over_award_usd": round(x, 2)}
    for d, (n, x) in sorted(dept.items(), key=lambda kv: -kv[1][1])
]

bands = []
for lo, hi, lab in [(0, 1e4, "under $10k"), (1e4, 1e5, "$10k-$100k"), (1e5, 1e6, "$100k-$1M"), (1e6, 1e12, "$1M and up")]:
    g = [r for r in b3 if lo < r["voucher_excess_over_award"] <= hi]
    bands.append({"band": lab, "contracts": len(g), "voucher_excess_over_award_usd": round(sum(r["voucher_excess_over_award"] for r in g), 2)})

data_as_of = sorted({r.get("data_as_of", "")[:10] for r in prime_attr if r.get("data_as_of")})

result = {
    "question": "Do contracts where the prime contractor was paid more than its own allocation remain over the whole award once subcontractor and joint-venture shares, and the Controller's voucher ledger, are counted?",
    "claimedState": claimed,
    "decisionRule": "ruled_out if counting whole-award shares explains >=90% of excess dollars among contracts with positive allocations; otherwise supported",
    "registerDataAsOf": data_as_of,
    "denominators": {
        "register_rows_by_role": dict(role_rows),
        "rows_without_contract_no_excluded": missing_no,
        "contracts_with_prime_row": len(contracts),
        "flagged_prime_paid_above_prime_share": len(flagged),
        "flagged_with_positive_prime_and_whole_award": len(pos),
    },
    "excessDollars": {
        "all_flagged": {"excess_over_prime_share_usd": round(ex_all, 2), "remaining_over_whole_award_usd": round(rem_all, 2), "share_explained_by_whole_award": round(share_all, 4)},
        "positive_allocations_primary": {"excess_over_prime_share_usd": round(ex_pos, 2), "remaining_over_whole_award_usd": round(rem_pos, 2), "share_explained_by_whole_award": round(share_pos, 4)},
    },
    "categories_all_flagged": summarize(rows),
    "categories_definitions": {
        "A_within_whole_award": "prime payments <= sum of agreed amounts over all project-team rows (subcontractor/JV shares explain the gap)",
        "B0_nonpositive_award": "whole recorded award is zero or negative (data-quality; no ceiling to compare)",
        "B1_no_vouchers": "residual excess, but no vouchers carry this contract number",
        "B2_vouchers_within_award": "residual excess in the register only; voucher ledger total is within the whole award",
        "B3_vouchers_also_exceed_award": "both register and voucher ledger exceed the whole recorded award; unresolved (amendments not in these data)",
    },
    "b3_excess_bands": bands,
    "b3_by_department": dept_table,
    "b3_top10": [
        {k: r[k] for k in ("contract_no", "department_code", "prime_contractor", "term_start", "term_end", "whole_award", "register_prime_paid", "voucher_paid", "voucher_excess_over_award", "voucher_fy")}
        for r in b3[:10]
    ],
    "limits": [
        "agreed_amt is the register's current allocation; approved amendments or modifications missing from the register would make a ceiling look too low.",
        "Voucher totals cover all fiscal years present in n9pm-xkyq (FY2007 onward); earlier payments are absent.",
        "Subcontractor pmt_amt rows are prime-to-sub payments and are not City outlays; they are not added to City payments.",
        "A payment above a recorded ceiling is a reporting discrepancy, not evidence of loss or wrongdoing.",
    ],
}
(OUT / "result.json").write_text(json.dumps(result, indent=1))

fields = list(rows[0].keys())
residual_rows = sorted([r for r in rows if r["category"] != "A_within_whole_award"],
                       key=lambda r: (r["category"], -r["excess_over_whole_award"]))
buf = io.StringIO()
w = csv.DictWriter(buf, fieldnames=fields)
w.writeheader()
w.writerows(residual_rows)
(OUT / "residual_contracts.csv").write_text(buf.getvalue())

buf = io.StringIO()
w = csv.DictWriter(buf, fieldnames=["department_code", "contracts", "voucher_excess_over_award_usd"])
w.writeheader()
w.writerows(dept_table)
(OUT / "b3_by_department.csv").write_text(buf.getvalue())

# ---------------------------------------------------------------- chart
cats = result["categories_all_flagged"]
labels = [
    ("A_within_whole_award", "Within whole award once subcontractor/JV shares counted", "#4C8BF5"),
    ("B0_nonpositive_award", "Whole award recorded as zero or negative", "#9AA0A6"),
    ("B2_vouchers_within_award", "Register only; voucher ledger within award", "#F4B400"),
    ("B1_no_vouchers", "No vouchers carry the contract number", "#BDC1C6"),
    ("B3_vouchers_also_exceed_award", "Register and vouchers both exceed whole award", "#DB4437"),
]
total = len(flagged)
W, bar_w, y0 = 760, 560, 70
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{y0 + 44 * len(labels) + 40}" font-family="Helvetica,Arial,sans-serif" font-size="13">',
       '<rect width="100%" height="100%" fill="#ffffff"/>',
       f'<text x="16" y="26" font-size="16" font-weight="bold" fill="#202124">{total} contracts where the prime was paid more than its own share</text>',
       '<text x="16" y="48" fill="#5f6368">Where each one lands after counting subcontractor shares and the voucher ledger (DataSF cqi5-hm2d, n9pm-xkyq)</text>']
for i, (key, lab, col) in enumerate(labels):
    n = cats.get(key, {}).get("contracts", 0)
    y = y0 + i * 44
    wpx = max(2, bar_w * n / total)
    svg.append(f'<text x="16" y="{y + 12}" fill="#202124">{lab}</text>')
    svg.append(f'<rect x="16" y="{y + 18}" width="{wpx:.1f}" height="16" fill="{col}"/>')
    svg.append(f'<text x="{16 + wpx + 6:.1f}" y="{y + 31}" fill="#202124">{n}</text>')
svg.append("</svg>")
(OUT / "chart.svg").write_text("\n".join(svg))
print(json.dumps({"claimedState": claimed, "flagged": len(flagged), "categories": {k: v["contracts"] for k, v in cats.items()}}))
