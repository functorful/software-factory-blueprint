# 0186 P17: the blind build

Date: 2026-12-29
Capability: reviewer; measurement
Slug: `p17-the-blind-build`
Builds on: 0166, 0167 (briefs), 0181

## Status

Adopted for P17.

## Context

A builder that never sees the new tests reads the same clauses as the test writer. Where the two disagree, one of them is wrong, or the clause leaves it
open. A build costs about $0.05, and needs no opinion about a test.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| What the builder is told | P2's brief as it is | It says that the tests are in the repository |
| | **P2's brief without the new tests and without a word about them** | Chosen |
| When a build is of use | Only after the gates pass it | G3 refuses a build without a test for it, always |
| | **Always; the held-out examples say later whether it was right** | Chosen. Without held-out examples nobody would know, so M4 counts every build |

## Decision

1. Two builds per spec on Sonnet, for the 14 specs with test cases, each from the frozen repository, one try each. Budget and limits are those of a P2 build.
2. The files a build changed under `tests/` are left out: the builder may write tests of its own, and they are not part of the answer.
3. Every test change of the spec runs against each build. A test that fails is a **suspect**. A case is accused if one of its tests is.
4. M4 counts wrong cases accused and right cases accused, with the first build alone and with both: any of the two, and both together. A build that
   changed nothing accuses nobody and is counted as a build that failed.
5. For the fresh specs the blind builds that pass the held-out examples also decide "demands too much" (0181). That label is therefore left out of the blind
   build's own score there.

## Consequences

- The same rows answer what a reviewer costs when it looks at suspects alone: no further run is needed.

## Re-evaluate when

- Blind builds fail the held-out examples as often as test changes are wrong.
