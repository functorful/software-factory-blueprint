# 0213 P22: a higher cap for the pilot

Date: 2026-12-29
Capability: spec intake; measurement
Slug: `p22-a-higher-cap-for-the-pilot`
Builds on: 0200, 0208, 0212

## Status

Adopted for P22. Decided by Miguel after the first pilot. Changes the pilot's cap in 0200 point 4.

## Context

The first pilot spent $8.09 of $9 and left seven units open. Six more run again after the repair in 0212. Together they cost about $3.20, so the pilot ends at about $11.30. With two calls in flight the client stops $1 below the cap.

## Options considered

| Option | Why, or why not |
|---|---|
| Keep $9 | The pilot can't finish, so there is no price for the readers on broken specs |
| **$13** | Chosen: it ends at about $11.30 and the client stops at $12 |

## Decision

1. The pilot's cap is **$13**, on the running total of P22's ledger.
2. The hard cap of $50 and the limit of $48 for the projection stay.

## Consequences

- The full run still projects to more than $48. What to cut, or whether to raise the hard cap, is decided on the finished pilot's prices.

## Re-evaluate when

- The pilot stops at $12 with units open.
