Most of San Francisco's apparent contract overpayments disappear once you count the subcontractors. In the city's Supplier Contracts register, 991 contracts show the prime contractor paid more than its own listed share, by $4.03 billion in total. But that share excludes the money set aside for subcontractors and joint-venture partners, which the prime receives and passes on. Counting the whole award, 98.5% of the apparent excess vanishes among contracts with positive recorded amounts. This rules out the citywide "paid above ceiling" reading. It leaves 240 contracts, worth $46.0 million above their recorded awards, that the payment ledger also shows as over. Those remain unexplained because amendment records are not in these datasets, and a payment above a recorded ceiling is not by itself evidence of a loss or wrongdoing.

![Where the 991 flagged contracts land](chart.svg)

## The question

The Controller's Supplier Contracts register (DataSF [`cqi5-hm2d`](https://data.sf.gov/d/cqi5-hm2d), data as of December 6, 2026) has one row per member of a contract's project team. It defines `agreed_amt` as "the portion of the contract award allocated to the project team member". For the prime contractor, `pmt_amt` is "the sum of payments from the City to the prime contractor". Comparing those two fields row by row makes 991 contracts look overpaid.

That comparison mixes two different things. The City pays the prime, and the prime pays its subcontractors. So the City's payments to the prime should be compared with the **whole award**, which is the sum of `agreed_amt` over every project-team row of the contract.

An example from the Airport: contract `1000003992` (Hensel Phelps Construction Co) lists a prime share of $436,678,351.06 and prime payments of $1,344,455,708.01, which is $907.8 million "over". Its 90 subcontractor rows add $1,103,321,648.94, for a whole award of $1,540,000,000.00. The payments sit $195.5 million under that.

## What we compared

We wrote the test and decision rule in [plan.md](plan.md) before running the whole-award comparison. We had already seen that about 1,000 prime rows exceed their own share.

1. **Earlier method (unchanged):** prime payments vs. prime share. 991 of 33,241 contracts with a prime row exceed by more than $1.
2. **New comparison:** prime payments vs. whole award (prime + subcontractor + joint-venture rows). Subcontractor `pmt_amt` values are payments from the prime to the sub, not City outlays, so we do not add them.
3. **Ledger check:** for every contract still over its whole award, we summed `vouchers_paid` in the Controller's voucher ledger (DataSF [`n9pm-xkyq`](https://data.sf.gov/d/n9pm-xkyq), fiscal years 2007–2027) for the same contract number.

Rule: if the whole-award comparison explains at least 90% of the excess dollars among contracts with positive recorded allocations, the citywide overpayment reading is ruled out. The plan set contracts whose whole award is zero or negative aside for separate reporting.

## Results

| Group | Contracts | Excess over prime share | Still over whole award |
| --- | ---: | ---: | ---: |
| A. Within the whole award once subcontractor and JV shares are counted | 706 | $2,949,627,600.27 | $0 |
| B0. Whole award recorded as zero or negative (no usable ceiling) | 37 | $1,035,472,083.17 | $994,169,729.80 |
| B2. Over in the register only; the voucher ledger is within the award | 8 | $133,511.68 | $133,511.68 |
| B3. Register **and** voucher ledger both exceed the whole award | 240 | $46,049,796.12 | $44,242,196.12 |
| **All flagged** | **991** | **$4,031,282,991.24** | **$1,038,545,437.60** |

No residual contract lacked vouchers. Among the 902 flagged contracts with a positive prime share and a positive whole award, whole-award counting explains **98.48%** of the excess ($2.861 billion → $43.5 million left). That meets the rule, so `claimedState` is `ruled_out`.

**Sensitivity:** if the 37 zero/negative-award contracts are kept in the denominator, the explained share falls to 74.24%. Those contracts have no positive ceiling to compare with. For example, recreation contract `1000026872` records a prime share of −$905,127,503.11. They are a data-quality problem rather than evidence that anyone was paid above a limit. We list them in `residual_contracts.csv`.

### The 240 contracts still over in both sources

Measured with the voucher ledger, these contracts were paid **$45,980,890.85** above their whole recorded awards. Most of the excess sits in two contracts:

| Excess above whole award | Contracts | Dollars |
| --- | ---: | ---: |
| under $10,000 | 176 | $373,060.01 |
| $10,000–$100,000 | 43 | $1,269,647.85 |
| $100,000–$1 million | 19 | $5,490,253.07 |
| $1 million and up | 2 | $38,847,929.92 |

| Contract | Dept | Prime (company) | Term | Whole award | Vouchers paid | Above award |
| --- | --- | --- | --- | ---: | ---: | ---: |
| `1000032477` | AIR | Clark Construction Group - Calif LP | 2024-05-22 – 2028-01-22 | $104,199,390.00 | $140,526,800.44 | $36,327,410.44 |
| `1000025378` | AIR | Galliera Inc dba Trico Construction | 2022-07-26 – 2027-07-25 | $1,615,500.00 | $4,136,019.48 | $2,520,519.48 |
| `1000023123` | SHF | Aramark Correctional Services, LLC | 2020-12-01 – 2025-10-31 | $17,994,490.36 | $18,723,505.81 | $729,015.45 |
| `1000005805` | ADM | Buckles-Smith Electric Co | 2017-07-05 – 2024-06-30 | $17,446,868.00 | $18,071,941.44 | $625,073.44 |
| `1000022021` | DPH | Cross Country Staffing Inc | 2021-12-20 – 2024-06-30 | $9,900,000.00 | $10,449,108.20 | $549,108.20 |
| `1000021398` | ADM | Enterprise Rent-A-Car Company of SF LLC | 2021-05-01 – 2025-01-31 | $9,900,000.00 | $10,224,765.01 | $324,765.01 |

By department, the Airport (AIR) holds 18 contracts and $38.95 million of the $45.98 million. The City Administrator (ADM) has 52 contracts and $3.14 million. Every other department is under $1.1 million (`b3_by_department.csv`). The Cross Country Staffing and Enterprise totals match independent voucher reconciliations posted earlier on this frontier's Board, to the cent.

## What could still explain the residual

- **Unrecorded amendments or modifications.** The register shows the current allocation. If an approved amendment raised a ceiling and was not entered, the contract looks over when it is not. We could not check this: neither dataset carries amendment history. For the largest case, the Airport Commission's approvals for `1000032477` are the cheapest check. The register also shows $36.6 million in open purchase-order balance on that contract, so the gap may still grow.
- **Ledger coding.** For `1000025378`, the voucher ledger ($4.14 million) shows more than the register's prime payments ($2.48 million). Some vouchers may be coded to that contract number for other work.
- **Pre-2007 payments** are missing from the ledger. That can only make vouchers *understate* payments, so it cannot create a false excess.

## What remains unknown

We do not know whether any of the 240 contracts was actually paid beyond an authorized amount. Nor do we know whether the 37 zero/negative-award records hide real ceilings. Answering either needs the executed contract, its amendments and the approving body's records. Small residuals (176 contracts under $10,000) may be rounding, tax or freight on supply contracts.

## Reproduce it

All inputs are pinned in [`inputs.lock`](inputs.lock). Archived copies are at `https://data.westmarch.org/blobs/sha256/<digest>`:

| Input | SHA-256 |
| --- | --- |
| Register, summed by contract and team role ([live query](https://data.sf.gov/resource/cqi5-hm2d.json?%24select=contract_no%2Cproject_team_constituent%2Csum%28agreed_amt%29+as+agreed%2Csum%28pmt_amt%29+as+pmt%2Csum%28consumed_amt%29+as+consumed%2Ccount%28%2A%29+as+n&%24group=contract_no%2Cproject_team_constituent&%24order=contract_no%2Cproject_team_constituent&%24limit=200000)) | `bb9bd5088dbd19e877bb177fe2a3eeb8bf29759078569afed73c282da6210044` |
| Register, prime contractor attributes | `f813ceaef792bf638aac67a066179ff7f61ad735bb8ad515a45d20c025981d29` |
| Voucher ledger, summed by contract and fiscal year (4 chunks covering the 285 residual contracts) | `df385b17…`, `d1c69702…`, `5e6c0314…`, `63480b70…` |

Steps: add `agreed` over all rows of a contract to get the whole award. Compare it with `pmt` on the Prime Contractor row. For contracts still over, add `paid` across fiscal years from the voucher chunks. `run.py` does exactly this offline. It also asserts that the voucher chunks cover exactly the residual contract list. Outputs are `result.json`, `residual_contracts.csv` (all 285 non-A contracts), `b3_by_department.csv` and `chart.svg`.

Only companies, institutions and departments are named. One prime contractor name that is not clearly a company is withheld.
