# Two $9.9 million city contracts were paid past their recorded award

San Francisco's own contract register shows two contracts, each with a recorded award of $9,900,000, that were paid more than that amount. Public Health paid Cross Country Staffing Inc. **$10,449,108.20** for certified nursing assistants and personal-care aides under contract `1000022021`, which is **$549,108.20 (5.5%) over** the award. The City Administrator's citywide rental contract with Enterprise Rent-A-Car Company of SF LLC, `1000021398`, was paid **$10,224,765.01** by nine departments, which is **$324,765.01 (3.3%) over**. Neither excess disappears when credits, late payments or the three city files are compared. We found no public record that ties a higher ceiling to either contract ID. These amendment records may exist outside open data, so this shows a recording gap to explain. It does not show a loss or wrongdoing.

![Cumulative payments against the $9.9M recorded award](chart.svg)

## What was found

| Contract (department · supplier) | Term | Recorded award | Paid (vouchers) | Over award | Register "remaining" |
|---|---|---:|---:|---:|---:|
| `1000022021` Public Health · Cross Country Staffing Inc. — "Certified Nursing Assist & PCA" | 2021-12-20 to 2024-06-30 | $9,900,000.00 | $10,449,108.20 | $549,108.20 | −$549,108.20 |
| `1000021398` City Administrator · Enterprise Rent-A-Car Co. of SF LLC — "TC68117 Citywide Vehicle Rentals" | 2021-05-01 to 2025-01-31 | $9,900,000.00 | $10,224,765.01 | $324,765.01 | −$328,466.52 |

- **Cross Country:** 1,106 voucher lines (1,105 voucher IDs) on 12 purchase-order lines, all paid by Public Health. FY2022 $1,175,086.87, FY2023 $5,666,900.14, FY2024 $3,607,121.19. The register, voucher file and order summary agree to the cent.
- **Enterprise:** 5,384 voucher lines on 258 purchase-order lines from nine departments. Police paid $4,171,868.00, Public Utilities $3,591,286.35, Elections $1,225,523.76, Sheriff $745,610.00, and five others $490,476.90. FY2022 $1,908,458.59, FY2023 $2,788,545.19, FY2024 $2,929,800.75, FY2025 $2,597,960.48. The register's paid total is $599.18 lower than the voucher sum, and the order summary is $92.89 higher. All three are above $9.9 million and above $10 million.
- Neither contract has any credit (negative) lines, pending payments or retainage. The register snapshot is dated 2026-12-06.
- `excess_vouchers.csv` lists every voucher line from the point where cumulative payments passed $9.9 million. That is 412 lines for Cross Country and 209 for Enterprise, with the update date, department, PO, voucher ID, amount and running total.

## What it might suggest

San Francisco Charter §9.118(b) requires Board of Supervisors approval for contracts with anticipated spending of $10 million or more. It also requires approval for a modification that changes a contract by more than $500,000. Both contracts were awarded $100,000 below the $10 million line and were then paid more than $10 million. Cross Country's excess of $549,108.20 is also larger than the $500,000 modification line. If the City raised the ceiling formally, a resolution should exist. If it did not, payments went past the authority the register shows.

## What could innocently explain it (and what we checked)

| Ordinary explanation | Test | Outcome |
|---|---|---|
| Credits or reversals net the excess away | Sum of signed voucher lines, pending and retainage | **No.** There are zero credits, and pending and retainage are $0. |
| One file is wrong | Register `pmt_amt`, voucher sum and PO summary compared | **No.** All three exceed $9.9M on both contracts. |
| Late invoices after the term ended (run-off) | Voucher lines whose source update is after the term end | **No.** Cross Country had $2,349.76 after its term, so $546,758.44 was already over by 2024-06-30. Enterprise had $103,954.82 after its term, so $220,810.19 was already over by 2025-01-31. |
| The Board approval found earlier covers this contract | Board file `210830`, read from the pinned 2022-03-01 minutes | **No.** Resolution 068-22 approved Amendment No. 3 for Cross Country "registry personnel", not to exceed **$85,639,013**, for July 1, 2019 – June 30, 2024. That amount and term match register contract **`1000014620`** ("DPH - Nurse Registry Staff") exactly, not `1000022021`. |
| Another approved filing names the contract | Ethics Commission contract-approval filings (historical and current) for both suppliers | **No.** 8 historical filings cite Board files 200933, 210830 and the Airport's 200332. None cites either ID, TC68117 or the nursing-assistant or rental scope. The current dataset has 0 rows for either supplier. |
| Spending was coded to the wrong one of two parallel contracts | Same supplier, same department, overlapping term | **Possible, unverified.** `1000014620` ($85.6M, ending the same day) had $6,784,247.26 unused. Together the two contracts stayed $6,235,139.06 under combined authority. The scopes differ (registered nurses vs aides). |
| Successor contract absorbed the spending | Later same-department contracts | For Enterprise, successor TC68118 (`1000035005`, $7.5M) started on 2025-01-01. The old contract still crossed $10M on its last week (2025-01-29) and kept paying until June 2025. For Cross Country, no same-scope contract started before its term ended. "Ancillary (Non RN) Registry" (`1000035644`, also $9.9M) began on 2025-07-01, a year later. |

**Unresolved:** executed agreements, amendment ledgers and any Board resolution specific to `1000022021` or OCA term contract TC68117 are not in open data. The register's `agreed_amt` may lag an executed amendment. That is the cheapest next test (see the handoff).

## Timing caveats

The voucher file has no payment or invoice date. The dates here come from `data_as_of`, the last update in the source system, so the crossing dates are approximate. Cross Country crossed $9.9M and $10M on updates dated 2024-03-14, in FY2024. Enterprise crossed $9.9M on 2025-01-23 and $10M on 2025-01-29. Purchase-order dates are not original order dates. On 114 of 258 Enterprise PO lines, the PO date is later than every voucher on that PO, for example `000085209901`, dated 2026-03-05. For this reason the "PO dated after term end" figure in `result.json` ($351,360.33 for Enterprise) is reported but not relied on.

## How to reproduce

The [source index](sources.tsv) gives each pinned query URL and SHA-256, and the [input lock](inputs.lock) holds the fetch receipts. Archive date is 2026-12-12, and the register rows carry the 2026-12-06 update.

1. **Register:** `cqi5-hm2d`, prime-contractor rows for both suppliers (`a995692a…`). Recompute remaining = `agreed_amt − pmt_amt − consumed_amt`.
2. **Vouchers:** `n9pm-xkyq`, every line with `contract_number` in (`1000022021`, `1000021398`) (`914e0bfb…`, 6,490 lines). Sum `vouchers_paid`, sort by `data_as_of`, voucher, PO and amount, and accumulate.
3. **Orders:** `p5r5-fd7g`, grouped by PO (`aaf550d0…`). Compare `paid` with the voucher sum.
4. **Board file 210830:** [2022-03-01 Board minutes PDF](https://sfbos.archive.sf.gov/sites/default/files/bag030122_minutes.pdf) (`474626f6…`). `run.py` decompresses the PDF text with the Python standard library and matches the not-to-exceed amount against every register `agreed_amt`.
5. **Ethics filings:** `ite2-5y3b` and `jfh2-v623`, contractor-name searches with corporate fields only (`6e010334…`, `37517e5f…`).

```sh
westmarch check work/01/n_01m9p1h87eqqdaa8erc63hfsbc --summary
```

Outputs: `result.json` (all measures, tests and denominators), `excess_vouchers.csv`, `fiscal_year_payments.csv`, `same_supplier_contracts.csv` and `chart.svg`. The pre-registered failure conditions are in [plan.md](plan.md). No individual is named. Board minutes vote lines are not extracted.
