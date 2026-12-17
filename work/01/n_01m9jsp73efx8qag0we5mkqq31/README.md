# Two city contracts capped at $9.9M, just under the $10M Board approval line, were paid over $10M

San Francisco's own contract records show two contracts with a spending limit of $9,900,000 that the city paid past both that limit and $10 million. Under the City Charter, contracts of $10 million or more need a vote of the Board of Supervisors. Out of 566 city contracts with limits between $9 million and $10 million, these are the only two where payments ran past the limit. Together they were paid $873,274 more than their limits allow.

![Paid vs. contract limit](chart.svg)

## What we found

| | Public Health: nursing assistants | City Administrator: citywide car rentals |
|---|---|---|
| Company | Cross Country Staffing Inc | Enterprise Rent-A-Car Company of SF LLC |
| Contract ID | 1000022021 | 1000021398 (term contract TC68117) |
| Term in city records | 2021-12-20 to 2024-06-30 | 2021-05-01 to 2025-01-31 |
| Spending limit ("agreed amount") | $9,900,000 | $9,900,000 |
| Paid | $10,449,108.20 | $10,224,165.83 |
| Paid over the limit | $549,108.20 | $324,165.83 |
| Paid over $10M | $449,108.20 | $224,165.83 |

Payments by fiscal year (July–June), from the city's Vendor Payments ledger:

- **1000022021 (Cross Country):** FY2022 $1,175,086.87 · FY2023 $5,666,900.14 · FY2024 $3,607,121.19 = $10,449,108.20 (matches the contract record to the cent).
- **1000021398 (Enterprise):** FY2022 $1,908,458.59 · FY2023 $2,788,545.19 · FY2024 $2,929,800.75 · FY2025 $2,597,960.48 = $10,224,765.01 (within $600 of the contract record). Police, the Public Utilities Commission, Elections, the Sheriff and five other departments paid from it.

The Cross Country contract started smaller. The Health Commission approved it on 2021-10-05 at **$7,056,000** (including a 12% cushion for extra costs) through 2023-06-30, under RFP 6-2021, with the memo naming contract ID 1000022021. The city's records later show a $9,900,000 limit running a year longer, through 2024-06-30. Final payments were **$3,393,108 (48%) above** what the Health Commission approved.

The records leave blank who raised the Cross Country limit from $7.056M to $9.9M, and when.

## What it might suggest

- **Board of Supervisors approval.** City Charter Section 9.118(b) requires a Board of Supervisors resolution for contracts with expected spending of $10 million or more, and for changes that add more than $500,000. Setting the limit at $9.9M keeps a contract below that vote. Both contracts ended up costing more than $10M. The Cross Country overage ($549,108) is also more than the $500,000 change threshold.
- **Paying past the contract limit.** The limit is the most the city agreed to pay. Payments above it need an approved amendment, and the city's own records show none.
- **A repeated $9.9M setting.** Public Health has set other Cross Country staffing contracts at exactly $9,900,000 too (1000035642, registered nurses, and 1000035644, other nursing staff, both FY2026). We found no Board resolution for this nursing-assistant contract. The separate traveling-nurse contract with the same company (1000014620, $85.6M) did go to the Board.

## Innocent explanations and what we checked

1. **Data glitch from subcontractor rows.** In this dataset, big contracts are split into one row per subcontractor, and the prime contractor's row alone can look "over the limit." Both of these contracts have exactly one row, so the limit and the payments are the whole contract. We also checked every contract at the contract level, not row by row.
2. **A newer amendment that hasn't reached the dataset yet.** The data is current as of 2026-12-06. Both contracts ended 2 to 2.5 years earlier (2024-06-30 and 2025-01-31), so a raised limit should be on record by now. Not fully ruled out: an approval might exist on paper without being entered.
3. **Board approved it anyway.** We searched Board of Supervisors resolutions for both companies. We found Board votes on other Cross Country contracts (traveling nurses, Amendment 2, $25.9M, later $85.6M) and on Enterprise's airport rental-car lease. We found none for contract 1000022021 or for citywide rental contract TC68117/1000021398. The Legistar search API refused automated queries (HTTP 403), so this check used web search and is not complete.
4. **Payments recorded against the wrong contract.** The Vendor Payments ledger independently links the same dollar totals to these contract numbers, vendors and departments, year by year.
5. **Payments after the contract ended.** Cross Country's payments all fall in FY2022–FY2024, inside its term. Enterprise's last payments are in FY2025 (July 2024–June 2025), and its term ended 2025-01-31. The ledger gives fiscal years, not exact dates, so it does not show whether any Enterprise payment came after the term ended. Its replacement contract TC68118 (1000035005, $7.5M) started 2025-01-01.

Still unresolved: the dates and approvals behind the Cross Country increase from $7.056M to $9.9M, and whether anyone signed off on paying past $9.9M. A records request to the Department of Public Health and the Office of Contract Administration for the amendments to 1000022021 and 1000021398 would settle it.

## Exact evidence

All three pinned files are public San Francisco open-data queries (data.sf.gov), downloaded 2026-12-11:

1. Contract records for both contracts (Supplier Contracts, dataset cqi5-hm2d)
   `https://data.sf.gov/resource/cqi5-hm2d.json?$where=contract_no%20in(%271000022021%27,%271000021398%27)&$order=contract_no&$limit=50`
   SHA-256 `0a099d3bd7fe8e6a35098d563ccecdfc938d78b333505f8d1f8a58ac2394fa6f`
2. Payments by fiscal year and department (Vendor Payments (Vouchers), dataset n9pm-xkyq)
   `https://data.sf.gov/resource/n9pm-xkyq.json?$select=contract_number,fiscal_year,department,vendor,sum(vouchers_paid)%20as%20paid,count(*)%20as%20lines&$where=contract_number%20in(%271000022021%27,%271000021398%27)&$group=contract_number,fiscal_year,department,vendor&$order=contract_number,fiscal_year,department&$limit=500`
   SHA-256 `f65d0bc5327b01c936216b7903e958969763a6708bd18e8f40e58187d5ddf561`
3. Every contract with a limit from $9M up to $10M, totaled per contract (the 566-contract comparison group)
   `https://data.sf.gov/resource/cqi5-hm2d.json?$select=contract_no,department,max(prime_contractor)%20as%20prime,max(contract_title)%20as%20title,sum(agreed_amt)%20as%20agreed,sum(pmt_amt)%20as%20paid,count(*)%20as%20n&$group=contract_no,department&$having=sum(agreed_amt)%20%3E=%209000000%20AND%20sum(agreed_amt)%20%3C%2010000000&$order=contract_no&$limit=5000`
   SHA-256 `1c8bb64775d6194d73bc1de8bbb1bb65f95a7f8eb59ddd3573124ef8b457eba9`

Referenced but not pinned (they list individual staff names, so they stay out of the archive):

- Health Commission contract summary for 1000022021, meeting 2021-10-05: `https://media.api.sf.gov/documents/Signed_HC_Memo_Cross_Country_for_CNA.cleaned.pdf` (SHA-256 of our copy `316b55a7457e3e5c03c099c402ba5d56c09430061e04061ab1c8d941a52b4d25`)
- Health Commission contracts report, 2021-12-07 (traveling-nurse contract 1000014620 and its Board history): `https://media.api.sf.gov/documents/December_7_2021_Monthly_HC_Report_Template.cleaned_1.pdf` (SHA-256 `7aa71be5b5c33700887eef61f140717dd45d45b6a7e321fa57001bd291a296de`)

### Check it yourself

Open query 1 and compare `agreed_amt` (9900000) with `pmt_amt` for each contract. Add up `paid` in query 2 for each contract number. In query 3, count the rows where `paid` is greater than `agreed`. You will find two, both shown above. `run.py` does the same arithmetic offline and writes `result.json` and `chart.svg`.
