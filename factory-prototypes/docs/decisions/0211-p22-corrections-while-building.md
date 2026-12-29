# 0211 P22: corrections while building

Date: 2026-12-29
Capability: spec intake; measurement
Slug: `p22-corrections-while-building`
Builds on: 0200 to 0210

## Status

Adopted for P22. Written after the code and before any paid call. Corrects points of 0203, 0204, 0206 and 0208.

## Context

Writing the material and running the whole pipeline with scripted models showed where the records were wrong or silent.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| A fault that one replacement can't plant | Leave it half planted | An example nearby would still settle the point |
|  | **Also take out that example** | Chosen for 8 of 24 |
| What `right` means in the stand-in's test | The same facts and the same level | Counts mistakes that change no answer |
|  | **The script would send a right answer** | Chosen; the strict comparison is in the stored rows |

## Decision

1. **`USE_DEFINITION_ORDER` is replaced** by automatic links with other schemes (3.10 to 3.11.4). Without observed facts from `False`, docs and tests give about three facts, and the brief asks for six.
2. **Tests for `permalink_leading` were not found** in 3.5's test file for the table of contents. Its two facts that are not observed come from the docs.
3. **Planted faults (0206 point 3):** a fault is one replacement or one new clause. Where one example would still settle the point, that example goes too. All are listed in `specs/faults.json`, each with what a catch has to say.
4. **`option-words` has no accepted clauses,** because P2 had none. Its readers with code get P2's copy of the package, with the planted defect.
5. **A match is right (0204 point 6)** when the script would send a right answer with no fact given yet: for a concrete question exactly the labelled facts, otherwise one of them.
6. **A request the provider refuses for its form** is not tried again after a wait. The unit stays open.
7. **A stand-in or scorer that is cut off or declines twice** leaves its unit open too. It says nothing about the arm.
8. **The operator's chats** run the critic once and the readers once, and put all questions into one follow-up. Two critic rounds would take him another half hour.
9. **The planner has no pilot unit.** The projection takes $0.14 a plan from the brief.

## Consequences

- With 7 to 9 probes an idea, 95 % on the full spec means all of them.
- The signing page lists every `does not apply`. A clean spec of five clauses has about 17, more than half a screen before the person's own clauses.

## Re-evaluate when

- The pilot refuses an idea or a call for a reason not listed here.
