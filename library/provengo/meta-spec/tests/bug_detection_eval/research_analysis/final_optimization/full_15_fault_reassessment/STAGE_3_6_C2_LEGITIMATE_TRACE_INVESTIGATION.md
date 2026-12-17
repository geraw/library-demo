# Stage 3.6: C2 Legitimate-Trace Investigation

## Conclusion: re-examined with fresh eyes per the user's directive, but no legitimate
## model-driven trace path exists for C2 without modifying the protected Provengo model --
## which the user has explicitly and separately forbidden ("under any circumstances"). The
## Stage 3.5 exclusion stands. No model file was touched.

## Why C2 is different from B3

B3's apparent unreachability (Stage 3.5) turned out to be an incomplete proof, not a true
limitation -- the model's own action vocabulary (loan, hold, delete_loan, delete_hold, in any
multi-user order) was always sufficient; Stage 3.5 simply hadn't found the right choreography of
*existing* actions yet. This investigation re-found a second, independent path using nothing but
standard actions (see `STAGE_3_6_B3_LEGITIMATE_TRACE_INVESTIGATION.md`).

C2 is not in that category. Its precondition is "two active holds exist simultaneously for the
identical `(userId, bookId)` pair." Per Stage 3.5's `STAGE_3_5_C2_REACHABILITY.md`, this is not a
rare choreography of existing actions -- it requires an action the model's own
action-GENERATION mechanism does not expose at all for an already-held pair.

## Fresh verification of the structural claim (not re-trusting the prior finding)

`library/provengo/spec/js/lib_stories.js` line 282:
```js
ctx.bthread("createHold", "UserBook.CanCreateHold", function (userbook) {
  createHold(holdIdFor(userbook.userid, userbook.bookid), userbook.userid, userbook.bookid);
});
```

This matches the documented Context-managed-bthread convention at lines 200-203 of the same file
("One Context-managed bthread per [query] incarnation... A new incarnation receives its own fresh
bthread"): `ctx.bthread` spawns exactly one bthread per *incarnation* of the `UserBook.
CanCreateHold` query match, and that bthread's job is to create exactly one hold then end. If
`CanCreateHold` requires the ABSENCE of an existing hold for that pair (the plain reading of its
name, and the only reading consistent with a hold-creation gate existing at all), then once a
pair has a hold, that query stops matching it -- so the model can never spawn a SECOND
`createHold` bthread for the same pair, by construction of the bthread-spawning mechanism itself,
not as an accident of sampling frequency.

This independently corroborates Stage 3.5's finding (which argued the same point from
`fault_oracles.py`'s own comments and a doctoral integration report) directly from the model
source itself.

## Why this cannot be worked around without a model change

The only way to make the model's action space include "create a second hold for an already-held
pair" is to change what `UserBook.CanCreateHold` matches, or add a second query/bthread that
matches already-held pairs -- both are edits to `lib_stories.js` (or a query predicate it
depends on), i.e. a change to the protected Provengo model. The user's Stage 3.6 directive is
explicit and unconditional: **"Do not modify the original Provengo model under any
circumstances."** There is accordingly no path left to attempt.

This is the same conclusion Stage 3.5 reached (that a legitimate trace would require a model
change), now confirmed by a second, independent reading of the actual model source rather than
by trusting the prior report, exactly as the user's "investigate further" framing for B3 implied
should also happen here.

## What was NOT attempted, and why

No new scripted direct-API bypass was built or re-run in this stage -- Stage 3.5 already built
and validated one (`scripts/c2_direct_api_oracle.py`, live divergence confirmed), and the user's
clarification explicitly ruled that mechanism out as insufficient for Ranking-Function evaluation
("not automatically sufficient... verify that the targeted Traces represent legitimate system
behavior"). Re-running it would not change this stage's question, which is specifically about a
*model-driven* trace, not about re-confirming the SUT bug exists (already settled).

## Decision

Unchanged from Stage 3.5: **exclude C2 from the Ranking-Function evaluation pipeline**, keep
`c2_direct_api_oracle.py` as a standalone correctness check (confirms the C2 SUT arm genuinely
misbehaves), and leave `evaluate_selected_ensemble_v4.py` reporting `NOT_APPLICABLE` for C2 on
every ensemble. If the user wants C2 included in future Ranking comparisons, the only
methodologically sound path remains a scoped, explicitly-approved change to `lib_stories.js`'s
hold-creation bthread -- not performed here, and not something this investigation recommends
doing, since the user's directive treats the protected model as off-limits without qualification.
