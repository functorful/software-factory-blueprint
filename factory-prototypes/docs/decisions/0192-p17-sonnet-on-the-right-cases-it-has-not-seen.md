# 0192 P17: Sonnet reviews the 30 right changes it has not seen

Date: 2026-12-30
Capability: measurement
Slug: `p17-sonnet-on-the-right-cases-it-has-not-seen`
Builds on: 0185, 0188, 0189, 0191. Changes none of them.

## Status

Adopted after the signed report of P17 and before any of these reviews. The operator asked for it.

## Context

The report keeps the rule with Sonnet and a cell as the cheapest form that passes. Its false blocks rest on 16 right changes: 15 got no objection and one review ended without a verdict. None blocked of 16 still allows a rate of up to 17 % (exact
binomial, one-sided 95 %), and the limit is 10 %. The run gave Sonnet 40 of the 71 changes to save money. The other 30 right changes have labels, packs and reviews by Opus already.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| Which changes | Some of the 30 | A choice, made by a session that knows the results |
| | **All 30** | Chosen: nothing to choose |
| Which forms | Both forms on Sonnet | Reading alone missed 8 of 24 wrong changes; more right ones do not help it |
| | **With a cell only** | Chosen |
| The review that ended without a verdict | Run it again | A second chance that no other review got |
| | **Leave it, and count it both ways** | Chosen |
| Where the result goes | New M1 to M8 | The signed records would no longer say what was decided on |
| | **A record of its own, M2b, beside them** | Chosen |

## Decision

1. Sonnet with a cell reviews each of the 30 once. Prompt, pack, cell, effort, prices and agent are those the pilot fixed; the step refuses to start if one of them changed.
2. The step has its own cap of $3. At the price of the 16 it costs about $1.10. All of P17 stays under its cap of $45.
3. It is read together with the 16, as 46 right changes, and only when all 30 are there. The rule, fixed now:

   | Blocked of 46 | What it says |
   |---|---|
   | 0 or 1 | The rate is shown to be under 10 % (upper bound 6.3 % or 9.9 %) |
   | 2 to 4 | The form still passes by 0189, which reads the measured share. That it is under 10 % is not shown |
   | 5 or more | The form no longer passes. The cheapest form that does takes its place: Opus that reads |

4. The same count is given with every review that ended without a verdict taken as a block, because such a review does not let a change through either. The first count decides, as in 0189.
5. No label changes because of these reviews. If a block looks right, a check is run and its answer is reported beside the count.
6. The record holds counts and no names of cases.

## Consequences

- This is a look after the result. The rule is fixed before the reviews and no change is picked, but the session that wrote it knew that Sonnet had blocked none of 16.
- The bound takes the changes as independent. They come from 14 specs, so it is somewhat too narrow. The interval from resampling specs is given beside it.
- It says nothing more about wrong changes: 24 of 24 stays what it is.

## Re-evaluate when

- The reviewer's model, prompt or pack changes: then the whole calibration set runs, not this part.
