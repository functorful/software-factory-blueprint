# P22 follow-up brief: the new order for writing specs, run as a whole

For Miguel's build agent. Miguel decided on 30 December 2026: adopt the new order and test it first, with P22's cap raised from $60 to $65. Miguel starts the paid steps.

## Why

P22 measured the parts of intake one by one. The design now joins them in an order that never ran: ten fixed questions, then a chat, a script check and one critic round. This run shows whether that order works from start to end, what it recovers and what it costs. With twelve ideas it can't settle a difference of ten points, and it can't say which change caused a result.

## Where

- Start after PR #11 is merged, with its review corrections in. Branch `p22-combined-order` off `main`, in a small PR of its own. Records from 0219; corpus cases from 108.
- **Do not edit the files listed in `PROMPT_FILES`** (`run.py`). They are in the frozen hash, and the stored results depend on it. Put the new path in a new module, with its own store and its own hash.
- `budget.py` is not in the hash: set `HARD_CAP_USD` to 65 and `GO_ON_USD` to 63. Allow two calls in flight.
- No cells, so it may run beside P17.

## The path to run

| Step | Who | What |
|---|---|---|
| 1. Form | Script, stand-in | The ten questions of `form.json`, answered by the stand-in under the rule of record 0204, with the same models as before |
| 2. Chat | T2 agent | Starts from the opening message and the form's answers, and asks only what is still open. It does not see the list of missing items. At most 15 turns and 30 calls |
| 3. Check | Script | Runs when the agent calls `finish`. If something is missing, the agent gets the list and goes on. If nothing is, the spec is "well-formed" |
| 4. Critic | T3 agent | One round, with the rule on exact form |
| 5. Follow-up | T2 agent | Settles the critic's questions, under the same rules as step 2 and with the limits P22 used |

Four rules from the review apply in steps 2 and 5:

- **The agent never asks the person to confirm "does not apply".** Take `confirm` out of the `ask` tool. The agent may still mark a case. The check accepts the mark, and the output lists it as the agent's assumption.
- **No recommendations.** Take `recommendation` out of the `ask` tool. The prompt tells the agent to show two concrete results where an answer changes behaviour. When the person has no preference, the agent chooses and marks the clause as proposed.
- **The script writes decisions.** `record_decision` takes only the question's id, and the script copies the person's answer. Corpus case 108: an agent that tries to record something else has no way to do it.
- **Every call that ends in a limit counts as it is,** as in P22.

## What to measure

Run the twelve ideas once each. Score each spec after step 3 and again after step 5, with the same probes and scorer. Publish each row under P22's rules for held-out words.

| Id | Question | Rule, fixed now |
|---|---|---|
| C1 | Does it finish? | At least 11 of 12 are well-formed after step 5 without reaching a limit |
| C2 | Does it recover enough? | After step 5: 80 % or more, adopt it. From 74 % to under 80 %, the T3 model writes small specs too. Under 74 %, do not adopt it, and Miguel decides again |
| C3 | Is it cheap enough? | At most $0.60 a spec on average, without the stand-in's and the scorer's calls |
| C4 | Does the chat add to the form? | Report the facts first brought out by the form, by the chat and by the follow-up, at one and at two facts per broad question. No threshold |
| C5 | Does it write wrong things? | At most 5 % of the probes are wrong after step 5 |

80 % is what the approved chat reached after one critic round, and 74 % is what it reached alone. Give 90 % intervals from resampling ideas, but apply the rules to the point values. Compare with the stored arms `form`, `chat-t3`, `chat-t2` and `chat-t3-list`, and with `critic-1`.

## Order and money

1. **Free.** Unit tests with the scripted client, case 108 and a dry run.
2. **Pilot.** `superscript-text` and `title-tidy`, then a projection. Go on if the projected total for all of P22 is $63 or less.
3. **Run.** The other ten ideas. No prompt changes after the pilot. If a fault forces one, run the two pilot ideas again and say so.
4. **Report.** Signed records, a new section in `SUMMARY.md` with a verdict on C1 to C5, and corrections to proposals 1 and 9 in `DESIGN-CHANGES.md`.

Expected spend is about $5 to $7 (a guess from P22's prices per unit). P22 has spent $55.38. Miguel starts the gateway, the pilot and the run. He has no chats and no pages to judge.

## Leave out

No new ideas, arms, repeats, readers, signing page or chats with Miguel.
