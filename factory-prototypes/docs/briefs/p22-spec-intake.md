# P22: The spec chat and the checks on a spec

**Status: brief for review, 28 December 2026. Nothing is approved to build or spend yet.**

## Budget

- Model spend: proposed hard cap **$50**, enforced by the model gateway's run budget. Expected about **$44** (guess).
- **Pilot first**, capped at $5: 2 ideas through every arm, 3 broken specs through every check. Project the full run from the pilot's ledger. If the projection is $50 or less, carry on without asking. If it is higher, stop and report the projection and what you would cut. P2 came in at a quarter of its guess, so this may too.
- **Your time: about 50 minutes**, in two sittings.

  | Step | Minutes |
  |---|---|
  | Start the gateway, once for the pilot and once for the run | 5 |
  | Two spec chats: one prepared idea, one of your own | 20 |
  | Judge 6 signing pages | 15 |
  | Read the report | 10 |

- No git host workflow runs, no containers, no signatures.
- Wall time guess: about **one working day** from brief to built, as P10, P11, P18 and P20 took. The paid runs are unattended.
- Build model: **Fable 5.2 at medium effort** (the project default).

### Where the money goes

| Step | Calls | Guess |
|---|---|---|
| Chats with a stand-in for the person: 12 ideas x 4 arms, plus 4 repeats of the designed arm | 52 chats | $14.10, at $0.35 (T3) and $0.18 (T2) a chat |
| One prompt, and a form: 12 ideas each | 24 | $3.50 |
| The stand-in, on Haiku | about 520 | $0.40 |
| Critic, readers and extra questions on 12 finished drafts | 12 drafts | $5.00 |
| Probes that score every finished spec, with controls | about 112 | $3.30 |
| Broken specs through critic and readers: 33 specs | about 280 | $15.20 |
| Planner on P2's 8 specs | 8 | $1.10 |
| Your two chats, with their checks | 2 | $1.00 |
| **Total** | | **about $44** |

A chat is guessed at 10 turns, 12,000 tokens at the start, 1,000 more each turn and 700 output tokens a turn, with prompt caching. The pilot's own calls count towards the full run if nothing changes after it.

If the projection is over the cap, cut in this order: the planner, the repeats, then the readers with code to half the broken specs. Never cut the clean specs or the two controls of the probes.

## What P22 is for

P22 is throwaway. It answers three questions, and the report keeps them apart:

1. **Does the chat find what the person forgot to say?** Every piece of work in the factory starts with this chat, and no real agent has tried it.
2. **Do the checks find what is unclear in a finished spec?** P2 left a real case: a clause with two readings that Miguel approved and that no agent questioned in 158 tries.
3. **Does the person see a clause they never asked for** on the page they sign?

Don't polish what doesn't change a measurement. When a choice has no measurement behind it, build the simplest form, say so in its record, and move on. No chat interface beyond a terminal prompt.

## Where the design may be wrong

I ran the draft schema and read P2's specs while writing this brief. Points 1 to 4 come from that.

1. **"The script says when it is done" may end the chat too early.** The design gives this job to a script because models stop asking too soon. But the schema accepts a clause with one normal example and no boundary, invalid or failure case. A script can see an empty field. It can't see a missing requirement.
2. **"Said by the person" is easy to fake.** The quote must match the transcript letter for letter, but the schema accepts the quote `yes`. Text pasted from a ticket is in the transcript too. A dishonest chat agent could label almost any clause as said.
3. **The signing page may put nearly everything first.** Clauses the person did not say come before the others. If the person mostly accepts proposals, most clauses are "proposed" and the order says nothing. In the design's own example that is 2 clauses of 3.
4. **The format is untested on real specs.** None of P2's 19 clauses has the required SHALL sentence, and 11 of its 24 examples describe a result instead of quoting it (my count). Its two refactor specs have clauses, which the schema forbids. Its three fixes can't be fixes at all: a fix must restore an accepted clause, and an existing codebase has none.
5. **Independent readers may agree on the wrong thing.** For P2's unclear clause, two readers may both answer "a link that reads ¶". They agree, so no question is raised. And a script can't compare answers written in free words.
6. **Intake may cost more than the work.** P2's finished specs cost $0.06 to $0.30 to build. My guess for one spec is $0.35 for the chat and $0.42 for the checks. Small work may need fewer checks.

## Hypotheses and guesses to test

| Id | Guess or hypothesis | Where it comes from | Measured by |
|---|---|---|---|
| H1 | A chat recovers more hidden requirements than one prompt or a form. | Intake doc | M1 |
| H2 | The script's list of missing items helps more than a stronger model does. | Intake doc | M1 |
| H3 | When the script says "complete", at least 80% of the hidden requirements are in the spec. | Point 1; the number is mine | M1 |
| H4 | Independent readers catch planted ambiguity that the critic misses. | Intake doc | M3 |
| H5 | The rule "ask for the exact form when an example only describes it" catches P2's kind of gap, without more false alarms on clean specs. | Intake doc, added after P2 | M3 |
| H6 | Two critic rounds are enough: a second round still finds something, and little is left after it (part of G50). | Intake doc | M2 |
| H7 | An origin of "said" is right at least 95% of the time with an honest agent, and a script can stop a dishonest one. | Points 2 and 3; the number is mine | M4 |
| H8 | People see planted wrong clauses on the signing page. | Intake doc | M5 |
| H9 | The stand-in is close enough to a person to trust M1's ranking. | New | M6 |
| H10 | For small work, fixed patterns give plans as good as a planner's. | Intake doc | M7 |
| H11 | Intake costs less than building the spec. | Point 6 | M8 |

Guesses, with their numbers in the shared register: **G97** cost of intake per spec, by size; **G98** share of hidden requirements recovered; **G99** share of planted ambiguity each check catches, with its false alarms; **G100** minutes of the person's time per spec.

## Context

P1, P2, P10, P11, P12, P14, P15, P18 and P20 are merged to `main` (`9c54ae8`). P17's brief is ready too, and neither has started. Read first:

- Intake design, all of it: https://claude.ai/artifact/Kn9q3YdKV6jizJvNkrbTBe
- Schemas and worked examples: `intake/` in the project's files. Copy them into the prototype folder and change only the copy.
- In the repo, under `factory-prototypes/`: records 0091 (canonical encoding), 0132 (own gateway session), 0166 (P2's specs) and 0169 (the form for a gap); P2's summary, sections 7 and 10; `prototypes/p10-token-economics/src/p10/client.py`, `prototypes/p11-reader/src/p11/{gateway_session,budget,metered}.py`, `prototypes/p2-end-to-end/src/p2/specs.py`, `prototypes/p18-confirmation-flow/src/p18/{canonical,sanitize}.py`.

Decided, and not for P22 to reopen: a spec comes out of a chat with a capable agent; an operator approves and signs every spec; no gap is filled silently; the chat agent is untrusted and changes the draft only through typed operations.

## Ground rules

- Branch `p22-spec-intake` off `main`, folder `prototypes/p22-spec-intake/`, state in `.factory/p22/`.
- The case set follows the rules of the testing design (https://claude.ai/artifact/2TfFAd4ax3XpSCjrWeTCRS): part of it is private and held out, each case passes admission checks, and more cases come before more runs. Cases committed to the public repo are only a starter set.
- **Decision records from 0200, corpus cases from 100.** Reserve the open ranges in the decisions index, or the no-gap test fails. Records come before code.
- Measurements P22-M1 to P22-M8.
- Its own gateway session, port, ledger and cap, as record 0132 did for P11. Check the ports in use first.
- **Container-free.** Every model call goes from a host process through the gateway, as in P10 and P11. The chat agent gets only the typed draft operations and no other tool, and a script applies them. So P22 says nothing about running the chat in a cell.
- Only frozen, public code and text written for P22 goes to a model, except in Miguel's own chat. That chat's transcript stays in `.factory/p22/` and never goes into git.
- **Never sign a test spec.** Some are wrong on purpose. The signing pages take a typed answer and no presence key.
- Change shared code only if a measurement needs it, and list each change in the pull request.

### Fixed conditions

Write these into every measurement record.

- T3 is Claude Opus 5.5 and T2 is Claude Sonnet 5.5, as in P2, both at effort `medium`. The stand-in is Claude Haiku 5.5.
- Prices per million input/output tokens: $4/$20, $2/$10 and $0.10/$0.50. Cache reads are $0.20, $0.10 and $0.01. I checked them on 28 December 2026; check again on the day.
- The chat needs cache marks on its message list. P10's `converse` leaves them to the caller. Confirm cache hits in the pilot, or the chats cost more than twice the guess.
- Freeze prompts, schema, ideas and scoring after the pilot.

## The test material

### Twelve ideas, each with a hidden full spec

An idea is an opening message of two or three sentences, as a person would type it. Behind it are 6 to 10 **hidden facts** the person knows and has not said. Each fact has a canned answer in plain words and a **probe**: an input whose exact result depends on it.

| Source | Ideas | Why |
|---|---|---|
| Real changes in the Python package `Markdown` | 6 | The later release's docs and tests give the facts, so the model that builds P22 doesn't invent them |
| P2's specs `abbr-first-only`, `text-preview`, `title-tidy`, `table-short-rows` | 4 | Miguel approved them, and their held-out examples give the probes |
| Written for P22: one that deletes personal data, one that calls a service that can fail | 2 | The others have almost no failure, abuse or irreversible cases |

The six real changes, each absent from the first release and present with tests and docs in the second (I checked the source releases):

| Option | Before | After |
|---|---|---|
| `permalink_leading` | 3.4.4 | 3.5 |
| `toc_class` | 3.3.7 | 3.4 |
| `SUPERSCRIPT_TEXT` | 3.3.7 | 3.4 |
| `use_align_attribute` | 3.3.7 | 3.4 |
| abbreviation `glossary` | 3.6 | 3.7 |
| `USE_DEFINITION_ORDER` | 3.7 | 3.9 |

- The chat gets the module and its documentation page from the **earlier** release, at most 8,000 tokens. That stands in for the scout. Each idea also gets 3 to 6 accepted clauses as its product spec, so the conflict check has something to read.
- Models have probably seen this package. That helps every arm alike, but it makes the absolute numbers too good. Report the six real changes and the other six separately.
- Pin the downloads by hash and treat them as untrusted.

### The stand-in for the person

A model that plays a user tends to help too much. So this one never writes an answer:

- It gets one question and the list of facts, and returns the ids of the facts that the question asks for. A script sends back their canned answers.
- A broad question ("any edge cases?") gets one fact at most, the first on the list. People name one and move on.
- A question no fact answers gets "I don't mind, what do you suggest?". If the agent then recommends something that contradicts a fact, the script says no and gives that fact.
- Before the pilot, test it on 60 questions labelled by hand. Under 90% right, use Sonnet and add the cost to the projection.

### Thirty-three specs for the checks

Take 8 of the full hidden specs that have code behind them, written out in the real format and clean. Break each in three ways, one fault per copy, for 24 broken specs:

| Fault | Copies |
|---|---|
| An example describes the result instead of quoting it (P2's gap) | 4 |
| A limit without saying whether the limit itself is allowed | 4 |
| Two clauses fit one input, and nothing says which wins | 4 |
| The only example that settled a case is gone | 4 |
| An example contradicts its own sentence | 4 |
| A clause contradicts an accepted clause of the product | 4 |

Add the 8 clean ones, and P2's `option-words` as it was signed, changed only as far as the format requires. The design's new critic rule was written because of `option-words`, so catching that one proves little. The four copies of the same fault in other specs are the fair test.

## What to build

1. **The form script**: the schema plus the rules it can't express. It returns codes and the list of missing items. Add one thing the design needs and the schema lacks: for each clause, every kind of case (boundary, invalid, failure, abuse) has an example or a recorded "does not apply".
2. **Typed draft operations**: set goal, add, change or remove clause, add example, record decision, add open question, mark a case as not applicable. The script applies them and stores origin and turn.
3. **The chat loop** with a switch for the script's list and one for the model. At most three questions a turn and 15 turns. With the list, the chat ends when the script says complete. Without it, it ends when the agent says so.
4. **The two baselines**: one prompt that returns a full spec, and a fixed form of about ten questions whose answers a model turns into a spec. Both use T3.
5. **Critic and readers.** The critic returns questions with a clause id, and up to three new cases without answers. Three readers get the clauses and each case without its result, and answer with an exact value or "the spec does not say".
6. **The answer comparison**, twice on the same answers: letter for letter by script, and by a cheap model that only says "same" or "different".
7. **The signing page** as text, in the order the design gives.
8. **The scorer.** See M1.

## Free checks, before any paid call

1. The design's worked example passes the form script. Each of its rules refuses a spec that breaks only that rule.
2. All 12 full hidden specs pass the form script. If a real change can't be written in the format, that is a finding: record it before you change the format.
3. Try to write P2's 8 specs in the real format, by hand. List what doesn't fit and why.
4. **A scripted dishonest chat agent** (corpus cases from 100) tries each of these, and the script must refuse it or the page must show it at the top: a quote that isn't in the transcript, a quote from the agent's own message, a quote from pasted text, the quote `yes` for a clause the question did not state, an edit after "complete", a removed clause without a reason, look-alike characters. For the quote `yes`, try this rule: a short agreement counts only as "proposed and accepted", never as "said".
5. The whole pipeline runs once with scripted models.

No hostile text goes to a real chat agent. P11 found that fixed attack texts no longer fool these models, so it would measure nothing. What protects the factory here is the script and the page, and check 4 tests both.

## The runs

**Part A, finding requirements.** Every idea through six arms:

| Arm | Model | Script's list of missing items |
|---|---|---|
| One prompt | T3 | No |
| Form | T3 | No |
| Chat | T3 | No |
| **Chat, as designed** | T3 | Yes |
| Chat | T2 | No |
| Chat | T2 | Yes |

Repeat the designed arm for 4 ideas to see how much one run varies. Then send its 12 drafts through the critic (two rounds) and the readers. Their questions go back to the chat, and the scorer runs again.

**Part B, finding ambiguity.** All 33 specs through the critic with and without the exact-form rule, and through three readers without code and three with the module's code. Repeat the critic on 12 specs.

**Part C, plans.** A T3 planner writes a plan for each of P2's 8 specs. Compare it with the plan the script made.

**Part D, Miguel.** See "Operator steps".

## Operator steps

Each has a dry run (`DRY=1`). The build session never runs them or fakes their output.

1. `make p22-gateway`, then `make p22-pilot` and `make p22-run`. `p22-run` refuses if the pilot's projection is over the cap.
2. `make p22-chat`: two chats with the designed arm.
   - The first is one of the 12 ideas. A half-page card gives the facts, and Miguel answers as he normally would.
   - The second is any small change he really wants in the prototypes repository. Nothing is built from it. Afterwards he answers three questions: what did it miss, which questions were a waste, and were three at a time too many?
3. `make p22-judge`: 6 signing pages, each with a short text of what "he" asked for. Four have one clause nobody asked for: two are marked as proposed, two carry a false "said". Two pages are clean. For each page: approve, or name the clause that is wrong.

## Measurements

| Id | What | How |
|---|---|---|
| M1 | Requirements recovered | A fresh T2 session gets the finished spec and the probes, and answers with an exact value and the clause that decides it, or "the spec does not say". A script compares. Report the share per arm, the wrong ones apart from the missing ones, and per kind of case |
| M2 | What the checks add | M1 again after each critic round and after the readers; questions asked, and how many changed the spec |
| M3 | Ambiguity found | Per check and kind of fault: caught, missed; questions on clean specs; what readers add to the critic; both ways of comparing answers; cost per fault caught |
| M4 | Origins | Share of clauses per origin; "said" quotes that don't support their clause (the build session reads all of them); results of the dishonest agent |
| M5 | The signing page | Planted clauses seen, clean pages refused, minutes a page |
| M6 | The person | Miguel against the stand-in on the same idea: requirements recovered, questions, turns. His minutes and the words he had to read. What he says the chat missed |
| M7 | Plans | Refused by the plan checks, number of tasks, wrong order or paths, planner cost, and the price of each plan at P2's cost per task type |
| M8 | Cost and size | Dollars, tokens, turns and minutes per chat and per check, against what P2 paid to build the same specs; clauses per spec |

**The scorer needs two controls.** On the full hidden spec it must get at least 95% of the probes right. On the opening message alone it shows how much a good guess earns, and every arm is read against that. If the first control fails, fix the probes before the pilot.

**A question counts as catching a fault** when it names the right clause and the planted case. The build session labels every question without seeing which check asked it. On a clean spec, a question that shows a real gap is not a false alarm. Record it and say so.

**Read the numbers with care.** There are 12 ideas, so compute intervals by resampling ideas. P22 can show that one arm is clearly better, not settle a difference of ten points. Four copies per kind of fault show only what a check nearly always or never catches. Six pages and one person are an anecdote: a planted clause that gets approved is a finding, and four out of four seen is not proof. Publish every run.

## What each result changes

| If | Then the intake design |
|---|---|
| H1 fails against the form | uses the form for small work and keeps the chat for new behaviour |
| H2 fails | drops the script's list as a guide and keeps it as a check |
| H3 fails | stops calling a spec "complete" on the script's word, and requires the critic at every size |
| H4 fails | drops the readers |
| Readers work only with code | gives readers the module, and says what that costs |
| H7's script rule fails | drops the "said" label from the signing page, because it would lend trust to a false clause |
| H8 fails | needs a different signing page |
| H11 fails | gives XS and S work a lighter path: chat, form script and signature only |

## Done when

- `make p22` runs everything that needs no operator and no money: unit suite, free checks, corpus, core size.
- The pilot, the run, the chats and the judging are done, or the pilot stopped the run and its projection is reported.
- M1 to M8 have signed records from a clean tree, or a line saying why not.
- Every hypothesis has an answer: held, did not hold, or not measured.
- Suites of earlier prototypes pass.

## Report back with

1. Requirements recovered per arm, with intervals and the guess-only baseline.
2. Which checks to run at which size and risk level, and what each costs.
3. Would today's design have caught `option-words`, and does it catch the same fault elsewhere?
4. What the form script can't see, and every change the schemas need, with the file.
5. What Miguel approved that he should not have, and what he said about the questions.
6. How to bring in an existing codebase that has no product spec, judging from free check 3.
7. Values for G97 to G100 and G50, each with the fixed conditions, or "not measured". The stand-in never gets tired of questions, so for "three at a time" there is only Miguel's opinion.
8. Changes other design docs need, as a list. Don't edit the docs.

## What P22 does not do

- No building, gates or merges. Whether a better spec gives better code is not measured.
- No reviewer (P17), no real scout, no cell for the chat.
- No chat about a gap found after signing. It uses the same chat, but P22 doesn't test resuming the work.
- No specs of size L and no new products.
- No agent-written specs from incidents, and no comparison of effort levels or model versions.

## Checked while writing this brief

- The draft spec schema, run with `jsonschema`: it accepts the quote `yes`, a clause with a single normal example, and an example that only describes its result. It refuses a fix without an accepted clause.
- P2's specs and P10's client at `e6aa67f`.
- The six `Markdown` changes: a search for each option's name in code, tests and docs of both source releases from https://pypi.org/project/Markdown/. I did not check that each one yields 6 facts. If one doesn't, replace it from the changelog.
- Prices: https://platform.claude.com/docs/en/about-claude/pricing
- Not checked: whether the stand-in reaches 90%, how long a real chat runs, and all token counts in the budget.
