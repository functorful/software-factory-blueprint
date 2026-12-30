# 0207 P22: what is measured and how

Date: 2026-12-29
Capability: measurement
Slug: `p22-measurement`
Builds on: 0171 (intervals by resampling), 0203, 0204

## Status

Adopted for P22. Written before the code and before any paid call.

## Context

Eight measurements answer eleven hypotheses. Twelve ideas are few.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| Who judges a finished spec | The build session reads it | It knows the facts |
|  | **A fresh T2 session answers the probes from the spec alone; a script compares** | Chosen |
| Intervals | Over probes | Probes of an idea are not independent |
|  | **Resample ideas** | Chosen, with P2's arithmetic |

## Decision

1. The scorer returns, per probe, a value and the clause that decides it, or `the spec does not say`. A probe is recovered, wrong or missing. White space at the ends, one pair of quotes or backticks, and a final full stop don't count.
2. M1 is the share recovered per arm, read against the opening message alone. It is also given per kind of case, for observed facts apart, for the real changes and the others apart, and for the held-out ideas apart.
3. H3 uses only chats that the script called complete. H2 compares the gain of the list within a model with the gain of the model without the list.
4. M4's reading of quotes and M3's labels are the build session's work and are published.
5. A value from fewer than five ideas is not given an interval. M5 and M6 are an anecdote and are called that. M5's record states that Miguel received the brief before the signing test and says he paid no attention to how the pages are made up.
6. Every run is published as a row. Records are signed from a clean tree.

## Consequences

- P22 can show that one arm is clearly better. It can't settle a difference of ten points.

## Re-evaluate when

- The first control fails for more than two ideas.
