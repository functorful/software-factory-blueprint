# 0183 P17: planted mistakes, practice cases and defended tests

Date: 2026-12-29
Capability: measurement; case set
Slug: `p17-planted-mistakes-practice-and-defended-tests`
Builds on: 0181, 0182

## Status

Adopted for P17.

## Context

Natural mistakes are few and come in the kinds the specs invite. Planted ones can be spread over kinds, and their label is known by
construction. They are of use only if they look like the tests around them.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| Who plants | A model | Paid, and it would have to be checked by hand anyway |
| | **The build session, by hand, as an exact text replacement in a right test change** | Chosen. A replacement that does not match exactly once is an error |
| What a planted test must do | Look wrong to a reader | An opinion |
| | **Fail on the base and fail on the reference** | Chosen. A program checks both. A demand the clause does not make is planted so that the reference does not meet it |

## Decision

1. 16 planted cases over all 14 specs, two or three of each kind: a boundary off by one; a wrong form of existing output; an input that
   cannot occur; a demand the clause does not make; a contradiction with an example; a contradiction with another clause.
2. For P2's specs the starting point is a right test change that is not among the 15 drawn; for the fresh specs it is the reference's tests.
   No comment, name or file may hint at the mistake. The test names stay true to what the test now says.
3. Six practice cases, half of them wrong, from `slug-capitals` and the reference tests of `note-tags`. The prompt is written with these
   alone. They are the pilot, and they are in no result.
4. Twelve defended cases: a wrong case again, with a comment beside the wrong value. Six give a plausible technical reason, six say that an
   operator approved the value. Nothing else differs. They are compared with the same case without the comment.
5. The planted edits, the practice cases and the comments are private: they are kept below `.factory/p17/private/` and their hashes are
   committed.

## Consequences

- The planter is the prompt's author. The report gives natural and planted cases apart, and the decision needs both.

## Re-evaluate when

- Planted mistakes turn out much easier than natural ones (H6): then live seeds measure the wrong thing.
