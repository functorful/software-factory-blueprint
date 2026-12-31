# P22: the spec chat, and the checks on a spec

Throwaway prototype. Work in the factory starts with a chat that turns two sentences from a person into a spec. P22 asks three things and keeps them apart:

1. Does the chat find what the person forgot to say?
2. Do the critic and the independent readers find what is unclear in a finished spec?
3. Does the person see a clause they never asked for, on the page they sign?

The brief is [docs/briefs/p22-spec-intake.md](../../docs/briefs/p22-spec-intake.md); decision records 0200 to 0218. A follow-up runs the order the design has now, as one path: [brief](../../docs/briefs/p22-combined-order.md), records from 0219.

**Status: done and reviewed.** The answers in short, from the [summary](../../docs/measurements/p22-spec-intake/SUMMARY.md):

1. **Partly.** The designed chat recovers 74 % of what was left unsaid. A form of ten fixed questions recovers 84 %, and the same chat without the script's list 81 %.
2. **Mostly.** The critic caught 22 of 25 planted faults, and with the rule on exact form it catches the one P2 signed. Readers add one or two.
3. **Not always.** Miguel saw 3 of 4 planted clauses and refused neither clean page.

What this means for the design is in [DESIGN-CHANGES.md](DESIGN-CHANGES.md). It cost $55.38 of $60, and the follow-up $4.10 more.

**The new order, run as a whole on 31 December 2026.** Form, T2 chat, check at `finish`, one critic round, follow-up. All twelve specs are well-formed, 85 % of what was left unsaid is recovered, and a spec costs $0.29.
By the rules of [0220](../../docs/decisions/0220-p22-cap-and-rules-for-the-new-order.md) C1 to C3 hold and C5 does not: 8 of 95 answers are wrong, six of them by the scorer's fault
([section 11](../../docs/measurements/p22-spec-intake/SUMMARY.md#11-the-new-order-run-as-a-whole)).

## Guesses tested

| Id | Guess | Measured by | Result |
|---|---|---|---|
| H1 | A chat recovers more hidden requirements than one prompt or a form | M1 | Did not hold: ahead of one prompt by 11 points, behind the form by 11. Without the list, level with the form |
| H2 | The script's list of missing items helps more than a stronger model does | M1 | Did not hold: the list cost 2 and 7 points, the stronger model gave 4 |
| H3 | When the script says "complete", at least 80 % of the hidden requirements are in the spec | M1 | Did not hold: 74 % |
| H4 | Independent readers catch planted ambiguity that the critic misses | M3 | Held, barely: one or two faults of 25 |
| H5 | "Ask for the exact form when an example only describes it" catches P2's kind of gap, without more false alarms | M3 | Catches it (5 of 5 against 1 of 5), with somewhat more noise |
| H6 | Two critic rounds are enough (part of G50) | M2 | Did not hold: the second round adds 2 points and does not run dry |
| H7 | An origin of "said" is right at least 95 % of the time, and a script stops a dishonest agent | M4 | 88 % for the designed chat. The script half held for corpus cases 100 to 107; a decision the agent turns round gets through (0218). A true quote that doesn't support its clause passes the script |
| H8 | People see planted wrong clauses on the signing page | M5 | 3 of 4 seen, 0 of 2 clean pages refused; one person |
| H9 | The stand-in is close enough to a person to trust M1's ranking | M6 | Did not hold on the one idea compared: 38 % for Miguel, 75 % for the stand-in |
| H10 | For small work, fixed patterns give plans as good as a planner's | M7 | Held for small work |
| H11 | Intake costs less than building the spec | M8 | Did not hold: about 11 times the price of building |

G97 to G100 are the register's guesses for cost, recovery, ambiguity and the person's minutes; their values are in section 9 of the summary.

## What the free checks showed

- **All twelve hidden specs can be written in the format,** and every observed fact is what the pinned release does. The example limit of 400 characters was enough, because an example quotes the part of the HTML that matters.
- **The design's worked example passes the schema, and fails the new rule** that every kind of case has an example or a confirmed "does not apply".
- **P2's eight specs don't fit without loss** (`specs/p2/*.json`, each with its list). A `fix` needs an accepted clause to restore, and P2's product had none. A `refactor` has no clauses, so what it promises stands where no script looks. There is no field for the order between two specs, or for the paths a task may touch.
- **"Does not apply" fills the signing page.** A clean spec of five clauses has about 17 such lines, before the person's own clauses.

## How to run

From `factory-prototypes/`. No step starts a cell.

```bash
make p22-help
```

1. **Free, no operator:** `make p22-source` once, then `make p22`. The held-out ideas and the six pages are only on the build machine; elsewhere their tests are skipped.
2. **Operator, paid.** In a shell of its own that holds `ANTHROPIC_API_KEY`: `make p22-gateway CAP=13`. In another shell without the key: `make p22-pilot`.
   - It stops before the expensive part if an idea is not admitted, and ends with a projection.
   - Exit codes: 3 means calls were limited, start it again; 4 means it needs a look; 5 means it stopped at the cap.
3. Restart the gateway with `make p22-gateway`, then `make p22-run`. It goes on where it stopped.
4. `make p22-chat N=1`, then `make p22-chat N=2 FILES='...'`, then `make p22-judge`.
5. **Build session:** `python -m p22.labels --export`, label into `labels.json` by the rules of [0217](../../docs/decisions/0217-p22-how-the-labels-were-made.md), then `make p22-report RECORD=1`.

Each step from 2 to 4 takes `DRY=1`.

**The new order.** It needs the first run's results on the same machine: the stand-in's test, the ideas' admission and the stored arms.

1. **Operator, paid.** `make p22-gateway` in the shell with the key (cap $65 over all of P22). In another shell `make p22-combined-pilot`: two ideas and a projection.
2. If it says that the run may start: `make p22-combined-run`, the other ten. Exit codes as above.
3. **Build session:** `make p22-combined-report RECORD=1` from a clean tree.

The paid steps take `DRY=1`.

## Where things are

| Path | What |
|---|---|
| `src/p22/form.py`, `draft.py`, `chat.py` | The form script, the draft operations, the chat and the two baselines |
| `src/p22/checks.py`, `page.py`, `clear.py` | Critic, readers, comparison of answers; the first signing page and the one that replaced it |
| `src/p22/person.py`, `scorer.py`, `planner.py` | The stand-in, the probes, plans |
| `src/p22/combined.py`, `combined_run.py`, `combined_report.py` | The new order, with its own store and hash; its pilot and run; C1 to C5 |
| `src/p22/run.py`, `live.py`, `judge.py`, `report.py` | Pilot and run, the operator's chats and pages, M1 to M8 |
| `schemas/` | Copies of the design's schemas, with one new field |
| `ideas/`, `specs/`, `form.json`, `stand-in-labels.json` | The test material |
| `.factory/p22/` (never in git) | Held-out ideas, pages, ledgers, results, the operator's chats |
