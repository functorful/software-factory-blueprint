# 0210 P22: a planner against the fixed patterns

Date: 2026-12-29
Capability: planning
Slug: `p22-plans-from-a-planner`
Builds on: 0166 (plans from patterns), the intake design

## Status

Adopted for P22. Written before the code and before any paid call.

## Context

The design lets a script plan small work. P2's eight specs have such plans and measured prices, so a planner's plans can be held against them.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| Does anything get built? | Yes | Not what P22 asks |
|  | **No: plans are checked and priced** | Chosen |

## Decision

1. A T3 session gets a P2 spec in the real format, the component map and the list of files, and returns a plan. One try, no repair.
2. A script checks it as the design says: the right spec and base; every clause with a test task and a build task; order without a loop; paths inside the component; no build task that may touch tests; at most three clauses a task; no unknown request.
3. Each plan is priced with P2's mean cost for the type of task on the starting model. The planner's own cost is added.
4. A plan is as good when it passes the checks, has no wrong order or path, and costs no more. H10 holds if the pattern's plan is at least as good for seven of eight.

## Consequences

- P2's specs are small, so nothing follows for size M and up.

## Re-evaluate when

- Specs of size M exist.
