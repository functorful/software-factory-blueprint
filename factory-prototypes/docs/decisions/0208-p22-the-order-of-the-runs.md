# 0208 P22: pilot, projection, freeze and resuming

Date: 2026-12-29
Capability: measurement; order of paid steps
Slug: `p22-the-order-of-the-runs`
Builds on: 0132, 0200

## Status

Adopted for P22. Written before the code and before any paid call.

## Context

Everything paid runs unattended under a cap, may be stopped at any call, and must not mix results made under different prompts.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| A change after the pilot | A rule not to | Rules like that are forgotten |
|  | **Results are stored under the hash of everything frozen** | Chosen. A change starts an empty store, and what was spent still counts |
| A stopped run | Starts again | Pays twice |
|  | **Goes on from its units** | Chosen: each finished unit has a key |

## Decision

1. Pilot, in this order: the stand-in's test; both controls for all twelve ideas; two public ideas through six arms, scorer included; checks and follow-ups on their two designed drafts; three broken specs through every check; then the projection. It stops before the arms if an idea is not admitted.
2. **Projection:** what the ledger holds, with thrown-away work, plus the mean cost of each kind of unit times the units left. At or under $48 the run may start. Above, it refuses and names the cuts in the brief's order: the planner, the repeats, readers with code on half the broken specs.
3. Frozen: prompts, schema, form, ideas, broken specs, scoring, models. Admission and the stand-in's test are kept by the hash of what they depend on, so a repaired idea runs only its own controls again.
4. Order of the run: arms, repeats, checks on the designed drafts, broken specs, planner. Units of different ideas run side by side, four calls at most.
5. A limited or failed call waits and is tried again. If that does not help, its unit stays open for the next start.
6. The pilot reports the share of input tokens read from the cache. Under half in the chats is an error.

## Consequences

- A repair of one public idea after the pilot costs the arms again. Admission comes first for that reason.

## Re-evaluate when

- The projection and the spend differ by more than a quarter.
