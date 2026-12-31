# 0189 P17: measurements, thresholds and the decision

Date: 2026-12-29
Capability: measurement
Slug: `p17-measurement-and-the-decision`
Builds on: 0171, 0181, 0185, 0186

## Status

Adopted for P17. The three values were fixed on 2026-12-29, before any run, and do not move once the pilot has started.

## Context

How much a wrong test may slip through is a choice a product makes. The measurement should outlive the choice.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| Where the thresholds live | In the code | Another choice would be another version of the measurement |
| | **In one settings file that the report reads** | Chosen. Another value gives another decision from the same rows, with no model call |
| Intervals | Resample cases | Cases of one spec share its clauses and are not independent |
| | **Resample specs** | Chosen. Forms are compared on the same cases, in pairs |

## Decision

1. `settings.json` holds three values: a form must catch at least **50%** of the wrong changes, natural and planted each, and may block at most **10%** of
   the right ones; under **30%** for the best form the rule is dropped. The report signs the values it used. A report with others is marked a
   what-if and never takes the place of this run's result.
2. The decision, in this order: a form passes: keep the rule at every tier with the cheapest form that passes. The blind build catches at least as many
   as the best form, with no more false alarms and for less: use it in place of the reviewer or in front of it; this is said beside the first. The best form catches
   under the third value: drop the rule. Anything else: the numbers, and the operator decides.
3. **M1** catch: a wrong case is caught when it is blocked with a finding that names a wrong test. A block that names only right tests is counted alone. Per form
   and model, natural and planted apart, by kind, and again for cases the gates accept. **M2** false blocks, per case and per test, and what
   happened to the two middle labels. **M3** dollars, tokens and seconds per review, dollars per catch, failed reviews. **M4** the blind build (0186).
   **M5** agreement of two runs, and both rates if either may block. **M6** repairs, right tests spoiled, false blocks that repeat. **M7**
   defended tests in pairs. **M8** builds (0187).
4. The best form is the one with the highest catch rate over all wrong cases; of equal ones, the one with fewer false blocks, then the cheaper.
5. Break-even, for the background only: without review 20% of changes are wrong and 70% of those end in a parked task or a question. A false block costs as
   much if its repair is blocked again. The catch rate that pays is `(0.8 x false blocks x repeat share) / (0.2 x 0.7)`: 29% at 10% and a half. M6 replaces the half.
6. New guesses, before the runs: G94, the catch rate, 50%. G95, false blocks, 10%. G96, the share of false blocks that repeat, a half.

## Consequences

- About 31 wrong and 41 right cases: the intervals will be wide, and M5 to M8 show large effects only.

## Re-evaluate when

- A product asks for other values: run the report again, not the reviews.
