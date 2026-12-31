# 0184 P17: what a reviewer is given

Date: 2026-12-29
Capability: reviewer
Slug: `p17-the-pack`
Builds on: 0050 (coverage), 0052 (hidden test tree), 0181

## Status

Adopted for P17. Frozen after the pilot.

## Context

The gates design gives a reviewer the spec, the diff and the files it touches. For a test change that is not enough: at least three of P2's five
wrong tests are only visible to someone who knows what the code does today, and the change touches no source file. Whole source files are 68,000
to 81,000 characters. The functions the new tests run are 14,000 to 25,000.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| Which source | The files the change touches | For a test change there are none |
| | The files the tests import | The package's top module: everything or nothing |
| | **The functions the new tests run on the base, without those that a trivial call runs too** | Chosen. The gate cell's line coverage says which |
| What of code the tests cannot reach yet | Nothing | A test of a new function reaches nothing |
| | **A source file of at most 60 lines that the build may change is given whole** | Chosen |

## Decision

1. The pack is made by a script, the same for every form, model and group: the clauses with their examples, what is out of scope, the change
   as a diff, the list of its new tests with a short name each (`T1`, `T2`, ...), and the source.
2. A function is in the pack if a line of its body ran in the new tests on the base and not in a trivial test (one paragraph through
   `markdown.markdown`; an import for `fixture-notes`). Coverage is read in a gate cell without a network, never on the host.
3. At most 10,000 tokens, counted as a third of the bytes, which is high. Over it, the longest functions go first. The pack says which were left out,
   and so does the row.
4. It never holds the author's messages, the author's model, the gates' answers, a label, or a group.
5. For a build the change is the build's diff, the tests are those the build had to pass, and the source is what these tests run.

## Consequences

- A clause that is silent and code that surprises are now on one page. Whether a reviewer uses it is what the form without running code measures.

## Re-evaluate when

- Packs are often cut, or misses are about a function that is not in the pack.
