# Plan (written 2026-12-12 before the detailed voucher/PO tests below were run)

## Question
Did San Francisco pay more than the recorded $9,900,000 award on two contracts, and do ordinary
explanations (credits, timing, other agreements, amendments) account for the excess?

- `1000022021` — Public Health (DPH), Cross Country Staffing Inc., "Certified Nursing Assist & PCA",
  term 2021-12-20 to 2024-06-30.
- `1000021398` — City Administrator (ADM), Enterprise Rent-A-Car Company of SF LLC,
  "TC68117 Citywide Vehicle Rentals", term 2021-05-01 to 2025-01-31.

## Prior observations (from parent n_01m9k8dev36gc8gkxpdasq9enx, not new tests)
- Register (cqi5-hm2d) agreed_amt $9.9M for both; net vouchers $10,449,108.20 and $10,224,765.01.
- Historical ethics filings cite Board files 200933 / 210830 for the staffing supplier without an ERP ID.

## New tests (population = every voucher line and every PO row carrying each contract number, all FYs, all paying departments)
1. Register check: does the city's own register (cqi5-hm2d) record negative remaining authority
   (agreed − paid − consumed < 0)? Same snapshot date for all files.
2. Credits: gross positive vouchers vs credits; does excess survive netting?
3. Ledger agreement: voucher sum (n9pm-xkyq) vs PO summary (p5r5-fd7g) vs register pmt_amt.
4. Timing: order POs by purchase_order_date; on which PO / date did cumulative PO payments pass $9.9M
   and $10M; how much was paid on POs dated after the term end; payments by fiscal year.
5. Other agreements: list all register contracts for the same supplier (exact prime_contractor) in the
   same department; is there a successor/overlapping contract with authority that could have carried the
   excess (i.e., excess is a coding choice, not new spending)?
6. Amendment/approval: is there a public, ID-linked record raising either ceiling (register fields, Board
   file tied to the contract ID)? If none is in the pinned public files, mark as unresolved, not as absent.

## Failure (withdraw) conditions, fixed in advance
- Net payments on the contract ≤ $9.9M once credits are included → ruled_out.
- Register remaining_amt ≥ 0 at snapshot → ruled_out (no recorded overrun).
- If the voucher, PO and register totals disagree such that the excess depends on one file only → unobservable.
- A public record tying a ceiling increase to the contract ID → overrun is authorized; report as ruled_out
  for "payments beyond recorded authority".
Otherwise: supported only for the narrow claim "payments recorded against the contract exceed the
recorded award in the City's own register"; no claim of loss or wrongdoing, since amendments may exist
outside the open-data register.
