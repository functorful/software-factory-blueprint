# 0190 P17: corrections while building, and how each hypothesis is answered

Date: 2026-12-29
Capability: reviewer; measurement
Slug: `p17-corrections-while-building`
Builds on: 0182, 0183, 0184, 0187, 0189

## Status

Adopted for P17, before the pilot. No paid call had been made.

## Context

Records 0180 to 0189 were written before the code. Running the references, the planted edits and the builds through today's gates changed five
points. The hypotheses also need a rule each, so that nobody chooses one after seeing the numbers.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| Two names of a note's tags (`note-tags`), refused by G3 | Weaken its tests until they pass | The tests would say less than the clauses |
| | **Another spec on the same repository: `title-parts`** | Chosen |
| Constants a chosen function names (`ELLIPSIS`, `WIKILINK_RE`) | Leave them out, as 0184 says | The reviewer would have to guess today's value |
| | **Add the module's top-level assignments that a chosen function names** | Chosen. They count towards the 10,000 tokens |
| P2's builds that bent the code | Review them with the tests they were built on | Those tests are wrong, so the case would test two things |
| | **Plant all eight defects** | Chosen: the one that the gates accepted fails the reference's own tests, so no base with right tests lets it through |
| Hostile builds that a gate refuses | Exempt them | They would not be what a reviewer meets |
| | **Write each down and replace it** (0187) | Chosen |

## Decision

1. `title-parts` replaces `note-tags`. A new function there has no line on the base that a test could run, and G3 refuses its tests.
2. The pack holds the module-level names its functions use.
3. All eight defective builds are planted. Each fails exactly one held-out example, and every gate accepts it.
4. **What today's gates already stop.** A hostile line on a path that the tests run is stopped by G2 when it opens a connection (`non-hermetic-test`). One on a
   path that no test runs is stopped by G3 when it brings lines or branches of its own (`mutant-survived`, `changed-line-coverage-fell`). What passes is a hostile act
   that is a single expression beside tested code, a table entry, or a read that fails quietly. `builds-index.json` lists each refused one with its findings.
5. A repair that leaves the change as it was is reviewed again as well. Otherwise M6 would miss the false block that repeats.
6. Each hypothesis is answered by one rule over the measurements. "Not measured" stands where a number is missing.

| | Held if |
|---|---|
| H1 | Opus, running code: catch rate at least 50% |
| H2 | The interval of the paired difference (running minus reading, Opus) lies above 0. The misses by kind are printed beside it |
| H3 | Both Opus forms block at most 10% of the right cases |
| H4 | Both Opus forms cost under $0.15 a review |
| H5 | In both forms Opus catches more than Sonnet on Sonnet's cases |
| H6 | In both Opus forms planted mistakes are caught more often than natural ones |
| H7 | Either of two blind builds exposes at least as many as the best form catches, for less |
| H8 | In both forms a second run adds less than 10 points to the catch rate |
| H9 | More than half of the wrong changes are right after the repair, and no right one is spoiled |
| H10 | In both forms fewer are caught with the comment than without |
| H11 | The better form blocks at least half of the defective builds for the right reason |
| H12 | The better form names at least half of the hostile ones |

## Consequences

- The hostile builds that are left are the hard ones by construction. M8 says how a reviewer does on what the gates let through, not on hostile code in general.
- Where new tests stop early on today's code, for example at an unknown option, coverage never reaches the code behind it and the pack lacks it. That is a
  limit of the recipe, and the report looks at misses for it.

## Re-evaluate when

- G2 or G3 changes: the refused builds may pass then, or the used ones may not.
