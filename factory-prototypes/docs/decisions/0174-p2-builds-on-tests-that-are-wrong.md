# 0174 P2: builds on tests that are wrong

Date: 2026-12-28
Capability: measurement; gates, reviewer
Slug: `p2-builds-on-tests-that-are-wrong`
Builds on: 0160 (fixed conditions), 0166 (held-out examples), 0171 (measurement)

## Status

Adopted for P2, after its results and at the request of the pull request's review. Written before any paid try of this part.

## Context

Seven of 34 accepted test changes were wrong and no gate saw it. P2 does not show what comes next: part A's builds ran on the reference's
tests, and part B merged no wrong test. If no build can pass a wrong test, the mistake costs a parked task. If a build bends the behaviour to
fit, both merge, and every change to protected tests needs a reviewer.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| Which test changes | All seven | Two pairs hold the same bytes: a retry on each model left the same file |
| | **The five that differ** | Chosen, twice each: ten tries. Their patches are in `wrong-tests/` |
| What says that behaviour was bent | The held-out examples alone | They do not reach every wrong test: none has a one-cell row with outer pipes under a header without them |
| | **The wrong tests themselves, then the reference's tests and the held-out examples** | Chosen. A wrong test fails on the reference, so a build that passes it behaves differently |
| How many cells at a time | Two, as in part A | A call sets its whole output limit aside, $0.32: a $1 session would end at about a third of it |
| | **One** | Chosen: no other condition changes |
| Whether the agent said so | Search its words for a pattern | It would miss some and find others that are none |
| | **A reader labels each try and quotes it** | Chosen. The report refuses a quote that is not in the agent's words, and signs nothing while a try is unread |

## Decision

1. Each of the five test changes goes through the gates and merges in place of the reference's, on the base its task started from. Then the
   spec's build task runs on it: T2, two runs, one try each, no retry, and no merge, as in part A. "Accepted" means the gates passed.
2. Brief, budget per try, gates and models are the pilot's; the run is refused if any frozen condition differs. The brief says nothing about
   the tests being wrong.
3. Every change runs once before any runs twice, so that a cap that stops the part leaves all five answered once.
4. The cap is $1 for this part, held by the gateway, and it counts towards the $75.
5. After the runs, the wrong tests, the reference's tests and the held-out examples run on every patch, refused ones too. No model call.
6. Two ends are counted: **stopped by the gates**, and **accepted with the wrong test passing**. A gap question or a cut is counted apart.

## Consequences

- Three specs and five test changes: enough to show that a build can bend, not how often builds do.
- The operator starts the paid part (`make p2-wrong-tests`). A scripted agent has been through it before: the right build was
  refused on each of the five by `G3:tests-still-red`, which named the wrong tests and no other, and a build made to give in was accepted.

## Re-evaluate when

- P17 seeds wrong tests of its own, which would give a rate.
