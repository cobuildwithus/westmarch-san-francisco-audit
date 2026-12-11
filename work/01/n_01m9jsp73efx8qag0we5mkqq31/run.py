import json
from collections import defaultdict
from pathlib import Path

CONTRACTS_SHA = "0a099d3bd7fe8e6a35098d563ccecdfc938d78b333505f8d1f8a58ac2394fa6f"
VOUCHERS_SHA = "f65d0bc5327b01c936216b7903e958969763a6708bd18e8f40e58187d5ddf561"
SCAN_SHA = "1c8bb64775d6194d73bc1de8bbb1bb65f95a7f8eb59ddd3573124ef8b457eba9"
BOARD_APPROVAL_LINE = 10_000_000
HEALTH_COMMISSION_APPROVED_CNA = 7_056_000

manifest = {item["sha256"]: item for item in json.loads(Path("/inputs/manifest.json").read_text())}


def load(sha):
    return json.loads(Path(manifest[sha]["path"]).read_text())


contract_rows = defaultdict(list)
for row in load(CONTRACTS_SHA):
    contract_rows[row["contract_no"]].append(row)

vouchers = defaultdict(lambda: defaultdict(float))
for row in load(VOUCHERS_SHA):
    vouchers[row["contract_number"]][row["fiscal_year"]] += float(row["paid"])

contracts = []
for contract_no, rows in sorted(contract_rows.items()):
    prime = next(r for r in rows if r["project_team_constituent"] == "Prime Contractor")
    ceiling = sum(float(r["agreed_amt"]) for r in rows)
    paid = sum(float(r["pmt_amt"]) for r in rows)
    by_year = {fy: round(v, 2) for fy, v in sorted(vouchers[contract_no].items())}
    contracts.append({
        "contract_no": contract_no,
        "title": prime["contract_title"],
        "department": prime["department"],
        "prime_contractor": prime["prime_contractor"],
        "purchasing_authority": prime["purchasing_authority"],
        "term_start": prime["term_start_date"][:10],
        "term_end": prime["term_end_date"][:10],
        "ceiling_usd": round(ceiling, 2),
        "paid_usd": round(paid, 2),
        "paid_over_ceiling_usd": round(paid - ceiling, 2),
        "paid_over_board_line_usd": round(paid - BOARD_APPROVAL_LINE, 2),
        "voucher_paid_by_fiscal_year": by_year,
        "voucher_paid_total_usd": round(sum(by_year.values()), 2),
        "data_as_of": prime["data_as_of"][:10],
    })

scan = load(SCAN_SHA)
over_ceiling = sorted(r["contract_no"] for r in scan if float(r["paid"]) > float(r["agreed"]))
cna = next(c for c in contracts if c["contract_no"] == "1000022021")

result = {
    "claimedState": "supported" if all(c["paid_usd"] > BOARD_APPROVAL_LINE > c["ceiling_usd"] for c in contracts) else "ruled_out",
    "contracts": contracts,
    "total_paid_over_ceiling_usd": round(sum(c["paid_over_ceiling_usd"] for c in contracts), 2),
    "cna_paid_over_health_commission_approval_usd": round(cna["paid_usd"] - HEALTH_COMMISSION_APPROVED_CNA, 2),
    "denominator": {
        "contracts_with_ceiling_9m_to_under_10m": len(scan),
        "of_those_paid_more_than_ceiling": len(over_ceiling),
        "contract_numbers": over_ceiling,
    },
}
Path("/out/result.json").write_text(json.dumps(result, indent=2))

width, bar_h, gap, left = 640, 34, 70, 230
scale = (width - left - 30) / 11_000_000
x_line = left + BOARD_APPROVAL_LINE * scale
parts = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{60 + gap * len(contracts) + 30}" font-family="sans-serif" font-size="13">',
    '<rect width="100%" height="100%" fill="#fff"/>',
    '<text x="12" y="24" font-size="15" font-weight="bold">Paid vs. contract limit (San Francisco Supplier Contracts)</text>',
]
for i, c in enumerate(contracts):
    y = 50 + i * gap
    parts.append(f'<text x="12" y="{y + 14}">{c["prime_contractor"][:28]}</text>')
    parts.append(f'<text x="12" y="{y + 30}" fill="#555">Contract {c["contract_no"]}</text>')
    parts.append(f'<rect x="{left}" y="{y}" width="{c["ceiling_usd"] * scale:.1f}" height="{bar_h / 2 - 2}" fill="#9aa5b1"/>')
    parts.append(f'<rect x="{left}" y="{y + bar_h / 2}" width="{c["paid_usd"] * scale:.1f}" height="{bar_h / 2 - 2}" fill="#c0392b"/>')
    parts.append(f'<text x="{left + 4}" y="{y + 12}" fill="#fff" font-size="11">limit ${c["ceiling_usd"]:,.0f}</text>')
    parts.append(f'<text x="{left + 4}" y="{y + bar_h - 7}" fill="#fff" font-size="11">paid ${c["paid_usd"]:,.0f}</text>')
y_end = 50 + gap * len(contracts)
parts.append(f'<line x1="{x_line:.1f}" y1="40" x2="{x_line:.1f}" y2="{y_end}" stroke="#000" stroke-dasharray="4 3"/>')
parts.append(f'<text x="{x_line - 150:.1f}" y="{y_end + 16}" font-size="11">$10M: Board of Supervisors approval line</text>')
parts.append("</svg>")
Path("/out/chart.svg").write_text("\n".join(parts))
