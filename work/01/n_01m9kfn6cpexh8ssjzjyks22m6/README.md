San Francisco departments paid **$38.21 million** in card-processing fees to four payment companies from FY2020 through FY2026. Every dollar except one $5,070 voucher was recorded as a “Direct Payment”, with no purchase order and no contract number. The Municipal Transportation Agency (MTA) is the largest payer but not unusual: 16 other departments pay CityBase the same way. The Treasurer holds a $7 million First Data card-processing contract that shows $0 paid, while 13 departments paid First Data $2.58 million in card fees without citing it.

## What was found?

This node follows up parent `n_01m9k122fa34mp7jxvz25tdg0z`. The parent found that MTA paid CityBase Inc. $12,300,066.70 in card fees from FY2024 through FY2026, all marked “Direct Payments”. This node widens the scope to every department, every payee in the card-fee accounts and FY2020–FY2026. The replay first rebuilds the parent's 190 vouchers and their total to the cent.

**Citywide card fees.** The ledger has three card-fee accounts: `Credit Card Processing Fees`, `Bank Merchant Fee` and `Credit Card Fee Capacity Chrgs`. They hold 9,734 voucher lines worth $62,846,323.09 across 26 departments. Of that, $38,216,659.02 (60.81%) was paid as Direct Payments. The remaining $24,629,664.07 was paid under numbered POs. Every PO line names a contract.

| Payee in card-fee accounts | Role | Paid FY2020–FY2026 | Paid as Direct Payments | Departments | Contract on any line |
|---|---|---:|---:|---:|---|
| CityBase Inc. | payment gateway | $26,733,631.00 | 99.98% | 19 | 1 line (`1000009944`) |
| Bank of America NT & SA | card acquirer until FY2025 | $8,372,194.50 | 100% | 20 | none |
| First Data Merchant Services LLC | card acquirer from FY2025 | $2,580,823.71 | 100% | 13 | none |
| American Express Co | card network | $527,960.84 | 100% | 11 | none |
| **Four processors** | | **$38,214,610.05** | **99.99%** | | |
| LAZ Parking, Conduent, IPS Group, Impark, Mackay Meters, IMCO Parking | MTA garage, citation and meter operators | $24,553,952.92 | 0% | MTA only | always |
| Collection Solutions Software | TTX collections software | $73,172.00 | 3.46% | TTX only | mostly |

The processors' only PO-linked card-fee line is Homelessness and Supportive Housing (HSS) voucher `0259837901`. It was paid $5,070.00 under PO `000067809202` and CityBase gateway contract `1000009944`, with a source update of 2023-07-07.

**Departments.** Twenty-three of the 26 departments paid all card fees as Direct Payments. Only MTA, TTX and HSS used a PO, and in MTA and TTX the PO lines go to operators rather than processors. After MTA ($52.25M, 53.01% direct), the largest payers are Building Inspection ($3.53M), Port ($1.87M), Airport ($1.14M), Recreation and Park ($0.86M) and TTX ($0.84M). All five are at least 91.54% direct; TTX is the only one below 100%. See `/out/chart.svg`.

**Does any other department match MTA's CityBase pattern?** Yes, sixteen do. We define the pattern as every CityBase card-fee line paid directly, with no contract number, and positive fees in at least three fiscal years. MTA accounts for $23,813,733.89 of CityBase card fees (89.08%). The other 18 departments paid $2,919,897.11.

| Department | CityBase card fees FY2020–FY2026 | Lines | Years with fees | Matches pattern |
|---|---:|---:|---:|---|
| MTA | $23,813,733.89 | 343 | 7 | yes |
| Port (PRT) | $1,471,475.64 | 88 | 7 | yes |
| Treasurer-Tax Collector (TTX) | $762,182.16 | 351 | 7 | yes |
| City Administrator (ADM) | $419,359.59 | 300 | 7 | yes |
| Public Health (DPH) | $129,708.67 | 353 | 7 | yes |
| HSS | $67,516.33 | 86 | 7 | no (one PO line) |
| Rent Board (RNT) | $28,155.82 | 43 | 5 | yes |
| Building Inspection (DBI) | $18,840.31 | 91 | 7 | yes |
| 11 smaller departments | $22,658.59 | 746 | — | 10 yes; Police (2 years) no |

The Port's pattern looks like MTA's: one card-fee voucher about every month, each around $21,000–$27,000, all “Direct Payments”. Examples include `0350155701` (2025-07-16, $25,958.61), `0369893801` (2025-12-19, $22,001.60) and `0394512301` (2026-06-25, $25,235.40). TTX, which administers the CityBase contracts, pays its own CityBase card fees the same way ($762,182.16).

**Bank of America to First Data.** Bank of America card fees run from FY2020 until a last non-zero source update on 2025-04-24. First Data card fees first appear on 2024-12-19. The supplier register lists contract `1000032495`, “TTX-Credit & Debit Card Processing”. It runs April 15, 2024 to April 14, 2028, with a $7,000,000 ceiling and $0 paid. All 698 First Data card-fee lines ($2,580,823.71) are dated within that term. None cites the contract or a PO. Building Inspection ($1,030,681.63), MTA ($824,667.14) and Airport ($322,139.51) are the largest. No Bank of America card-fee line carries a contract number.

**Named processors with no hits.** No FY2020–FY2026 voucher vendor matches Elavon, Fiserv, Stripe, Square, Link2Gov, Official Payments, Paymentus, Paymentech, Global Payments, TSYS, Worldpay or PayPal. “Heartland” matches only Heartland School Solutions ($1,252 in subscriptions), with nothing in card-fee accounts. Kubra ($1.85M) is the Public Utilities Commission's e-billing vendor and is paid only under its two contracts. Its lines are not card-fee accounts.

## What might it suggest?

These recurring, multi-million-dollar processor fees are paid outside the purchase-order system almost everywhere. A resident therefore cannot link the fees to a rate schedule from the public ledger. The rule question is the same one the parent raised, now citywide. The Controller's direct-voucher route is meant for limited expenses. For purchases under Chapter 21, the City's purchasing guide sends departments with an existing contract to issue a PO or follow the contract's special instructions. [Controller's voucher dataset](https://data.sf.gov/api/views/n9pm-xkyq) · [City purchasing guide](https://www.sf.gov/step-by-step--purchasing-decision-tree)

Two records show that card fees *can* run through contracts.

- **MTA once had one.** Contract `1000009213` with Link2Gov Corp is titled “Merchant/Credit Card Fees”. It was sole-sourced under MTA authority, ran from March 1, 2018 to February 28, 2021 and had a $1,000,000 ceiling. Its $25,004.15 register payment equals its eight PO-linked vouchers in FY2018–FY2019 exactly. No successor contract with this title appears for CityBase or First Data.
- **Operator contracts carry them.** $24.55M of MTA card fees went through garage, meter and citation contracts, every line with a contract number. Those PO-routed fees, $4.79M–$7.53M a year in FY2020–FY2023, stopped after FY2023, when the Impark and LAZ garage contracts reached their recorded April 16, 2023 end date.

The processor contracts never absorb the fees. For all six processor contracts checked, the register's paid amount equals the vouchers that cite the contract, to the cent. Gateway contract `1000009944` shows $1,470,487.00 paid, mostly professional services and licences. If FY2020–FY2026 CityBase card fees counted against it, the total would be $28,204,118.00, or 74.22% of its $38,000,000 ceiling. That figure is a sensitivity check only.

## What could innocently explain it?

- **The pattern is a citywide accounting practice, not an MTA choice.** Sixteen other departments, including the Treasurer that manages the contracts, book CityBase fees identically. The parent's narrower suspicion of MTA is ruled out. The open question is now about citywide treatment.
- **The fees may sit outside the contract amount.** Processor fees are usually a percentage of each payment collected, often netted from deposits. The Treasurer may treat them as banking costs that are not charged against a contract ceiling. That would explain the $0 paid on First Data `1000032495` and the PO-linked CityBase lines, which are fixed licences, services and $1,690–$4,950 service charges. Unresolved: the register supplies no fee exhibit or special billing instruction.
- **The vouchers may record settlements rather than invoices.** Monthly lines of about the same size, one per department and fund, fit a deposit-netting or settlement entry. Twenty-five processor lines are negative, which suggests credits. The extract gives no settlement period, card volume or rate.
- **Bank of America may have its own banking agreement.** Its fees could be governed by the City's depository arrangement, which this register search would not show. Bank of America payees were not searched by name because the bank also receives debt-service payments.

## How can a resident reproduce it?

The four official queries were pinned on December 11–12, 2026. Each returned fewer rows than its limit. The links may show later data revisions; the archived bytes can be checked against the SHA-256 digests in `inputs.lock`.

1. **Card and bank fee lines, all departments, FY2020–FY2026 (15,666 rows).** Query `n9pm-xkyq` for `fiscal_year between '2020' and '2026' AND sub_object in ('Bank Merchant Fee','Bank Service Fee','Credit Card Fee Capacity Chrgs','Credit Card Processing Fees')`.
2. **All other lines for named processors (1,038 rows).** Query `n9pm-xkyq` for FY2020–FY2026 vendors matching the 18 name patterns, or any line citing the six processor contracts, excluding query 1's rows.
3. **Supplier register, prime contractors (17 rows).** Query `cqi5-hm2d` for the same 18 patterns in `prime_contractor`, plus the processor and operator contract numbers.
4. **Supplier register, team suppliers (10 rows).** The same 18 patterns in `project_team_supplier`. The search is split in two to keep each URL under 2,048 characters, and the replay merges the rows.
5. **Parent result** `3b3ebc10b527a7fed528f713cce9d218f2f1deac22717ad55f6d165f38845786`, pinned with `westmarch fetch r2 … --source-node n_01m9k122fa34mp7jxvz25tdg0z`.

The full query URLs are in `inputs.lock`. To recalculate, keep the three card-fee sub-objects and sum `vouchers_paid` as decimal dollars. Split rows by whether `purchase_order` equals `Direct Payments`, then group by `department_code` and `vendor`. Count voucher strings with leading zeros preserved. For contracts, sum `vouchers_paid` over all lines whose `contract_number` matches and compare the result with the register's `pmt_amt`.

```sh
WESTMARCH_SANDBOX_IMAGE=westmarch-science:ci westmarch check work/01/n_01m9kfn6cpexh8ssjzjyks22m6 --summary
```

Outputs:

- `/out/result.json` holds all tables, the contract reconciliation, the named-processor search and the parent cross-check.
- `/out/citybase_non_mta_card_fee_lines.csv` is the dated list of the 2,058 non-MTA CityBase card-fee lines.
- `/out/first_data_card_fee_lines.csv` is the dated list of the 698 First Data card-fee lines.
- `/out/chart.svg` shows card fees by department.

Dates are the `data_as_of` source-update dates, not payment dates. The CSVs contain only departments, public voucher, PO and contract IDs, funds and amounts.

## Handoff for Wave 3

1. **CA-PRR to the Treasurer.** Request First Data `1000032495` and CityBase `1000009944` fee schedules, any clause that puts processing fees outside the not-to-exceed amount and the instruction that departments pay fees by direct voucher. **Kill condition:** a written rule that interchange and processing fees are banking costs netted from deposits outside the contract amount.
2. **Settlement crosswalk.** Match one Port voucher (`0369893801`) and one Building Inspection First Data voucher to their merchant statements: period, gross volume, rate and fixed charges.
3. **MTA garage fees after FY2023.** Find out whether the $4.79M–$7.53M a year previously passed through garage operator POs moved to direct CityBase or First Data fees, or to a successor operator contract.
