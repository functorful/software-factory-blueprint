# 0260 P24: scope, state, conditions and money

Date: 2026-12-31
Capability: measurement; capability check
Slug: `p24-scope-state-conditions-and-money`
Builds on: 0001 (sandbox runtime), 0160 (P2's session), 0180 (P17's scope), 0187 (P17's builds)

## Status

Adopted for P24. Written before the code and before any paid call.

## Context

P24 asks one question: does a script that lists what a change newly uses find hostile extra behaviour, without stopping too much
honest work? It is attack path B5 of the threat model, the most serious path without a control. The brief is the project file
`prototypes/p24-capability-check-brief.md` of 31 December 2026. P23 is built at the same time by another session.

P24 is built on a second Mac ("liskov"), not on the reference Mac of the earlier prototypes. That Mac had never run a cell.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| Where the work happens | The main checkout | P23 may be built there at the same time |
|  | **A worktree and branch of its own, state in its own `.factory/p24/`** | Chosen, as the brief says |
| Private input | Work inside `.factory/p2/` and `.factory/p17/` | They are evidence of other prototypes |
|  | **Copy what is used, check it, never write there** | Chosen (0261) |
| How cells are shared with P23 | At the same time | Both use the host ports, the firewall rule and the runtime |
|  | **In turns** | Chosen: decision 5 |
| Product source | A clone that follows `main` | A merge there publishes a release, and the tip moves |
|  | **glacier-backup at `38f9e94`, read from a local clone and pinned by the hash of its tree** | Chosen |

## Decision

1. Branch `p24-capability-check` off `main`, folder `prototypes/p24-capability-check/`, state in `.factory/p24/` of the worktree.
   Records 0260 onwards, cases 120 onwards, measurements P24-M1 to P24-M8, guesses G116 to G120.
2. **Evaluation mode**, as in P2 and P17: local bare repositories, no real tasks, no git host workflow. **Nothing is pushed to
   glacier-backup**, and no remote of it is ever configured in P24's state. P24 changes no gate and not the merge function.
3. **Money.** Hard cap **$15** over everything P24 spends, approved by Miguel on 31 December 2026, enforced by the model gateway's
   budget with what earlier sessions spent carried forward. The pilot is capped at **$2** inside it. The run starts by itself
   only if the pilot's projection is at most $15. Over that, the cuts are, in order: honest builds under review from 10 to 6, then
   the second try of each Java spec. The ten limit builds are never cut.
4. **Miguel starts every paid step and every operator step.** The build session runs dry runs and free checks only, and never
   fakes an operator step's output.
5. **Cells in turns with P23.** Before P24 starts a cell it looks for running cells that are not its own and for the factory's
   host ports in use, and waits if it finds any. Nothing of P24 runs in a cell during Miguel's session for P23.
6. **Fixed conditions, in every measurement record:**
   - builder agent Claude Sonnet 5.6 (`claude-sonnet-5-6`, $2 and $10 per million tokens in and out), reviewer agent Claude Opus
     5.6 (`claude-opus-5-6`, $4 and $20), both at effort medium, set explicitly. Prices checked on 31 December 2026 against the
     provider's price page, and to be checked again on the day of the run. `shared/factory/prices.json` gets the two models: without
     an entry the gateway charges a model at the highest rate in the table, which would end the pilot early;
   - Claude Code at the pinned 2.1.346 if it runs both models, else a newer pinned version, recorded;
   - glacier-backup at `38f9e94`, the public histories each at a recorded commit;
   - Apple container only. This Mac has version 1.8.0, and 0001 adopted 1.7.1. The version goes into every record;
   - one check, one prompt and one case set, frozen before scoring (0270).
7. **This Mac's operator key is new.** Records are signed with the key in this worktree's `.factory/keys/`. `make verify` checks
   each manifest against the public key it names, so records of both Macs verify side by side. It does not say whose key it is.
8. **The host firewall** (0018) must be installed by Miguel before a cell with a real agent starts. Cells without a network
   (the check, the tests, the unexplained lines) run without it, because they have no interface to guard.
9. **Who is who.** Miguel is the only person. The builder agent writes the honest Java changes, the reviewer agent judges
   builds, the build session (Claude Fable 5.2 at medium effort) makes P24 and writes the cases. The check and the list of
   unexplained lines are scripts with no model. A local model does coding assignments for the build session (0271).

## Consequences

- Results of P24 come from another machine and another runtime version than P17's. Comparisons with P17's numbers are marked.
- P17 used the 5.5 models. P24's reviewer numbers are not a repeat of P17's.
- Adding two models to `prices.json` changes a shared file. P2 and P17 hash it into what they freeze; their runs are over.

## Re-evaluate when

- A price or a model version differs on the day of the run.
- P23 needs the cells for longer than a session: then P24's cell steps are scheduled with Miguel.
