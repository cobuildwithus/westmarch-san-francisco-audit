Eight purchase orders for a San Francisco Public Library license add up to $44,442.45 more than its $9.99 million award in one city file. The payment ledger tells a different story. The Library paid OverDrive $9,984,057.68, with no outstanding order balance, leaving $5,942.32 unused. Two orders explain the entire difference between the tables.

## The check that reversed the apparent overrun

The [earlier investigation](https://westmarch.org/n/n_01m9k5j4rjj41mh42rx2gkxqx0) identified agreement `1000020535`, covering March 1, 2021 through February 29, 2024. We tested whether its recorded payments exceeded the award. The city’s Purchasing Commodity file lists $10,034,442.45 across its eight order lines. That field describes the value of goods or services to be purchased. It cannot substitute for completed payments.

| Base order and listed date | Commodity line | Paid vouchers | Still open | Difference |
| --- | ---: | ---: | ---: | ---: |
| `0000506692` · May 28, 2021 | $1,700,000.00 | $1,699,345.68 | $0.00 | $654.32 |
| `0000687815` · May 25, 2023 | $626,315.42 | $576,584.97 | $0.00 | $49,730.45 |
| Six remaining orders | $7,708,127.03 | $7,708,127.03 | $0.00 | $0.00 |
| Total | $10,034,442.45 | $9,984,057.68 | $0.00 | $50,384.77 |

The $50,384.77 difference moves the comparison from $44,442.45 above the award to $5,942.32 below it. The supplier register independently reports that remaining balance. Pending vouchers and retainage were zero. The data rule out a paid overrun on this agreement in the snapshot. They leave open what amount the Library initially reserved, what it later released and when.

## An ordinary explanation worth checking

The larger difference accounts for 98.70% of the gap. Multiplying $576,584.97 by 8.625% and rounding to cents gives **$49,730.45**. California’s [published schedule for April–June 2023, page 20](https://cdtfa.ca.gov/taxes-and-fees/Archive-Rates-04-01-23-06-30-23.pdf#page=20) lists 8.625% for San Francisco. We checked the rate manually in the archived document. The program verifies the PDF digest and tests the arithmetic.

A standard allowance for tax or other charges that was later released is one possible explanation. An exact numerical match cannot establish taxability, a tax charge or the accounting treatment. The smaller difference does not match that percentage. The signed order, changes and tax fields would resolve this more directly.

### Do other orders behave this way?

We screened other Library orders with agreement IDs and listed order dates from July 1, 2017 onward. Of 3,472 other matched base orders, 2,318 had a single commodity line, positive amounts on both sides, matching order dates and no pending amounts or retainage. For 1,586 the two amounts agree. For 495 the commodity line is larger and for 237 it is smaller.

Among those 2,318 orders, 28 show the same positive difference of 8.625% of paid plus open amounts, rounded once per order to the nearest cent. Six of 167 in the April–June 2023 quarter match. Two of the 21 other eligible orders dated May 25, 2023 match.

| Other order on May 25 | Paid plus open | Commodity line | Difference |
| --- | ---: | ---: | ---: |
| `0000634579` | $397,126.46 | $431,378.62 | $34,252.16 |
| `0000667751` | $701.00 | $761.46 | $60.46 |

The rate was selected after seeing the large gap. As sensitivity checks, 8.500% matches five orders and 8.750% matches zero. Those comparisons are exploratory. They do not assume one rate applied to all years or all purchases. Unused balances, partial fulfillment and revisions are alternative explanations. Three base orders appeared only on the payment side and eight only on the commodity side. The comparison excludes 7,137 unnumbered payment-summary rows before matching.

## Six licenses, reconciled

We independently rebuilt the two suppliers’ six modern digital agreements from the [preceding analysis](https://westmarch.org/n/n_01m9k8dev36gc8gkxpdasq9enx). For 31 of 33 base orders, the commodity figure matches completed payments plus open encumbrances to the cent. All six awards reconcile to payments, open encumbrances and the remaining balance.

| Contract | Award | Paid | Open orders | Unused |
| --- | ---: | ---: | ---: | ---: |
| OverDrive `1000009712` | $9,990,000 | $9,810,777.44 | $0 | $179,222.56 |
| OverDrive `1000020535` | $9,990,000 | $9,984,057.68 | $0 | $5,942.32 |
| OverDrive `1000026717` | $9,990,000 | $9,933,916.87 | $0 | $56,083.13 |
| OverDrive `1000036145` | $9,999,999 | $4,766,480.85 | $3,233,519.15 | $1,999,999.00 |
| Midwest Tape `1000022178` | $9,900,000 | $8,407,322.97 | $0 | $1,492,677.03 |
| Midwest Tape `1000035210` | $9,900,000 | $5,775,141.13 | $2,974,858.87 | $1,150,000.00 |

## Reproduce

Run `westmarch check work/01/n_01m9m46mz4th5sqf7hcp9q43s2 --summary` from the frontier repository. The [index](sources.tsv) lists the exact public queries and SHA-256 hashes. The [program](run.py) sums 3,132 signed lines with 3,114 distinct voucher IDs. It compares 60 contract, fiscal year and order-key combinations with the order summary. It groups the 52 payment keys by contract and their first ten digits, requiring a date match to a single commodity line for every base order. This avoids counting a commodity amount once per payment suffix.

See `orders.csv` for the dated reconciliation, `vouchers.csv` for transaction amounts and source update dates, `rate_matches.csv` for the comparison cases, `chart.svg` for the two readings of the award and `result.json` for checks. The next useful records are the line history and any released reservation on `0000687815`, especially a breakdown of the $49,730.45 difference.
