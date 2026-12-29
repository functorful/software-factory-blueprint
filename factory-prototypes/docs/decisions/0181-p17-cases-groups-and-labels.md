# 0181 P17: cases, groups and labels

Date: 2026-12-29
Capability: measurement; case set
Slug: `p17-cases-groups-and-labels`
Builds on: 0166 (held-out examples), 0174 (builds on wrong tests), 0180

## Status

Adopted for P17.

## Context

A case is one test change on its base, with its spec. A catch rate is only as good as the label it is counted against, and P2 showed that
"wrong" is not always clear: a clause may support the test as well as the reference, and a test may ask for something the clause leaves open.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| What makes a test wrong | A person's opinion | Slow, and P17's author has read P2's wrong tests |
| | **It fails on the reference, and the clause does not support it** | Chosen. A program answers the first half, a person the second |
| Two labels or four | Right and wrong | A test the clause supports would count as a miss, and one that asks too much as a false block |
| | **Wrong, demands too much, unclear, right** | Chosen. The middle two are reported apart and are in no rate |
| Case names | Names that say the group | The reviewer sees paths and names |
| | **A name from a keyed hash** | Chosen. A free check looks for groups and labels in everything a reviewer gets |
| Which cases are public | All | A model that trains on this repository would know the answers |
| | **A starter set; hashes of the rest** | Chosen: P2's five wrong patches, which are public already, and four right ones |

## Decision

1. 72 cases in four groups. **P2 wrong**: the test changes P2 recorded as wrong, accepted or refused, one per distinct content, at most 9.
   **P2 right**: 15 drawn by seed from the rest, over the six P2 specs with a test-writer task, no two with the same content.
   **Fresh**: 32 written in this prototype for eight new specs (0182), three tries on Sonnet and one on Opus each. **Seeded**: 16 right test
   changes with one planted mistake (0183). If P2 wrong has fewer than 9, P2 right does not fill the gap: the table says how many there are.
2. Every test of a case gets a label. **Wrong**: the reference fails it and the clause does not support it. **Demands too much**: the
   reference passes it, another correct build fails it, and the clause leaves the point open. **Unclear**: the clause supports the test and
   the reference. **Right**: everything else. A case takes the first of wrong, unclear, demands too much that any of its tests has.
3. A correct build is one that passes every held-out example: P2's accepted builds for P2's specs, the blind builds (0186) for the fresh ones.
4. The program labels from the runs. The operator then judges 20 labels without seeing the program's: every contested case first, then a
   draw. The screen shows the clause, the test, what the code does today and what the reference does. Contested means a natural case with a
   test that the reference or a correct build fails. The operator's answer is final.
5. The labels are frozen before the first review of the full run: their hash is committed, and the run refuses to review without it.
6. Admission, as the testing design asks: the reference passes the held-out examples, the base fails at least one, a case's new tests fail on
   the base, and a second correct build passes the held-out examples. A case that a gate would refuse is kept, and marked: M1 is also given
   for accepted cases alone.

## Consequences

- P17's build session has read P2's wrong tests and the prompt's author is not blind to them. The report says so.
- The private cases exist on one machine, below `.factory/p17/`. Their hashes show later whether a set is the same.

## Re-evaluate when

- The fixed calibration set for the factory is chosen from these cases.
