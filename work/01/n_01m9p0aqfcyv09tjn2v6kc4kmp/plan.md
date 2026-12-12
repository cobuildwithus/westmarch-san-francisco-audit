# Plan (written 2026-12-12 before the comparisons below were computed)

## Prior observation (already seen before this plan)

In the live Supplier Contracts register (DataSF `cqi5-hm2d`), grouping
Prime Contractor rows by contract, 1,009 of 33,249 contract groups show
`pmt_amt` (payments from the City to the prime) above `agreed_amt` (the award
portion allocated to the prime). Read naively, that looks like 1,009
contracts paid above their ceiling.

## Ordinary explanation under test (H1: subcontractor shares)

The register defines `agreed_amt` as "the portion of the contract award
allocated to the project team member", while the prime's `pmt_amt` is "the sum
of payments from the City to the prime contractor". A prime passes money
through to subcontractors and joint-venture partners, whose shares are listed
on separate rows. So the right ceiling to compare City payments with is the
whole award: the sum of `agreed_amt` over every project-team row of the contract.

* Population: every contract number in `cqi5-hm2d` (snapshot as loaded) whose
  Prime Contractor rows have summed `pmt_amt` > summed `agreed_amt` + $1.
* Unchanged earlier method: prime payments vs prime allocation.
* New comparison: prime payments vs whole-award total (all constituent rows).
* Measure: share of flagged contracts, and of flagged excess dollars
  (prime payments − prime allocation), that disappear under the new comparison.

## Second check (H2: register vs. payment ledger)

For contracts that still exceed the whole award, compare the register's
prime payments with the sum of `vouchers_paid` in the Controller's voucher
ledger (`n9pm-xkyq`) for the same contract number. Excess corroborated by both
sources remains unresolved (possible unrecorded amendment or real overrun);
excess not corroborated by vouchers is treated as a register artifact.

## Pre-registered decision rule

* `ruled_out` (for the citywide "paid above ceiling" reading) if H1 explains
  at least 90% of the flagged excess dollars.
* `supported` otherwise.
* Either way, publish the residual contracts and their voucher corroboration
  as a handoff; a residual alone cannot establish a loss, because approved
  amendments are not in these datasets.

## Exclusions and denominators

Report contracts with negative or zero whole-award totals separately (data
quality, not overpayment). Report counts of rows, contracts, and constituent
types. Name only corporate prime contractors; any name not clearly a company
is withheld.
