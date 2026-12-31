# 0200 P22: scope, state, conditions and money

Date: 2026-12-29
Capability: measurement; spec intake
Slug: `p22-scope-state-and-money`
Builds on: 0132 (own gateway session), 0166 (P2's specs)

## Status

Adopted for P22. Written before the code and before any paid call.

## Context

P22 asks whether a spec chat finds what a person forgot to say, whether checks find what is unclear in a finished spec, and whether a person
sees a clause they never asked for. The reviewed brief is `docs/briefs/p22-spec-intake.md`. P17 is being built at the same time.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| Beside P17 or in turns | In turns, as decision 5 of 0180 says | That rule exists because the host firewall lets cells reach only 18080, 18081 and 15353. P22 has no cells |
|  | **Beside it** | Chosen, on two conditions (decision 3) |
| Where model calls come from | Cells | They cost time and would measure nothing P22 asks |
|  | **A host process through P22's own gateway session** | Chosen, as P10 and P11 did |
| State | In the worktree | Lost with it |
|  | **`.factory/p22/` of the main checkout** | Chosen; found the way P10 finds it |

## Decision

1. No containers, no cells, no git host workflow, no presence signature. P22 says nothing about running the chat in a cell.
2. **For P22 this record replaces decision 5 of 0180** (a record on P17's branch), which says that P17 and P22 take turns. 0180 is not edited.
3. While P17 runs, P22 starts no suite with cells, only unit suites. A rate-limited or failed call is run again later and never stored as an answer.
4. Gateway on loopback port 8743, its own ledger, hard cap **$50** over everything P22 spends. The pilot is capped at $9 inside it. The client stops starting calls $0.50 below the cap for each call that may be in flight: four in the run, two in the pilot.
5. Fixed conditions, in every record: T3 is Claude Opus 5.5 ($4 and $20 per million tokens in and out), T2 is Claude Sonnet 5.5 ($2 and $10), both at effort medium; the stand-in is Claude Haiku 5.5 ($0.10 and $0.50). Critic, planner and both baselines use T3; readers and scorer T2; the answer comparison Haiku.
6. **Who is who.** Miguel is the operator and, in his own two chats, the person. In all other chats the stand-in, an agent, plays the person. The chat agent, critic, readers, planner, scorer and the build session are agents. The form script, the draft operations and the choice of which canned answer is sent are scripts.
7. Miguel starts every paid step. The build session runs only dry runs and free checks.
8. The brief names Fable 5.2 as the build model. This session runs on Claude Opus 5.6, and every record says so, because the build session writes facts, probes and labels.

## Consequences

- P22 and P17 may share a provider account, so either can be slowed by the other.
- Records 0156 to 0159 and 0176 to 0199 are reserved on this branch. Whichever of P17 and P22 merges second corrects those lines.

## Re-evaluate when

- A price or a model version differs on the day of the run.
