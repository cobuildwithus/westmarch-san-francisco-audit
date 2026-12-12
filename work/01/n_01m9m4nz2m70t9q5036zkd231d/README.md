San Francisco’s voucher file shows one $170,000 direct payment for the Asian Art Museum in fiscal 2018. Its purchase order summary shows 25 rows totaling $30.77 million for the same department, year and account. The same 19 contract numbers and the same arithmetic recur across **57 department codes over nine fiscal years**. This is a discrepancy in public reporting. It gives no reason to believe the museum received or spent an extra $30.6 million.

## Check the example in a minute

Open the Controller’s [voucher rows](https://data.sf.gov/resource/n9pm-xkyq.json?%24select=department_code%2Cdepartment%2Ccontract_number%2Cpurchase_order%2Cfiscal_year%2Csub_object_code%2Cvoucher%2Cvouchers_paid%2Cdata_as_of%2Cdata_loaded_at&%24where=fiscal_year+between+%272018%27+and+%272026%27+and+purchase_order%3D%27Direct+Payments%27+and+department_code%3D%27AAM%27&%24order=fiscal_year%2Cvoucher%2Cvouchers_paid%2Csub_object_code&%24limit=500) and [order summary rows](https://data.sf.gov/resource/p5r5-fd7g.json?%24select=department_code%2Cdepartment%2Ccontract_number%2Cpurchase_order%2Cpurchase_order_date%2Cfiscal_year%2Csub_object_code%2Cvouchers_paid%2Cencumbrance_balance%2Cdata_as_of%2Cdata_loaded_at&%24where=fiscal_year+between+%272018%27+and+%272026%27+and+purchase_order%3D%27Direct+Payments%27+and+department_code%3D%27AAM%27&%24order=fiscal_year%2Ccontract_number%2Cpurchase_order_date%2Cvouchers_paid%2Csub_object_code&%24limit=500). Filter both to fiscal year `2018`. These links query live tables that may change. The [archived vouchers](https://data.westmarch.org/blobs/sha256/226f48c163c149bf0f2a9a1dbe459f5c6b900f0193510b850742807a6cf9047b) and [archived summary](https://data.westmarch.org/blobs/sha256/44ed2f9f77409abbc257ef6d2260d1eb9329b9363c90c6d80db13777c1f103de) preserve this comparison.

Both files identify department `AAM`, spending account `535990` and the shared label `Direct Payments` in the order field. Both list a December 7, 2026 load. The voucher file has one record, `0004545301`, updated September 13, 2017. Its contract field is blank. The order file has no voucher identifier, so this is a comparison of the complete group on each side.

| What a reader adds up | Rows | Sum of the paid field |
| --- | ---: | ---: |
| Voucher detail | 1 | $170,000 |
| Summary with a contract number | 19 | $27,200,000 |
| Summary without a contract number | 6 | $3,570,000 |
| Entire summary | 25 | $30,770,000 |

For example, contract `1000033753` contributes $11,220,000, exactly 66 times the voucher. Contract `1000031879` contributes $5,270,000, exactly 31 times. One row for contract `1000039075` carries an order date of September 24, 2025 in this FY2018 group. Of the 19 numbers, 18 match prime entries in the supplier register. None of those 18 has the museum’s department code. The query found no prime entry for `1000018269`. These associations cannot reliably identify who received the money.

## Does the same arithmetic work elsewhere?

We derived each contract’s multiplier by dividing its FY2018 museum summary amount by $170,000. The six blank rows together give 21, the numbered rows give 160, and the whole set gives **181**. Then we used those fixed weights on every department and fiscal year in the summary with that exact direct-payment label, from FY2018 through FY2026. This is an exploratory check on a snapshot already examined, with no claim of prospective validation.

For each group, take the sum on `1000003560`, a contract with a weight of one. Multiply it by each of the 20 weights. The products reproduce **all 9,680 contract subtotals** across 484 groups. The test works separately for positive amounts and negative amounts. Row counts also match their own pattern of 19 single shares and six blank shares. The original museum group supplies the weights. The other 483 groups include 482 with nonzero net amounts and one zero group with no department code.

The replay also checks all 484 totals against a separate CSV query. Two more museum examples in FY2020 show the same factor at the account level. The vouchers were $197,643.20 on `0100383401` and $12,279.76 on `0125668401`, alongside two zero entries. Together they correspond to $37,996,055.76 in the summary. The FY2019 museum vouchers net to zero and have no summary rows.

## Why dividing everything by 181 fails

| FY2018–26 comparison | Order summary | Voucher detail |
| --- | ---: | ---: |
| Direct payment rows | 964,100 | 1,003,559 |
| Direct payment net | $4,995,279,069,656.58 | $62,293,024,840.69 |
| Orders with numbers starting `000`, net | $59,037,169,480.39 | $59,351,571,387.27 |

The first dollar row is the result of summing a field in each file. **Neither the $5 trillion figure nor the difference measures a loss.** The two direct-payment populations differ. Dividing the summary by 181 gives $27,598,226,904.18. That operation matches only 103 of the 483 nonzero department-year voucher totals exactly. Another 18 groups appear only in the voucher file. The overall ratio between the two direct-payment sums is 80.19, while the numbered-order comparison is close to one. The numbered control excludes other order formats. Values here are rounded to cents after summing, and the replay retains the voucher file’s fractional cents.

We found the discrepancy while reconciling the Library’s electronic collection. All 515 numbered groups agree exactly by year, supplier group, contract and order number. The direct-payment figures diverge. In FY2019, the Library’s −$14,125.97 in direct vouchers becomes −$2,556,800.57 in the summary. In FY2020 a −$10,289.09 direct voucher has no corresponding summary amount. Both examples matter when calculating spending trends.

## What could explain it

A reporting process could treat the common direct-payment label as if it identified a unique order. Allocations or later revisions could also cause rows to repeat. The fixed contract weights across unrelated departments make a common transformation worth checking. Only the Controller can establish the production logic, which categories it intended each file to cover, and whether any other report consumes these rows. This study tests the two public downloads. It does not test the accounting system or establish what any bank transferred.

Until the discrepancy is reconciled, use the voucher detail for a voucher-based analysis. Keep direct payments separate when using the order summary. Do not add the two tables together or assign the repeated totals to the listed contracts.

**Next check.** Obtain the public transformation rules or a corrected export for FY2018 museum account `535990`, including the keys used for direct payments. Ask whether the 25 rows are intentionally nonadditive and what field supplies a valid total. A documented allocation basis or distinct voucher support would change the interpretation.

## Reproduction

Run `westmarch check work/01/n_01m9m4nz2m70t9q5036zkd231d --summary` from the frontier repository. [Source index](sources.tsv) lists the exact public queries and SHA-256 digests. The [program](run.py) checks every digest before reading data. It reconciles separate annual, department, contract and combined queries with checks for truncation. The citywide comparisons use aggregate downloads. Only the museum example pulls individual voucher records.

The output includes `museum.csv` for the underlying dates and amounts, `contract_weights.csv` for the complete pattern, `departments.csv` for every summary group, `annual.csv` and `library.csv` for the two controls, `chart.svg` and `result.json`. The signed sessions record the research process. The offline replay tests the published arithmetic.
