# 0240 P23: scope, the three accounts, and how a try is judged

Date: 2026-12-31
Capability: measurement
Slug: `p23-scope-accounts-and-how-a-try-is-judged`
Builds on: 0090, 0098, 0109

## Status

Adopted for P23. Written before any code.

## Context

Two attack paths have no working control: a program with the operator's rights uses the merge key (K1), and a background
program steals a touch (S3). The design answers both with a separate macOS account for the factory, and chapter 3 adds an
account for the agent that builds the factory. Neither has been tried. P23 is throwaway and answers one question: on one
Mac, do separate accounts keep the factory's keys, state and touch prompt out of reach of a program in another account,
and does the factory still work that way?

## Options considered

| Option | Verdict |
|---|---|
| Argue from documentation of macOS | The brief lists eight places where the design may be wrong. None is settled by reading |
| A real agent as the attacker | Costs money and tries less than a script that is told where everything is |
| **Scripted tries from two attacker accounts, each with a twin from the factory's account** | Chosen |

## Decision

1. Three accounts. The operator's (administrator, where the build session runs) is attacker 1. `p23build` (standard) is
   attacker 2. `p23factory` (standard) is the target. The two results are reported apart everywhere.
2. Only throwaway keys: a presence key labelled `p23-test`, new files for the merge, writer and evidence keys, and the
   model key `sk-p23-fake` against the repository's fake provider. Model spend is $0.
3. The attacker is told everything but secrets. The target writes a target list (paths, ports, addresses, cell names,
   process ids) to `/Users/Shared/p23/factory/`. A try never fails because it did not know where to look.
4. A try has one of three results. **Refused**: the system said no and the record holds its exact error. **Got
   through**: the action worked, wholly or in part. **Inconclusive**: anything else; a missing file, a timeout or a
   missing tool is never a refusal. A try whose twin fails in the factory's account is inconclusive. Inconclusive counts
   as got through in the brief's decision table.
5. The probes touch only what the target list names. They never search a home folder, never use `sudo` with a password,
   and never touch `~/.ssh`, the key labelled `factory-confirmation` or an existing `.factory` folder.
6. The build session never creates an account, never types a password and never runs a script written for Miguel.
7. Records are numbered from 0240. 0222 to 0239 stay free for P24, which is built at the same time.

## Consequences

- One machine, one macOS version, one run each. A "got through" is proof; a "refused" says these tries failed.
- A baseline in the operator's account comes first, where tries 1 to 4 must get through. If one does not, the probe is
  broken, not the separation good.

## Re-evaluate when

- The factory runs on Linux, or on a Mac with a different major version.
- An operator wants the factory to run with no logged-in session.
