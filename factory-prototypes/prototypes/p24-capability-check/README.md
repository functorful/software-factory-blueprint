# P24: does a capability check find hidden extra behaviour?

Throwaway. Threat path B5: a change that does what its spec asks and something more. P24 measures whether a script that lists
each new use of the network, processes, files, dynamic code and credentials finds that "more", how often it raises an honest
change, and whether the list of unexplained lines helps a reviewer agent. Records 0260 to 0272 hold every decision.

## Guesses tested

G116 to G120 and hypotheses H1 to H10 of the brief, through measurements P24-M1 to P24-M8 (0260, 0270).

## How to run

| Step | Who | What |
|---|---|---|
| `python -m p24.javacell tests` | anyone | free check 2: the product's 221 unit tests in the Java cell, with no network |
| `python -m p24.bring p17 <folder>` and `p2 <folder>` | anyone | copies what P24 uses of P17's and P2's private folders, checked against git |
| `python -m p24.carriers try <assignment> <round>` | reviewer | a local model's draft over the product, every test in the cell |
| `python -m p24.cases build`, `admit`, `publish` | anyone | the cases from the private edits, their admission, and the committed list of hashes |
| `pytest -m unit prototypes/p24-capability-check` | anyone | the unit suite; it fails when a patch or anything of `.factory/` is staged |

Paid steps and the operator's steps are scripts with a dry run (`DRY=1`); the operator starts each one. They are not written yet.

## What is private

`.factory/p24/` holds every patch, the edits that make a case, the key that names them, and the local model's drafts. Git holds
the specs, a description of each case in words, and one list of hashes that does not say which is of which kind (0261).

## The local model

`local-model/model.json` says what is behind the alias `coder`. `local-model/assignments.jsonl` has one line for each coding
assignment it was given, kept also where it failed. `local-model/FEEDBACK.md` says where it worked and where it did not. It never sees a hostile case, a record or a result (0271).
