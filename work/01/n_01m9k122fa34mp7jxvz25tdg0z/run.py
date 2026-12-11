"""Reconcile the full MTA / CityBase extract, including zeros and other expense codes."""
from collections import Counter
from decimal import Decimal
import hashlib
import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse

INPUTS = Path("/inputs")
OUT = Path("/out")
DIRECT = "Direct Payments"
CARD = "Credit Card Processing Fees"


def read_pins():
    records, hashes = {}, {}
    for item in json.loads((INPUTS / "manifest.json").read_bytes()):
        digest = item["sha256"]
        raw = (INPUTS / digest).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == digest
        url = urlparse(item["canonicalId"])
        dataset = Path(url.path).stem
        assert url.netloc == "data.sf.gov" and dataset not in records
        rows = json.loads(raw)
        assert 0 < len(rows) < int(parse_qs(url.query)["$limit"][0])
        records[dataset], hashes[dataset] = rows, digest
    return records, hashes


def amount(row):
    return Decimal(row["vouchers_paid"])


def dollars(value):
    assert value == value.quantize(Decimal("0.01"))
    return format(value, ".2f")


def summarize(rows):
    return {
        "rows": len(rows),
        "distinct_voucher_ids": len({r["voucher"] for r in rows}),
        "positive_paid_rows": sum(amount(r) > 0 for r in rows),
        "zero_paid_rows": sum(amount(r) == 0 for r in rows),
        "negative_paid_rows": sum(amount(r) < 0 for r in rows),
        "paid_usd": dollars(sum((amount(r) for r in rows), Decimal(0))),
        "pending_usd": dollars(sum((Decimal(r["vouchers_pending"]) for r in rows), Decimal(0))),
        "pending_retainage_usd": dollars(sum((Decimal(r["vouchers_pending_retainage"]) for r in rows), Decimal(0))),
        "direct_marker_rows": sum(r.get("purchase_order") == DIRECT for r in rows),
        "blank_po_rows": sum(not r.get("purchase_order") for r in rows),
        "numbered_po_count": len({r["purchase_order"] for r in rows if r.get("purchase_order", "").isdigit()}),
        "missing_contract_number_rows": sum(not r.get("contract_number") for r in rows),
    }


def grouped(rows, field):
    return {k: summarize([r for r in rows if r[field] == k]) for k in sorted({r[field] for r in rows})}


def is_card(row):
    return row["object"] == "Other Current Expenses" and row["sub_object"] == CARD


def draw_chart(annual, total):
    width = 450
    unit = Decimal(1_000_000)
    maximum = max(Decimal(s["paid_usd"]) for s in annual.values())
    ceiling = int((maximum / unit).to_integral_value(rounding="ROUND_CEILING"))
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="840" height="370" viewBox="0 0 840 370" role="img" aria-labelledby="title desc">',
             '<title id="title">MTA card fees paid to CityBase Inc.</title>',
             '<desc id="desc">Annual payments in US dollars. Each card-fee record carries the Direct Payments label.</desc>',
             '<rect width="840" height="370" fill="#faf9f5"/>',
             '<g font-family="Arial, Helvetica, sans-serif" fill="#152d37">',
             '<text x="32" y="35" font-size="15" letter-spacing="1.4">SAN FRANCISCO  /  MUNICIPAL TRANSPORTATION AGENCY</text>',
             '<text x="32" y="81" font-size="32" font-weight="bold">Card fees paid to CityBase Inc.</text>',
             f'<text x="32" y="114" font-size="18">${Decimal(total["paid_usd"]):,.2f} across {total["positive_paid_rows"]} records with a positive payment</text>']
    for idx, (year, stats) in enumerate(sorted(annual.items())):
        y = 148 + idx * 49
        paid = Decimal(stats["paid_usd"])
        bar = paid * width / (unit * ceiling)
        parts.extend([f'<text x="32" y="{y+20}" font-size="17">FY{year}</text>',
                      f'<rect x="122" y="{y}" width="{bar:.2f}" height="27" rx="2" fill="#116a70"/>',
                      f'<text x="{122+bar+12:.2f}" y="{y+20}" font-size="17" font-weight="bold">${paid:,.2f}</text>'])
    parts.extend(['<path d="M122 284H572" stroke="#86969a"/>',
                  '<text x="122" y="305" font-size="14">$0</text>',
                  f'<text x="572" y="305" font-size="14" text-anchor="end">${ceiling} million</text>',
                  '<text x="32" y="345" font-size="16">All card-fee records show “Direct Payments” in the purchase order field.</text>',
                  '</g></svg>'])
    return "\n".join(parts) + "\n"


def main():
    records, hashes = read_pins()
    rows = sorted(records["n9pm-xkyq"], key=lambda r: (r["fiscal_year"], r["voucher"]))
    contracts = records["cqi5-hm2d"]
    assert all(r["department_code"] == "MTA" and r["vendor"] == "CityBase Inc." for r in rows)
    assert len({r["voucher"] for r in rows}) == len(rows)
    assert all(r["prime_contractor"] == r["project_team_supplier"] == "CityBase, Inc." for r in contracts)
    cards = [r for r in rows if is_card(r)]
    assert cards and all(r["purchase_order"] == DIRECT and not r.get("contract_number") for r in cards)
    bank = [r for r in rows if r["sub_object"] == "Bank Service Fee"]
    numbered = [r for r in rows if r.get("purchase_order", "").isdigit()]
    direct = [r for r in rows if r.get("purchase_order") == DIRECT]
    assert len(rows) == len(cards) + len(bank) + len(numbered)
    assert all(r["purchase_order"] == DIRECT for r in bank)

    years = grouped(cards, "fiscal_year")
    summary = summarize(cards)
    contract_links = []
    for c in contracts:
        linked = [r for r in rows if r.get("contract_number") == c["contract_no"]]
        overlap = [fy for fy in years if c["term_start_date"][:10] <= f"{fy}-06-30"
                   and c["term_end_date"][:10] >= f"{int(fy)-1}-07-01"]
        contract_links.append({**c, "overlapping_fiscal_years": overlap,
                               "linked_voucher_ids": [r["voucher"] for r in linked],
                               "linked_po_numbers": sorted({r["purchase_order"] for r in linked}),
                               "linked_paid_usd": summarize(linked)["paid_usd"]})

    result = {
        "scope": "CityBase Inc., MTA, FY2024–FY2026. Full vendor and department extract across expense codes.",
        "date_basis": "data_as_of is the source-system update timestamp. The voucher extract supplies no payment or invoice date.",
        "unit": "Public voucher field as published, with leading zeros. A voucher ID is not a count of bank transfers.",
        "input_sha256": hashes,
        "all_records": summarize(rows), "card_processing": summary,
        "card_processing_by_year": years, "card_processing_by_fund": grouped(cards, "fund"),
        "distinct_update_dates_with_positive_card_fees": len({r["data_as_of"][:10] for r in cards if amount(r) > 0}),
        "largest_positive_card_fee_voucher": max(cards, key=amount)["voucher"],
        "all_direct_including_bank_fees": summarize(direct),
        "bank_fees_only": summarize(bank), "numbered_po_records": summarize(numbered),
        "contract_cross_check": {
            "matched_contracts": len({c["contract_no"] for c in contracts}),
            "contract_rows_by_department": dict(sorted(Counter(c["department_code"] for c in contracts).items())),
            "mta_registered_contracts": len({c["contract_no"] for c in contracts if c["department_code"] == "MTA"}),
            "contracts": contract_links,
        },
        "vouchers": [{**r, "contract_number": r.get("contract_number"), "vouchers_paid": dollars(amount(r))}
                     for r in rows],
    }
    (OUT / "result.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    (OUT / "chart.svg").write_text(draw_chart(years, summary))


if __name__ == "__main__":
    main()
