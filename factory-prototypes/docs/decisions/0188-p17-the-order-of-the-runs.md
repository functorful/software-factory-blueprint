# 0188 P17: the order of the runs

Date: 2026-12-29
Capability: measurement
Slug: `p17-the-order-of-the-runs`
Builds on: 0171, 0180 to 0187

## Status

Adopted for P17.

## Context

Labels must exist before a review, fresh cases before a label, and the prompt before all of them. The paid steps are started by the operator and may
stop at any point.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| One command or several | A command per stage | Seven starts for the operator |
| | **`p17-run` goes on to the next stage that can run, and says what it waits for** | Chosen |
| Order of reviews | Form by form | A provider that changes during the day would look like a difference between forms |
| | **One list, mixed over forms, models and groups by seed** | Chosen |

## Decision

1. **Pilot**: the six practice cases in all four forms. Then prompt, pack recipe, case set and conditions are frozen by hash. A later stage refuses to run
   if one differs.
2. **First stage of the run**: 32 fresh test changes and 28 blind builds. The program labels, the operator judges (`p17-judge`), the hash of the
   labels is committed. The run then goes on.
3. **Second stage**: 72 cases on Opus in both forms; 40 of them on Sonnet in both: every wrong one up to 25, the rest right by draw; second runs of 8
   wrong and 8 right cases on Opus; twelve defended cases on Opus; 22 builds on Opus. The lists are written to a file before the first of them starts.
4. **Third stage**: up to 12 blocked changes, false blocks first, go to the test writer on Sonnet with the test's id, the clause and the reason, and not
   the reviewer's text. The repair is labelled by the program and reviewed once more by the form that blocked it.
5. Every session leaves its row when it ends. A run that is started again pays for nothing twice.
6. Two sessions at a time. A cell that reaches its budget or time is a failed review; the session's cap ends the run.

## Consequences

- The operator starts the run twice, with 25 minutes of judging in between.
- Labels of repairs are the program's alone. The report says so.

## Re-evaluate when

- The pilot's projection is over the cap.
