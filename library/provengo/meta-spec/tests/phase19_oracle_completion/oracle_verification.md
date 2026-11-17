# Phase 19 Section 6 -- Oracle Verification

## HISTORICAL_STATUS_ONLY

Untouched. `phase17_sensitivity/contract_aware_oracle.py` was read, not edited
(confirmed: `git status` shows it only as a pre-existing untracked file, unchanged by
this phase). This phase's new checks (`contract_checks_c1_c2.py`) live in a separate
module and are never imported by `contract_aware_oracle.py` or vice versa -- the
historical oracle's `ContractCheckResult.passed` for `HISTORICAL_STATUS_ONLY` still
depends only on `status_match`, exactly as before.

## New checks (additive, not part of Phase 17's `CONTRACT_AWARE` enum value --
a separate, composable module)

| Check | Applies to | Verified against |
|---|---|---|
| `check_combined_loan_filter_subset` | `GET /loans` with both `userId` & `bookId` | 11 synthetic tests (`test_contract_checks_c1_c2.py`) + live reference (0 violations, confirmed real) + live C1 mutant (2 violations on a real superset response, confirmed real) |
| `check_echo_consistency` | `POST /books`, `POST /users` 2xx | 10 synthetic tests + live reference (0 violations on a real padded-title create) + live C2 mutant (1 violation on a real stripped-title response) |

Both checks are deliberately narrow (return `[]` outside their own applicability
condition) so composing them with Phase 17's existing shape/type checks
(`combined_contract_violations` vs. `check_event_contract`) cannot introduce a new
false positive on any case the historical/Phase-17 checks already handle -- each new
check only ever ADDS violations it alone is responsible for.

## Legitimate differences normalized

Neither new check ever compares a dynamically-generated id for equality -- consistent
with Phase 17's own precedent (ids are independently random per
`generate_unique_id`). `check_combined_loan_filter_subset` compares `userId`/`bookId`
foreign-key INTEGERS against the query-string filter values (not record ids);
`check_echo_consistency` compares a STRING field the client itself supplied, which is
by definition stable across reference/mutant runs (it is not server-generated).

## Missing-body / malformed-JSON handling

Both checks return `[]` (not applicable) when `actual_body` isn't the expected shape
for their own narrow scope (e.g. a non-list body for the combined-filter check, a
non-dict body for echo-consistency) -- deferring that classification to Phase 17's
existing shape/type checks, which already flag it. No double-counting, no silent
pass-through: confirmed by `test_non_list_body_flagged_as_shape_violation` (this
module still flags a genuinely wrong body TYPE itself, since that's not ambiguous
with the OTHER module's job -- only an ambiguous/overlapping case is deferred).

## Unexpected HTTP status / network failure handling

Both checks require `200 <= actual_status < 300` before doing any body comparison --
inherited directly from the same convention Phase 17's `check_event_contract` uses, so
a non-2xx or `None` (infrastructure-failure) status short-circuits to `[]` identically
in both the old and new checks.

## No body-aware detection claimed without a demonstrated real catch

Confirmed per family, live, against real server responses (not just synthetic
fixtures or structural inference): C1's new check fires on a real OR-mutant response
and stays silent on the matching real reference response; C2's new check fires on a
real stripped-title mutant response and stays silent on the matching real reference
response. Both demonstrations are reproduced in
`test_phase19_oracle_completion.py`'s live smoke-test classes.
