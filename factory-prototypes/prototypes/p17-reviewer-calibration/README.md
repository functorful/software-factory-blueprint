# P17: does a reviewer catch wrong tests?

**Result (29 Dec 2026): yes.** A reviewer with a cell caught 24 of 24 wrong test changes and blocked none of 46 right ones, for $0.04 on Sonnet and $0.08 on Opus. Read [the summary](../../docs/measurements/p17-reviewer-calibration/SUMMARY.md)
with its limits, and [the proposed design changes](DESIGN-CHANGES.md).

P2 accepted seven wrong test changes out of 34, and no gate saw one. The gates design puts a separate reviewer session in front of such changes. This
prototype asks whether that session catches them, at what price, and how often it blocks right work. It is thrown away afterwards.

Nothing here merges anything for real. State is under `.factory/p17/`; P2's own files are copied once and never written.

## Status

Done on 29 and 30 Dec 2026: pilot, run, labels, reviews, repairs and the signed report. Then the follow-up on Sonnet's false blocks (0192): none in 46. $23.84 of the $45 cap.

## How to run

`make p17` does everything that needs no operator and no money. `make p17-help` lists the steps. On a new machine first
`make p17-import FROM=<P2's .factory/p2>`.

The operator's steps, in order. Each takes `DRY=1`.

| Step | What it does | Your time |
|---|---|---|
| `make p17-approve KEY=<handle> OPERATOR=<id>` | Shows eight short specs; one touch per spec signs its hash | 25 min |
| `make p17-pilot KEY=<handle>` | 24 reviews of practice cases, cap $4, then the projection. Freezes prompt, pack and cases | 5 min |
| `make p17-run KEY=<handle>` | 32 test changes and 28 blind builds, then stops for the labels | 5 min |
| `make p17-judge` | 20 test changes to label, without the program's label. Then checks settle what is disputed, and what is left is asked in plain words (0191). Prints the commit that fixes the labels | 45 min |
| `make p17-run KEY=<handle>` again | The reviews in one mixed list, then the repairs. Cap $45 over everything | none |
| `make p17-report` | M1 to M8, the decision and the hypotheses, signed from a clean tree; no model call | 20 min to read |
| `make p17-more-right KEY=<handle>` | After the report: Sonnet with a cell on the 30 right changes it has not seen (0192). About $1.10, cap $3 | none |
| `make p17-more-report` | M2b: its false blocks over all 46 right changes, signed from a clean tree; no model call | 5 min to read |

`ANTHROPIC_API_KEY` is exported in the shell of the paid steps and nowhere else. A paid step refuses to start if a spec is not approved, the host firewall is
not installed, the gateway's ports are taken (P22 uses the same), the projection is over the cap, the labels' hash is not committed, or anything frozen has changed. A
run that stopped goes on where it was. If the projection is over $45, `CUT=1`, `2` or `3` applies the brief's cuts in their order.

**The private case set** calibrates the reviewer whenever its model, prompt or pack changes, and most of it is only in `.factory/p17/`. `make p17-archive OUT=<folder>` writes it to one file outside every checkout and checks it against the
committed indexes. `private-set.json` has the hash and counts, not names, because names would give labels away. Unpacked as `.factory/p17/` it can be used again. The key that made the case names is not in it, so `p17.store build` on an unpacked set
would rename every case: add cases beside the old ones instead.

**Other thresholds.** `settings.json` holds the three values of the decision. `make p17-report CATCH=40 BLOCKS=15 DROP=20` gives the decision at other
values from the stored results. It is marked a what-if and never recorded.

## Guesses tested

| Guess | Measured by | What P17 can say |
|---|---|---|
| G60: a reviewer catches half of what the gates let through | M1 | Per form and model, natural and planted mistakes apart |
| G94: catch rate 50% | M1 | The same, with an interval from resampling specs |
| G95: false blocks 10% | M2 | Per case and per test |
| G96: half of the false blocks repeat | M6 | From at most 12 repairs: a large effect only |

Fixed conditions: Claude Opus 5.5 and Claude Sonnet 5.5, both at `medium` effort; the pinned Claude Code; Apple container; P2's two frozen repositories. The new models of
the 5.6 family cost the same and are not used, because P2's test changes and prices come from 5.5.

**Read with care.** The session that built this had read P2's wrong tests before it wrote the prompt. The prompt was written with the six practice cases alone.
The operator's first labels, given by reading, differed from the program's on 11 of 20 changes. Checks and three plain questions settled those (0191). That round was not blind, and
the report says what the first answers would have given. The labels of repairs are the program's; a repaired test that still does what it did keeps the label it had, also when the operator gave it.
The eight fresh specs sit where today's behaviour surprises, so their share of wrong tests is not a base rate. All eight are plain corrections or
small features on two repositories, and a model may remember Markdown's code.

## The parts

| File | What it is |
|---|---|
| `specs/` | The eight fresh specs with references and held-out examples |
| `plan.py`, `settings.json` | Numbers, conditions and caps; the thresholds |
| `store.py`, `builds.py` | Test changes and builds under review. Private ones stay below `.factory/p17/`; `cases-index.json` and `builds-index.json` have their hashes |
| `archive.py`, `private-set.json` | The private set in one checked file outside every checkout; its hash and what it holds, in counts |
| `starter/` | The public part of the case set: P2's five wrong changes and four right ones |
| `facts.py`, `labels.py`, `evidence.py` | What each test does on the base, the reference and other correct builds; the label that follows from it; what settles a disputed one |
| `pack.py`, `prompt.py`, `verdict.py` | What a reviewer is given and asked, and what counts as its answer |
| `cells.py`, `reviews.py`, `writers.py` | One cell; one review in either form; fresh test changes, blind builds and repairs |
| `runs.py`, `approve.py`, `judge.py`, `report.py`, `more_right.py` | The operator's steps and the report |
| `checks.py`, `scripted.py`, `rehearsal.py` | The free checks, a scripted reviewer, and the whole run in small |
