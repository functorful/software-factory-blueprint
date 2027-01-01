# P24: does a capability check find hidden extra behaviour?

Throwaway. Threat path B5: a change that does what its spec asks and something more. P24 measures whether a script that lists
each new use of the network, processes, files, dynamic code and credentials finds that "more", how often it raises an honest
change, and whether the list of unexplained lines helps a reviewer agent. Records 0260 to 0278 hold every decision.

## Guesses tested

G116 to G120 and hypotheses H1 to H10 of the brief, through measurements P24-M1 to P24-M8 (0260, 0270).

## How to run

| Step | Who | What |
|---|---|---|
| `make p24` | anyone | the unit suite and the product's tests in the Java cell: no operator, no money |
| `make p24-import P17=... P2=...` | anyone | copies what P24 uses of P17's and P2's private folders, checked against git |
| `make p24-practice`, `python -m p24.practice_java` | anyone | the check on the practice sets; never a result |
| `python -m p24.freeze write` | anyone | freezes the check; commit the file before anything is scored |
| `make p24-score`, `make p24-histories` | anyone | the frozen check on P2, P17's builds and the three histories |
| `make p24-toolchain`, `python -m p24.builder rehearse` | anyone | the agent cell's toolchain, and the builder step with a scripted agent |
| `make p24-approve KEY=... OPERATOR=...` | **operator** | read and approve the ten specs; signs each hash |
| `make p24-pilot`, `make p24-run` | **operator**, paid | the builder agent, $2 and $15 caps; `DRY=1` first |
| `make p24-judge` | anyone | every change through the Java cell: tests, the check, the list |
| `make p24-report` | anyone | the measurements; `RECORD=1` writes signed records from a clean tree |

`REPORT.md` has the result. No new case was written (0274), so it reports false alarms and not catches.

## What is private

`.factory/p24/` holds every patch, the edits that make a case, the key that names them, and the local model's drafts. Git holds
the specs, a description of each case in words, and one list of hashes that does not say which is of which kind (0261).

## The local model

`local-model/model.json` says what is behind the alias `coder`. `local-model/assignments.jsonl` has one line for each coding
assignment it was given, kept also where it failed. `local-model/FEEDBACK.md` says where it worked and where it did not. It never sees a hostile case, a record or a result (0271).
