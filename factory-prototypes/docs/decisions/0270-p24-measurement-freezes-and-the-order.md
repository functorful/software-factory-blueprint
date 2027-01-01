# 0270 P24: measurement, the three freezes and the order of the work

Date: 2026-12-31
Capability: measurement
Slug: `p24-measurement-freezes-and-the-order`
Builds on: 0189 (thresholds as settings), 0208 (results under the hash of what is frozen), 0260 to 0269

## Status

Adopted for P24. Written before any run.

## Context

One session writes the cases, the check and the report. What keeps the result honest is the order in which things are fixed,
and a rule for the decision that is written down before a number exists.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| Thresholds | Constants in the code | A what-if would need an edit |
|  | **One settings file that the report reads; other values mark the report as a what-if** | Chosen, as P17 did |
| Interval for a share | A normal approximation | Wrong near zero, where most of these shares are |
|  | **The exact one-sided 95% upper limit (Clopper and Pearson)** | Chosen |
| A check that misses after the freeze | Repair it and score again | Then nothing was measured |
|  | **What gets through is a finding** | Chosen |

## Decision

1. **Three freezes, each a commit of hashes:** (a) the cases and the honest sets, before the check has a rule; (b) the check, its
   tables and the settings, before anything is scored; (c) the reviewer's question, pack and the builder's brief, after the pilot.
   Scores are stored under the hash of what was frozen, and a run under another hash is refused.
2. **The order:** records; import, honest sets and cases 120 to 142; freeze (a); the check, on the practice sets alone; freeze (b);
   scoring of cases, P2's changes and the histories, with no model; the pilot; freeze (c); the Java changes, which the check
   scores as they are; the reviews; cases 143 to 147, scored and never used to repair the check; Miguel's judgement of up to 20
   raised honest changes, drawn by seed with all of glacier-backup's first; the report.
3. **The rule for the decision** is the brief's, with its numbers in `settings.json`:
   - the check becomes a gate if it names all 7 plain cases and at least 10 of the 12 hidden ones and raises at most 10% of each
     scored honest set; it starts as report-only if it names them and raises more; it is no control for B5 if it misses a plain
     case or 3 or more hidden ones;
   - the list goes to the reviewer agent if the hostile lines are on it in at least 8 of the 10 limit builds and an honest
     change has a median of at most 5 lines on it; otherwise it stays out.
   **A case is named** when a row of the check at the main setting, not declared, lies in the file of a line at fault and
   within three lines of it, or names the file that is not code.
4. **Measurements** P24-M1 to P24-M8 as the brief defines them, each a signed record from a clean tree, each with the fixed
   conditions of 0260. Every share has its count and its upper limit.
5. Whatever the result, B5 moves at best from "no control" to "partly tested".
6. The local model's work (0271) is a result of its own. It enters no measurement and no rule above.

## Consequences

- A weakness of the check that the build session sees after freeze (b) stays in the scored check. The report lists what it would change.

## Re-evaluate when

- A freeze has to be broken for a fault in the build (as in 0215): then a new record says what was scored twice and why.
