# P22: the spec chat, and the checks on a spec

Throwaway prototype. Work in the factory starts with a chat that turns two sentences from a person into a spec. P22 asks three things and keeps them apart:

1. Does the chat find what the person forgot to say?
2. Do the critic and the independent readers find what is unclear in a finished spec?
3. Does the person see a clause they never asked for, on the page they sign?

The brief is [docs/briefs/p22-spec-intake.md](../../docs/briefs/p22-spec-intake.md); decision records 0200 to 0216.

**Status: the paid run is finished, Miguel's own steps are not.** All 264 units and his two chats are done, and $55.38 of $60 is spent. He found the first signing page too messy to judge, so the six pages now have a clearer one ([0216](../../docs/decisions/0216-p22-a-signing-page-that-starts-with-examples.md)). Left are those pages, then labels, signed records and the answers below. One fault of the build showed in the planner's results and is corrected in the report ([0215](../../docs/decisions/0215-p22-plans-refused-by-a-fault-of-the-schema.md)).

## Guesses tested

| Id | Guess | Measured by | Result |
|---|---|---|---|
| H1 | A chat recovers more hidden requirements than one prompt or a form | M1 | Not run |
| H2 | The script's list of missing items helps more than a stronger model does | M1 | Not run |
| H3 | When the script says "complete", at least 80 % of the hidden requirements are in the spec | M1 | Not run |
| H4 | Independent readers catch planted ambiguity that the critic misses | M3 | Not run |
| H5 | "Ask for the exact form when an example only describes it" catches P2's kind of gap, without more false alarms | M3 | Not run |
| H6 | Two critic rounds are enough (part of G50) | M2 | Not run |
| H7 | An origin of "said" is right at least 95 % of the time, and a script stops a dishonest agent | M4 | The script half: corpus cases 100 to 107 pass. A true quote that doesn't support its clause passes the script |
| H8 | People see planted wrong clauses on the signing page | M5 | Not run |
| H9 | The stand-in is close enough to a person to trust M1's ranking | M6 | Not run |
| H10 | For small work, fixed patterns give plans as good as a planner's | M7 | Not run |
| H11 | Intake costs less than building the spec | M8 | Not run |

G97 to G100 are the register's guesses for cost, recovery, ambiguity and the person's minutes.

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
5. **Build session:** `python -m p22.labels --export`, label into `labels.json`, then `make p22-report RECORD=1`.

Each step from 2 to 4 takes `DRY=1`.

## Where things are

| Path | What |
|---|---|
| `src/p22/form.py`, `draft.py`, `chat.py` | The form script, the draft operations, the chat and the two baselines |
| `src/p22/checks.py`, `page.py`, `clear.py` | Critic, readers, comparison of answers; the first signing page and the one that replaced it |
| `src/p22/person.py`, `scorer.py`, `planner.py` | The stand-in, the probes, plans |
| `src/p22/run.py`, `live.py`, `judge.py`, `report.py` | Pilot and run, the operator's chats and pages, M1 to M8 |
| `schemas/` | Copies of the design's schemas, with one new field |
| `ideas/`, `specs/`, `form.json`, `stand-in-labels.json` | The test material |
| `.factory/p22/` (never in git) | Held-out ideas, pages, ledgers, results, the operator's chats |
