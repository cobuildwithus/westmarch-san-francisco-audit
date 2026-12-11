San Francisco’s Municipal Transportation Agency (MTA) recorded **$12,300,066.70** in credit-card processing fees paid to CityBase Inc. over three fiscal years. Every fee record says “Direct Payments” where a purchase order number would normally appear, and each leaves the contract number blank. Five other MTA vouchers name a Treasurer payment-gateway contract with CityBase. The open question is whether that agreement or a separate banking arrangement authorized the fees and how residents can verify the rates.

## What was found?

The voucher file codes the fees as operating expenses under `Other Current Expenses` → `Credit Card Processing Fees`. Each row has a distinct public voucher ID. The 167 positive records span 80 source-system update dates. A public voucher ID identifies an accounting record and may represent one line of a larger settlement.

| Fiscal year (July 1–June 30) | Distinct card-fee voucher IDs | Positive paid amount | Zero paid amount | Total paid |
|---|---:|---:|---:|---:|
| FY2024 | 56 | 54 | 2 | $3,790,202.16 |
| FY2025 | 60 | 59 | 1 | $4,083,346.50 |
| FY2026 | 74 | 54 | 20 | $4,426,518.04 |
| **Total** | **190** | **167** | **23** | **$12,300,066.70** |

All 190 records have zero pending payments and zero pending retainage. None has a negative paid amount. The Sustainable Streets fund accounts for $11,853,089.70 and the Transit fund for $446,977.00.

The complete MTA extract for this vendor has 197 voucher IDs and $12,496,851.17 paid. The seven records outside the headline consist of two “Bank Service Fee” vouchers ($144,584.47 and $0.00) and five professional-services vouchers ($52,200.00). Including the bank fee raises the direct-payment total to $12,444,651.17. Dropping the zero-dollar records leaves each dollar total unchanged.

## What might it suggest?

A resident can trace the five professional-services vouchers to a named agreement. For the much larger card-fee stream, the published records end at the payee and accounting code. The Controller describes direct vouchers as a route for limited, one-time expenses. For purchases covered by Chapter 21, step 2 of the Office of Contract Administration’s purchasing guide directs departments using an existing contract to issue a PO or follow the contract’s special instructions. The question is which instructions governed these recurring settlements. Voucher values alone cannot establish a bid-threshold breach. [Controller’s voucher dataset description](https://data.sf.gov/api/views/n9pm-xkyq) · [City purchasing guide, step 2](https://www.sf.gov/step-by-step--purchasing-decision-tree)

## What could innocently explain it?

**The Treasurer already had two agreements.** Searching all departments for “CITYBASE” in both the prime and project-team supplier fields finds two contracts, both with the Treasurer-Tax Collector and both in force throughout these fiscal years. The contract spelling is `CityBase, Inc.`. Contract `1000009944` covers an online payment gateway from April 17, 2018 through April 16, 2028. Its purchasing authority is recorded as a bid term contract. Contract `1000013663` covers Clover devices from March 22, 2019 through March 22, 2028. The register cites Chapter 21.30 for that agreement. MTA’s five numbered-PO vouchers all link to the gateway agreement. The device agreement has no linked voucher in this extract. The contract register supplies summary records, without executed fee schedules, special billing instructions or amendment exhibits. [Controller’s contract dataset description](https://data.sf.gov/api/views/cqi5-hm2d)

**Merchant settlements could explain both the amounts and the number of records.** The Treasurer lists CityBase’s Online Transaction Center among the banking services available to city departments. A settlement could combine card-network, bank and processor fees or allocate charges across terminals and funds. For example, vouchers `0394516901` ($145,132.17) and `0394516902` ($172,649.12) share a June 29, 2026 source update. Their IDs and amounts do not identify separate bank transfers, facilities or contracts. The ledger classifies the charges as card-processing fees paid to a corporate vendor and has no grant, utility or intergovernmental expense code on these rows. It does not itemize downstream recipients or how much CityBase retained. [Treasurer’s banking services for departments](https://sftreasurer.org/banking-investments/banking-services-city-departments)

## How can a resident reproduce it?

The two official queries were pinned on December 11, 2026. The limits exceed the returned row counts. The links may show later revisions. The archived bytes can be checked against the SHA-256 digests in `inputs.lock`.

- **Voucher extract (197 rows).** SHA-256 `df4a0f253c7cdfe617d9837dedd9699406177841fdafbf3a55039abad1c7a9e5`. [Exact Socrata query](https://data.sf.gov/resource/n9pm-xkyq.json?%24select=fiscal_year%2Cdepartment_code%2Cdepartment%2Cvendor%2Cvoucher%2Cpurchase_order%2Ccontract_number%2Ccharacter%2Cobject%2Csub_object%2Cprogram%2Cfund%2Cvouchers_paid%2Cvouchers_pending%2Cvouchers_pending_retainage%2Cdata_as_of&%24where=department_code%3D%27MTA%27+AND+fiscal_year+IN+%28%272024%27%2C%272025%27%2C%272026%27%29+AND+vendor%3D%27CityBase+Inc.%27&%24order=fiscal_year%2Cvoucher%2Cpurchase_order%2Cfund%2Csub_object%2Cvouchers_paid&%24limit=10000) · [Archived JSON](https://data.westmarch.org/blobs/sha256/df4a0f253c7cdfe617d9837dedd9699406177841fdafbf3a55039abad1c7a9e5)
- **Supplier contract extract (2 rows).** SHA-256 `0f0784da46bcecc4dadbe100ab52a961fc30110459dfcb97cadb105faaa9ef81`. [Exact Socrata query](https://data.sf.gov/resource/cqi5-hm2d.json?%24select=contract_no%2Ccontract_title%2Cprime_contractor%2Cproject_team_supplier%2Cproject_team_constituent%2Cdepartment_code%2Cdepartment%2Cterm_start_date%2Cterm_end_date%2Ccontract_type%2Cpurchasing_authority&%24where=upper%28prime_contractor%29+LIKE+%27%25CITYBASE%25%27+OR+upper%28project_team_supplier%29+LIKE+%27%25CITYBASE%25%27&%24order=contract_no%2Cproject_team_constituent%2Cproject_team_supplier&%24limit=1000) · [Archived JSON](https://data.westmarch.org/blobs/sha256/0f0784da46bcecc4dadbe100ab52a961fc30110459dfcb97cadb105faaa9ef81)

1. Select FY2024–FY2026, department code `MTA` and vendor `CityBase Inc.` across all accounts. Keep the rows with object `Other Current Expenses` and sub-object `Credit Card Processing Fees`, then examine the PO and contract fields. Selecting the expense code first makes it possible to detect any numbered PO.
2. Sum `vouchers_paid` as decimal dollars by fiscal year. Count distinct full voucher strings, preserving leading zeros, and tally positive, zero and negative amounts separately. Leave pending balances out of paid dollars.
3. In the supplier register, match the letters “CITYBASE” without case sensitivity in either supplier field. Compare the term dates and join the contract numbers to all 197 voucher records. The full matched tables and exact calculations are in the replayed `result.json`.

Run from the frontier repository root.

```sh
WESTMARCH_SANDBOX_IMAGE=westmarch-science:ci westmarch check work/01/n_01m9k122fa34mp7jxvz25tdg0z --summary
```

### Voucher register

The date is the local calendar date from `data_as_of`, which the Controller defines as the last source-system update. Payment, service and invoice dates are unavailable in this extract. The fiscal year comes directly from the record, even when the update falls after June 30. For the 190 card-fee records below, the PO field reads `Direct Payments` and the contract number is absent.

<details>
<summary>FY2024 card-fee vouchers</summary>

| Source update | Voucher ID | Fund | Paid |
|---|---|---|---:|
| 2023-07-18 | `0260672501` | Sustainable Streets | $84,888.06 |
| 2023-07-18 | `0260672502` | Sustainable Streets | $75,568.87 |
| 2023-07-18 | `0260672503` | Sustainable Streets | $119,448.63 |
| 2023-08-01 | `0262374207` | Sustainable Streets | $14,214.33 |
| 2023-08-24 | `0265590801` | Sustainable Streets | $83,919.89 |
| 2023-08-24 | `0265590802` | Sustainable Streets | $78,524.56 |
| 2023-08-24 | `0265590803` | Sustainable Streets | $118,377.44 |
| 2023-09-01 | `0265733508` | Sustainable Streets | $14,433.41 |
| 2023-09-26 | `0268793101` | Sustainable Streets | $79,938.09 |
| 2023-09-26 | `0268793102` | Sustainable Streets | $79,960.56 |
| 2023-09-26 | `0268793103` | Sustainable Streets | $121,266.74 |
| 2023-09-27 | `0269473801` | Sustainable Streets | $0.00 |
| 2023-09-27 | `0269473802` | Sustainable Streets | $0.00 |
| 2023-09-29 | `0269689808` | Sustainable Streets | $19,030.62 |
| 2023-10-17 | `0271753501` | Sustainable Streets | $78,076.07 |
| 2023-10-17 | `0271753502` | Sustainable Streets | $75,612.18 |
| 2023-10-17 | `0271753503` | Sustainable Streets | $120,111.56 |
| 2023-11-06 | `0273459608` | Sustainable Streets | $14,677.24 |
| 2023-11-17 | `0275190701` | Sustainable Streets | $78,579.82 |
| 2023-11-17 | `0275190702` | Sustainable Streets | $78,325.50 |
| 2023-11-17 | `0275190703` | Sustainable Streets | $124,255.66 |
| 2023-11-28 | `0276194007` | Sustainable Streets | $14,259.84 |
| 2023-12-19 | `0278651101` | Sustainable Streets | $69,568.04 |
| 2023-12-19 | `0278651102` | Sustainable Streets | $75,269.86 |
| 2023-12-19 | `0278651103` | Sustainable Streets | $118,008.00 |
| 2024-01-04 | `0279941308` | Sustainable Streets | $11,382.73 |
| 2024-01-31 | `0282880401` | Sustainable Streets | $68,891.49 |
| 2024-01-31 | `0282880402` | Sustainable Streets | $89,423.14 |
| 2024-01-31 | `0282880403` | Sustainable Streets | $130,595.78 |
| 2024-02-05 | `0283546007` | Sustainable Streets | $11,238.48 |
| 2024-02-15 | `0284840301` | Transit | $22,955.57 |
| 2024-02-27 | `0287155201` | Sustainable Streets | $56,824.03 |
| 2024-02-27 | `0287155202` | Sustainable Streets | $91,923.47 |
| 2024-02-27 | `0287155203` | Sustainable Streets | $130,273.48 |
| 2024-03-07 | `0287155401` | Transit | $23,973.06 |
| 2024-03-11 | `0288425008` | Sustainable Streets | $14,476.37 |
| 2024-03-21 | `0290482101` | Transit | $24,080.22 |
| 2024-03-25 | `0290478401` | Sustainable Streets | $54,644.55 |
| 2024-03-25 | `0290478402` | Sustainable Streets | $97,125.41 |
| 2024-03-25 | `0290478403` | Sustainable Streets | $135,472.21 |
| 2024-04-08 | `0291932407` | Sustainable Streets | $11,516.73 |
| 2024-04-12 | `0293211501` | Transit | $31,265.43 |
| 2024-04-18 | `0293191001` | Sustainable Streets | $52,382.32 |
| 2024-04-18 | `0293191002` | Sustainable Streets | $116,104.00 |
| 2024-04-18 | `0293191003` | Sustainable Streets | $150,366.30 |
| 2024-05-16 | `0295691107` | Sustainable Streets | $13,102.62 |
| 2024-06-07 | `0299962118` | Sustainable Streets | $14,217.66 |
| 2024-06-20 | `0301315601` | Transit | $40,452.57 |
| 2024-06-20 | `0301430101` | Sustainable Streets | $41,929.11 |
| 2024-06-20 | `0301430102` | Sustainable Streets | $116,744.34 |
| 2024-06-20 | `0301430103` | Sustainable Streets | $149,629.04 |
| 2024-06-24 | `0300021901` | Transit | $33,810.03 |
| 2024-06-24 | `0300042101` | Sustainable Streets | $43,528.48 |
| 2024-06-24 | `0300042102` | Sustainable Streets | $120,616.45 |
| 2024-06-24 | `0300042103` | Sustainable Streets | $138,607.82 |
| 2024-07-22 | `0304771208` | Sustainable Streets | $16,334.30 |

</details>

<details>
<summary>FY2025 card-fee vouchers</summary>

| Source update | Voucher ID | Fund | Paid |
|---|---|---|---:|
| 2024-07-29 | `0305962101` | Transit | $42,512.28 |
| 2024-07-29 | `0305965501` | Sustainable Streets | $35,266.99 |
| 2024-07-29 | `0305965502` | Sustainable Streets | $116,757.62 |
| 2024-07-29 | `0305965503` | Sustainable Streets | $149,805.11 |
| 2024-07-31 | `0306866308` | Sustainable Streets | $15,193.35 |
| 2024-08-22 | `0309690601` | Transit | $51,285.25 |
| 2024-08-23 | `0306794301` | Sustainable Streets | $31,357.63 |
| 2024-08-23 | `0306794302` | Sustainable Streets | $119,316.92 |
| 2024-08-23 | `0306794303` | Sustainable Streets | $134,721.32 |
| 2024-09-03 | `0310999108` | Sustainable Streets | $16,433.83 |
| 2024-09-16 | `0310866401` | Transit | $54,613.65 |
| 2024-09-16 | `0312353801` | Sustainable Streets | $24,302.96 |
| 2024-09-16 | `0312353802` | Sustainable Streets | $131,990.38 |
| 2024-09-16 | `0312353803` | Sustainable Streets | $147,566.87 |
| 2024-10-08 | `0314939208` | Sustainable Streets | $17,146.26 |
| 2024-10-22 | `0315869701` | Transit | $45,769.89 |
| 2024-10-25 | `0315859901` | Sustainable Streets | $19,017.31 |
| 2024-10-25 | `0315859902` | Sustainable Streets | $128,402.18 |
| 2024-10-25 | `0315859903` | Sustainable Streets | $144,797.26 |
| 2024-10-29 | `0316309009` | Sustainable Streets | $13,154.43 |
| 2024-11-19 | `0316305601` | Transit | $44,273.99 |
| 2024-11-25 | `0320235601` | Sustainable Streets | $16,538.22 |
| 2024-11-25 | `0320235602` | Sustainable Streets | $133,599.00 |
| 2024-11-25 | `0320235603` | Sustainable Streets | $147,507.99 |
| 2024-12-03 | `0321706711` | Sustainable Streets | $15,603.50 |
| 2025-01-16 | `0326381401` | Transit | $31,985.06 |
| 2025-01-16 | `0326381701` | Sustainable Streets | $14,112.20 |
| 2025-01-16 | `0326381702` | Sustainable Streets | $132,108.48 |
| 2025-01-17 | `0326884101` | Sustainable Streets | $35,765.04 |
| 2025-01-17 | `0326884301` | Sustainable Streets | $12,986.89 |
| 2025-01-17 | `0326884302` | Sustainable Streets | $131,509.54 |
| 2025-01-17 | `0326884303` | Sustainable Streets | $139,647.28 |
| 2025-01-21 | `0327052510` | Sustainable Streets | $11,369.67 |
| 2025-01-30 | `0327903010` | Sustainable Streets | $11,844.45 |
| 2025-02-18 | `0330426601` | Sustainable Streets | $33,497.04 |
| 2025-02-18 | `0330763201` | Sustainable Streets | $11,051.03 |
| 2025-02-18 | `0330763202` | Sustainable Streets | $134,995.65 |
| 2025-02-18 | `0330763203` | Sustainable Streets | $143,048.69 |
| 2025-03-14 | `0334041509` | Sustainable Streets | $14,765.91 |
| 2025-03-18 | `0334045101` | Sustainable Streets | $4,090.00 |
| 2025-03-18 | `0334045102` | Sustainable Streets | $135,850.61 |
| 2025-03-18 | `0334045103` | Sustainable Streets | $140,611.43 |
| 2025-03-19 | `0334038301` | Sustainable Streets | $28,604.25 |
| 2025-04-04 | `0336817810` | Sustainable Streets | $12,862.75 |
| 2025-04-17 | `0338375201` | Sustainable Streets | $75.70 |
| 2025-04-17 | `0338375202` | Sustainable Streets | $160,356.82 |
| 2025-04-17 | `0338375203` | Sustainable Streets | $158,485.20 |
| 2025-04-17 | `0338376501` | Sustainable Streets | $38,260.60 |
| 2025-05-05 | `0338514610` | Sustainable Streets | $13,748.37 |
| 2025-05-05 | `0340851602` | Sustainable Streets | $0.00 |
| 2025-05-22 | `0342308501` | Sustainable Streets | $7.98 |
| 2025-05-22 | `0342308502` | Sustainable Streets | $153,685.26 |
| 2025-05-22 | `0342308503` | Sustainable Streets | $147,039.12 |
| 2025-05-22 | `0342316401` | Sustainable Streets | $43,921.40 |
| 2025-05-30 | `0343701310` | Sustainable Streets | $15,089.72 |
| 2025-06-24 | `0347137401` | Sustainable Streets | $48,999.92 |
| 2025-06-24 | `0347351001` | Sustainable Streets | $1.59 |
| 2025-06-24 | `0347351002` | Sustainable Streets | $153,587.08 |
| 2025-06-24 | `0347351003` | Sustainable Streets | $158,627.02 |
| 2025-06-24 | `0347673509` | Sustainable Streets | $13,820.56 |

</details>

<details>
<summary>FY2026 card-fee vouchers</summary>

| Source update | Voucher ID | Fund | Paid |
|---|---|---|---:|
| 2025-07-16 | `0350140201` | Sustainable Streets | $51,036.75 |
| 2025-07-21 | `0350153401` | Sustainable Streets | $0.25 |
| 2025-07-21 | `0350153402` | Sustainable Streets | $144,856.64 |
| 2025-07-21 | `0350153403` | Sustainable Streets | $155,896.59 |
| 2025-07-21 | `0350429609` | Sustainable Streets | $18,720.74 |
| 2025-08-15 | `0353860901` | Sustainable Streets | $145,611.23 |
| 2025-08-15 | `0353860902` | Sustainable Streets | $150,562.39 |
| 2025-09-02 | `0353853801` | Sustainable Streets | $61,490.60 |
| 2025-09-08 | `0355218910` | Sustainable Streets | $16,076.04 |
| 2025-09-19 | `0358213001` | Sustainable Streets | $66,768.67 |
| 2025-09-19 | `0358232801` | Sustainable Streets | $159,757.19 |
| 2025-09-19 | `0358232802` | Sustainable Streets | $163,906.99 |
| 2025-09-23 | `0358584409` | Sustainable Streets | $18,056.50 |
| 2025-10-15 | `0360953401` | Sustainable Streets | $52,935.21 |
| 2025-10-15 | `0360954901` | Sustainable Streets | $151,840.51 |
| 2025-10-15 | `0360954902` | Sustainable Streets | $151,532.64 |
| 2025-10-29 | `0362833808` | Sustainable Streets | $19,537.47 |
| 2025-11-13 | `0365089101` | Sustainable Streets | $50,343.12 |
| 2025-11-13 | `0365092301` | Sustainable Streets | $153,866.90 |
| 2025-11-13 | `0365092302` | Sustainable Streets | $155,226.24 |
| 2025-12-02 | `0367227809` | Sustainable Streets | $16,608.65 |
| 2025-12-24 | `0369890601` | Sustainable Streets | $39,959.10 |
| 2026-01-02 | `0369756807` | Sustainable Streets | $12,344.75 |
| 2026-01-02 | `0370934601` | Sustainable Streets | $1,075.31 |
| 2026-01-02 | `0370934602` | Sustainable Streets | $151,623.98 |
| 2026-01-02 | `0370934603` | Sustainable Streets | $145,501.34 |
| 2026-01-29 | `0374290501` | Sustainable Streets | $39,200.58 |
| 2026-01-29 | `0374294801` | Sustainable Streets | $1,296.68 |
| 2026-01-29 | `0374294802` | Sustainable Streets | $151,365.60 |
| 2026-01-29 | `0374294803` | Sustainable Streets | $146,647.28 |
| 2026-01-30 | `0374674409` | Sustainable Streets | $12,171.78 |
| 2026-02-25 | `0377348701` | Sustainable Streets | $33,225.43 |
| 2026-02-25 | `0377356501` | Sustainable Streets | $1,533.77 |
| 2026-02-25 | `0377356502` | Sustainable Streets | $154,931.17 |
| 2026-02-25 | `0377356503` | Sustainable Streets | $150,873.99 |
| 2026-03-09 | `0379322108` | Sustainable Streets | $15,623.54 |
| 2026-03-25 | `0381160001` | Sustainable Streets | $1,523.58 |
| 2026-03-25 | `0381160002` | Sustainable Streets | $145,517.36 |
| 2026-03-25 | `0381160003` | Sustainable Streets | $140,858.54 |
| 2026-04-09 | `0381159901` | Sustainable Streets | $33,407.12 |
| 2026-04-30 | `0386262901` | Sustainable Streets | $42,116.11 |
| 2026-04-30 | `0386263501` | Sustainable Streets | $4,351.75 |
| 2026-04-30 | `0386263502` | Sustainable Streets | $164,778.14 |
| 2026-04-30 | `0386263503` | Sustainable Streets | $150,051.96 |
| 2026-05-01 | `0386463613` | Sustainable Streets | $17,154.47 |
| 2026-05-01 | `0386480707` | Sustainable Streets | $16,116.80 |
| 2026-05-29 | `0390625701` | Sustainable Streets | $42,579.50 |
| 2026-06-05 | `0391531401` | Sustainable Streets | $151,732.56 |
| 2026-06-05 | `0391531402` | Sustainable Streets | $156,357.08 |
| 2026-06-12 | `0391926205` | Sustainable Streets | $16,331.29 |
| 2026-06-16 | `0393793301` | Sustainable Streets | $0.00 |
| 2026-06-16 | `0393793302` | Sustainable Streets | $0.00 |
| 2026-06-16 | `0393801501` | Sustainable Streets | $0.00 |
| 2026-06-16 | `0393801502` | Sustainable Streets | $0.00 |
| 2026-06-16 | `0393802501` | Sustainable Streets | $0.00 |
| 2026-06-16 | `0393802502` | Sustainable Streets | $0.00 |
| 2026-06-16 | `0393803601` | Sustainable Streets | $0.00 |
| 2026-06-16 | `0393803602` | Sustainable Streets | $0.00 |
| 2026-06-16 | `0393809501` | Sustainable Streets | $0.00 |
| 2026-06-16 | `0393809502` | Sustainable Streets | $0.00 |
| 2026-06-17 | `0393813501` | Sustainable Streets | $0.00 |
| 2026-06-17 | `0393813502` | Sustainable Streets | $0.00 |
| 2026-06-17 | `0393814801` | Sustainable Streets | $0.00 |
| 2026-06-17 | `0393814802` | Sustainable Streets | $0.00 |
| 2026-06-17 | `0393818701` | Sustainable Streets | $0.00 |
| 2026-06-17 | `0393818702` | Sustainable Streets | $0.00 |
| 2026-06-17 | `0393819801` | Sustainable Streets | $0.00 |
| 2026-06-17 | `0393819802` | Sustainable Streets | $0.00 |
| 2026-06-17 | `0393823901` | Sustainable Streets | $0.00 |
| 2026-06-17 | `0393823902` | Sustainable Streets | $0.00 |
| 2026-06-29 | `0394506501` | Sustainable Streets | $46,238.45 |
| 2026-06-29 | `0394516901` | Sustainable Streets | $145,132.17 |
| 2026-06-29 | `0394516902` | Sustainable Streets | $172,649.12 |
| 2026-06-29 | `0394963107` | Sustainable Streets | $17,616.42 |

</details>

The other seven records reconcile the vendor total and supply the comparison POs.

| Fiscal year | Source update | Voucher ID | Expense | PO field | Contract number | Paid |
|---|---|---|---|---|---|---:|
| FY2024 | 2023-11-09 | `0272378201` | Other Professional Services | `000075499401` | 1000009944 | $10,125.00 |
| FY2024 | 2024-03-05 | `0286802701` | Other Professional Services | `000078879901` | 1000009944 | $18,450.00 |
| FY2024 | 2024-03-12 | `0288755201` | Other Professional Services | `000062695003` | 1000009944 | $2,925.00 |
| FY2024 | 2024-05-14 | `0293576701` | Other Professional Services | `000078879901` | 1000009944 | $18,450.00 |
| FY2025 | 2024-10-11 | `0313939501` | Other Professional Services | `000084439601` | 1000009944 | $2,250.00 |
| FY2025 | 2025-01-16 | `0326381703` | Bank Service Fee | `Direct Payments` | Blank | $144,584.47 |
| FY2025 | 2025-05-05 | `0340851601` | Bank Service Fee | `Direct Payments` | Blank | $0.00 |

## Handoff for Wave 2

After the coordinator publishes node `n_01m9k122fa34mp7jxvz25tdg0z`, pin its voucher table into the next entry.

```sh
westmarch fetch r2 3b3ebc10b527a7fed528f713cce9d218f2f1deac22717ad55f6d165f38845786 --source-node n_01m9k122fa34mp7jxvz25tdg0z --entry <wave-2-entry>
```

1. Request the gateway agreement `1000009944`, the Clover agreement `1000013663`, effective amendments and rate exhibits from the Treasurer. Ask MTA or the Controller for the FY2024–FY2026 authority for processing merchant fees by direct voucher. Identify the applicable section, dates, covered payment channels and any Board approval file.
2. Start with the two June 29, 2026 records `0394516901` and `0394516902`. Obtain a redacted merchant statement and ledger-to-settlement crosswalk. Match settlement period, gross card volume, transaction count, rate, fixed charges and fund. Establish whether they are lines of one settlement, then repeat on a Transit-fund voucher and one earlier fiscal year.
3. Trace PO `000078879901` and vouchers `0286802701` and `0293576701` to their invoices. Distinguish gateway service charges from pass-through fees, and reconcile the independent FY2025 bank-fee voucher `0326381703` before adding it to any processor-fee comparison. Publish aggregate amounts and public voucher or PO IDs only.
