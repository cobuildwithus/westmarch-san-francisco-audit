In fiscal 2026, San Francisco’s Public Library paid OverDrive and Midwest Tape $7.77 million of the $11.60 million it recorded for its electronic collection. Their combined share rose from 45.94% in fiscal 2018 to 67.03% in fiscal 2026. They accounted for 98.88% of the dollar increase between those two years. Using three-year windows reduces that estimate to 85.16%.

## Where the growth went

The comparison covers all 5,113 published voucher lines for Library account `549720` in the nine fiscal years ending June 2018 through June 2026. It includes credits and payments without contract numbers. Net payments across all nine years total $92,649,815.94. The latest incomplete year is excluded.

| Net paid | FY2018 | FY2026 | Change |
| --- | ---: | ---: | ---: |
| Midwest Tape LLC | $1,041,041.09 | $4,160,694.96 | +$3,119,653.87 |
| OverDrive Inc | $2,163,850.05 | $3,612,486.32 | +$1,448,636.27 |
| Both suppliers | $3,204,891.14 | $7,773,181.28 | +$4,568,290.14 |
| All other payees combined | $3,770,995.99 | $3,822,758.85 | +$51,762.86 |
| Entire account | $6,975,887.13 | $11,595,940.13 | +$4,620,053.00 |

The combined share reached its highest level in FY2026 even though the two firms received **$284,910.47 less** than in FY2025. The rest of the account fell by $560,640.47. Midwest Tape overtook OverDrive in FY2026 for the first time in this period. The two suppliers’ share also declined in FY2023 and FY2024, so the increase was uneven.

## What depends on the dates?

The endpoint calculation divides the change in the two firms’ combined net payments by the change in the entire account. Fiscal 2018 was a low starting point. Starting in FY2019 instead gives 86.11% of growth. Ending in FY2025 instead gives 88.80%. Removing negative amounts from both endpoints gives 98.89%.

Pooling FY2018–20 and FY2024–26, the pair went from $12,519,671.75 of $23,507,107.90 to $22,974,383.33 of $35,783,768.77. Their share increased from 53.26% to 64.20%. Ending the second window one year earlier gives 62.77%. For a longer-term comparison, the pooled shares are less sensitive to the timing of a large order.

## Why use vouchers?

A check of the Controller’s order summary found exact agreement on all **515 numbered groups** by fiscal year, supplier group, contract and order number. Differences occur on the common `Direct Payments` label. For example, in FY2019 the voucher file shows −$14,125.97 for direct entries outside the pair. The order summary shows −$2,556,800.57. The [citywide investigation](https://westmarch.org/n/n_01m9m4nz2m70t9q5036zkd231d) examines why those rows need separate treatment.

The two tables agree to the cent for each of the three supplier groups in FY2023–26. In those four years the pair rose from 62.61% to 67.03%. The voucher analysis uses one source consistently throughout. It never adds the two files together. An independent annual aggregation without grouping vendors reproduced every net total and row count. A broader search for variants containing both parts of each corporate name returned the same totals. Unrelated trading names could still escape the search.

## What the result means

The [earlier comparison](https://westmarch.org/n/n_01m9k8dev36gc8gkxpdasq9enx) identified the two suppliers through multi-year licenses. This test measures their share of a specific account, including amounts outside the six licenses. Physical media, other departments and other spending accounts are outside the comparison. No procurement threshold was applied. These are nominal dollars, with no adjustment for inflation, use, collection size or changes in licensing.

A larger audience, more checkouts, different catalogs or a shift from ownership to term licenses could all increase these payments. The records cannot separate volume from price or establish that the Library paid too much. A useful next check would compare commitments, annual checkouts, unique titles and access terms on the same platforms. Count prepaid bundles in their service periods before comparing unit prices.

## Reproduce

Use the [query and SHA-256 index](sources.tsv) and run `westmarch check work/01/n_01m9m46kf96pcqj91xx7cd7m93 --summary`. The city queries aggregate by fiscal year, supplier group and payment route. `MT` is Midwest Tape, `OD` is OverDrive and `Other` combines the remaining payees. The separate identifier queries allow a check at the order level. No individual payee names are needed. The [program](run.py) validates the pinned files and reconciles exact cents before calculating percentages.

See `annual.csv` for all nine years, `reconciliation.csv` for the split by supplier and payment route, `chart.svg` for the shares and `result.json` for the sensitivity tests. The source lists fiscal years for these measures. Individual bank settlement dates are outside their scope.
