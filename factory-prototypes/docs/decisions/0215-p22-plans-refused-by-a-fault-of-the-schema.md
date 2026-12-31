# 0215 P22: every plan was refused, by a fault in the schema

Date: 2026-12-29
Capability: planning; measurement
Slug: `p22-plans-refused-by-a-fault-of-the-schema`
Builds on: 0210

## Status

Adopted for P22. Written after the full run, with the plans and their verdicts in view.

## Context

All eight of the planner's plans were refused. The cause is the build, not the planner:

- **The answer's schema had no room for the spec's id and hash.** The function that simplifies the plan schema for the provider dropped the names inside nested objects. `spec` had to be an empty object, and the check then refused it.
- **Two limits were never told.** The provider's schema takes no patterns or lengths, and the prompt did not name them: ids in small letters (four plans wrote `T1`), and a note of at most 600 characters (one plan wrote 616).

The pilot had no planner unit (0211 point 9), so it could not show this. The scripted client in the unit tests returned the pattern's plan and never looked at the schema it was given.

## Options considered

| Option | Verdict |
|---|---|
| Report eight refusals as the result | Says nothing about planners |
| Repair `planner.py` and pay for eight new plans | About $0.30, but `planner.py` is in the hash that all results are stored under |
| **Check the stored plans again, with the spec's reference and the case of the ids filled in by the script** | Chosen. No call, and nothing the model decided is changed |

## Decision

1. The report gives both judgements: `as_run`, and `with_the_schema_fault_repaired`. The stored results and `planner.py` stay as they ran.
2. The repair fills in the spec's id and hash and writes task ids in small letters, wherever they are named. Everything else is checked as it came.
3. The note that is too long stays refused. Shortening it would change what the planner wrote.
4. The rule for H10 stays as 0210 point 4 has it.

## Consequences

- With the repair, seven of eight plans pass. The pattern's plan is at least as good for seven of eight, and for eight of eight as run. H10 has the same answer either way.
- `later` had the same fault. Every plan left it empty, as small work should, so it changed nothing here.
- **For the design:** the script fills in what it knows already, such as the spec's reference, the base and the version. A model that has to copy them can only get them wrong.

## Re-evaluate when

- A planner is measured on work of size M. Then the schema needs its nested names, and the prompt the limits.
