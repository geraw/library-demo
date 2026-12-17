# Updated Experiment Protocol

Prioritized by what this pass's own findings make most urgent, cheapest first.

## 1. Repeated-run ranking comparison (do this before anything else)

**Why first**: `RANKING_STABILITY_RESULTS.md` showed every function selects a different ensemble
on every repeat despite an identical score. Any ranking-function comparison that used one run per
function (which is every comparison run in this research line so far, including this session's
own earlier audits) cannot separate formula quality from this now-confirmed selection noise.

**Design**: for each of the 8 functions (7 research + production), ≥3 repeats, same existing
pool, same size, same CLI args. Report detection rate as a range/distribution across repeats, not
a single number. No new pool, no new SUT infrastructure — purely re-running what already exists
more times. Estimated cost: ~2-3 min/run × 8 functions × 3 repeats × however many (pool, size)
cells are in scope — budget accordingly; this pass only covered 3 functions × 1 size × 1 pool as
a feasibility probe.

## 2. F2/F5 at ensemble scale, both tracks

**Why second**: this pass validated the F2/F5 adapter on individual hand-picked traces (1 positive
for F5, 1 for F2), not across a full ensemble or pool. Running `evaluate_candidate_body_faults`
across the 8 existing `ens_*_size{3,5}.json` files from the original sprint (reuse, don't
regenerate) would give a first real per-ranking-method F2/F5 detection comparison — cheap, since
the adapter and the pool both already exist.

**Caveat to carry forward**: report F2 and F5 results separately, with their measured
applicability rates (21% and 76% of traces respectively) stated alongside any detection count —
per the brief's own rule, a method is not "better" merely because its selected ensemble happened
to contain more F2/F5-applicable traces by chance; this is exactly the kind of denominator
mismatch the brief warns against hiding.

## 3. Resolve the F2 NOT_DETECTED open question

One F2-applicable trace gave NOT_DETECTED. Before trusting any F2 detection-rate number: either
(a) read `doctoral_sut_copies/library_sut_netbox_gitea.py`'s F2 fault-injection code directly to
understand its exact triggering window, or (b) collect several more F2-applicable traces (49
exist across the known corpus already, see `FAULT_PIPELINE_INTEGRATION.md`) and check whether
DETECTED ever occurs on a natural (non-hand-crafted) trace at all. If it never does, that is
itself a reportable finding — the fault may be *structurally* undetectable outside its own
minimal hand-scripted trigger, which would mean F2's "76 of 230 traces are structurally
applicable" number materially overstates its practical value for ranking comparison.

## 4. STATE-type adapters (F3, F4, B2, B4, B5, B6, C1) — next tier, not yet started

**Design sketch, not implemented**: extend the candidate-trace scan to also locate a *later*
read event (GET, with specific query/path parameters matching the fault's docstring — e.g. F4's
`GET /loans?userId=<u1>&bookId=<b>` after a return+reborrow) and capture *that* event's full
response body the same way F2/F5 capture a write's response body (no new capability needed from
`replay_driver.py` — its log already has every event's body, reads included). The precondition-
pair-finder pattern from `fault_pipeline_adapter.py` generalizes directly; the comparison target
changes from "the write's own response" to "a specified later read's response." Budget this as
its own pass per fault, not a single afternoon for all seven — F3/F4/B2/B4/B5 share a family
(single-later-read comparison) and could reasonably share one adapter design; B6/C1 look
structurally different (catalog/search-result content) and may need their own.

## 5. Independent validation tier

Everything in this research line to date — the 132-candidate/12-pool pilot, the sprint's 10-trace
pool, this pass's stability and F2/F5 probes — is development-tier (per the third audit's own
finding). No dataset has yet been held out purely for confirmation. Before any paper-ready claim
("ranking function X detects more faults than random"), generate one fresh pool that is used
*only* for final confirmation, never touched during formula/feature development, and never
re-used across repeated analysis passes the way `fresh_pool.json` has now been reused across
three separate forks this session.

## Explicitly not recommended next

Scaling to the full 15-fault campaign, or running the diagnostic fixed-sequence track at scale —
both premature while run-to-run ranking noise (item 1) is unresolved and while only 2 of 9
non-STATUS faults have any generic detector at all (item 4 not yet started).
