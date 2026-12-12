San Francisco’s Public Library recorded $4,325,439.73 on 367 voucher lines in fiscal years that ended before the listed dates of the linked purchase orders. Three orders account for $3.78 million of that amount and change how we read an apparent 456-day overlap between two OverDrive licenses. The public order dates alone cannot establish when the Library first bought access or whether it paid twice.

## The five orders

The [original OverDrive investigation](https://westmarch.org/n/n_01m9k5j4rjj41mh42rx2gkxqx0) reported that purchase orders appeared on both sides of each license transition. We followed each order back to the fiscal year of its payments. San Francisco’s fiscal year ends June 30. Each amount below is the portion in a fiscal year that had already ended by the listed order date.

| Contract | Order key in the payment ledger | Listed PO date | Fiscal year | Voucher lines | Amount |
| --- | --- | --- | ---: | ---: | ---: |
| `1000009712` | `000041780101` | Jul 24, 2020 | 2020 | 13 | $456,118.84 |
| `1000020535` | `000050667501` | Nov 5, 2021 | 2021 | 37 | $92,729.12 |
| `1000020535` | `000053814601` | Jan 16, 2023 | 2022 | 145 | $2,688,908.19 |
| `1000020535` | `000053817101` | Jan 3, 2023 | 2022 | 157 | $398,644.97 |
| `1000020535` | `000061619701` | Jan 5, 2023 | 2022 | 15 | $689,038.61 |
| Total | | | | 367 | $4,325,439.73 |

All 367 lines have distinct voucher IDs. The separate commodity register also gives those order dates as original posting dates. Replacing the dates with that field leaves the discrepancy intact.

## What changes in the longest overlap?

The recorded terms for `1000020535` and `1000026717` overlap from December 1, 2022 through February 29, 2024. Five older-agreement purchase orders dated inside that window have $8,105,114.05 in payments across all fiscal years. The three January orders above account for **$3,776,591.77**, or 46.60% of the $8.11 million, in FY2022 alone. That fiscal year ended five months before the newer license started.

A separate check finds $5,971,328.32 on the older orders with voucher records already updated before December 1, 2022. These measures overlap and cannot be added. The city defines the update field as a source-system timestamp. It supplies neither the date a patron used a book nor the day the bank settled a payment. Even the remainder cannot be assigned to concurrent service without invoice details.

| Earlier → later contract | Shared term days | Base orders dated within shared term, old / new | Last old voucher update | First new voucher update |
| --- | ---: | ---: | --- | --- |
| `1000009712` → `1000020535` | 122 | 2 / 1 | Apr 8, 2021 | Apr 15, 2021 |
| `1000020535` → `1000026717` | 456 | 5 / 5 | May 29, 2023 | May 29, 2023 |
| `1000026717` → `1000036145` | 153 | 1 / 2 | Oct 19, 2025 | Oct 15, 2025 |
| `1000022178` → `1000035210` | 0 | 0 / 0 | Oct 19, 2025 | Sep 22, 2025 |

The first two transitions include an older order dated after the first new order. That rules out a strictly sequential ordering of the displayed dates. The fourth transition provides a counterexample in the other direction. The [Midwest Tape terms](https://westmarch.org/n/n_01m9k8dev36gc8gkxpdasq9enx) run back to back, yet the new voucher updates start 27 days before the last old update.

Across all six agreements, 1,402 lines totaling $20,033,115.75 carry a source update earlier than the listed order date. The stricter fiscal-year test highlights 8.89% of the $48,677,696.94 paid across the six agreements. All five affected orders were on the first two OverDrive contracts.

## Could the Library have needed a new license early?

The earlier OverDrive agreements eventually used 98.21%, 99.94% and 99.44% of their recorded awards. In the last full fiscal year before each replacement, the preceding agreement had $3.68 million, $4.35 million and $4.75 million in payments respectively. Those amounts exceed the replacement ceilings spread evenly over their recorded terms at $3.33 million, $3.33 million and $3.15 million per 365 days. For Midwest Tape the corresponding figures were $2.83 million and $3.30 million. The earlier subscription used 84.92% of its award.

This comparison is consistent with changing demand. It cannot reconstruct the balance on a signature date, the original ceilings, or what the Library expected to buy. Earlier order authorizations, accounting adjustments, transfers or closeouts could explain dates that appear out of sequence. Distinct rights could explain overlapping terms. No executed license or invoice was available in these tables.

## Is this confined to the Library?

No. For FY2019–26 we compared rows in the citywide order summary with order numbers beginning `000`, contract numbers beginning `1000` and a listed order date. Outside the Library, 31,434 of 272,070 positive rows have dates later than the close of the row’s fiscal year. They represent $18,150,077,656.25 of $51,910,048,639.45 on those positive rows. Including negative and zero rows gives $18,149,818,972.12 in the later-date category. Eleven outside rows lacked dates. The Library-wide positive count is 340 of 4,109. These are reporting rows, which can repeat orders. The amounts describe the scope of the timing issue and cannot be read as irregular payments.

## Reproduce and test further

Run `westmarch check work/01/n_01m9m3zjswhdkk97a6pdx3syns --summary`. The [source index](sources.tsv) gives the exact queries and SHA-256 digests. The [replay](run.py) reconciles all 3,132 voucher lines to the order summary by contract, 12-digit key and fiscal year across 60 combinations. It then maps 52 keys to 33 single-line commodity orders by contract and the first ten digits. The date must match in both files. The earlier work counted full keys, which explains the different order counts here. No legacy converted licenses enter this comparison.

`periods.csv` and `vouchers.csv` contain the dates and amounts. `comparison.csv` gives the city controls. `result.json` records every transition and `chart.svg` shows the six agreements. A decisive test would recover the original authorization, dated revisions, invoice service periods and closing adjustments for base order `0000538146`. Those records could distinguish a later administrative date from an order actually placed after the recorded expenses.
