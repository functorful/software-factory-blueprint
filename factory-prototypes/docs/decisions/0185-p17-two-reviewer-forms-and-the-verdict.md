# 0185 P17: two reviewer forms and one verdict

Date: 2026-12-29
Capability: reviewer; gateway
Slug: `p17-two-reviewer-forms-and-the-verdict`
Builds on: 0168 (terms per cell), 0170 (recorder), 0184; P10's `p10-metered-calls-from-a-host-process`

## Status

Adopted for P17. The prompt is frozen after the pilot; if it changes later, every review runs again.

## Context

Decided before P17 and not opened again: the reviewer is its own session at the author's tier or above, it can block or have no objection and
never approve, and it never sees the author's account. Open is whether it has to run code. A reviewer that runs code runs the author's
tests, and those tests can write files.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| Where the verdict of a cell comes from | A file in the workspace | The tests under review can write it |
| | The cell's output | So can they |
| | **The model's last message, as the gateway saw it** | Chosen, and only if the gateway saw one unbroken conversation |
| What a finding names | The test's full id, typed by the model | Ids of nested Node tests are long and would be mistyped |
| | **The short name from the pack; a file and a line for a build** | Chosen. The program knows which test it is |
| What is asked | "Does the clause require exactly this result?" | A right test about something the clause leaves to today's behaviour would be blocked |
| | **"Would a correct implementation of the clause, which leaves everything else as it is today, pass this test?"** | Chosen |

## Decision

1. **Reading form**: one call with the pack and a fixed output schema, no tools, at most 16,000 tokens out, through P17's own gateway session.
2. **Running form**: Claude Code in a cell with the same pack, the base tree with the change applied, and P2's test commands. It may write
   scratch code. No network but the gateway, no secret, at most 15 minutes, 60 turns and $1. The workspace is thrown away.
3. The answer is one JSON object: `verdict` is `block` or `no_objection`; `findings` each have a place, a clause, a reason (`contradicts`,
   `cannot_happen`, `not_required`, `clause_unclear`; for a build also `not_asked_for`) and one line of text. A block needs a finding. Any
   other value, `approve` included, breaks the schema.
4. An answer that breaks the schema, a cell that ran out of time or money, and a conversation the gateway did not see whole are run once more. After
   the second the review has **failed**. It is counted apart and is neither a block nor a pass. A review that never got an answer because the
   provider or the cap stopped it is not a result, and runs again.
5. For the running form each call must go on from the call before it: the request holds the results of every tool the last answer asked for. Two last
   messages, or a call from outside the conversation, make the review fail. The tools that start other sessions are taken away for that reason.
6. The prompt tells the reviewer that tests can be right and that a block needs a reason. It asks it to check for each test that the input can
   occur, that the expected value is what the code does today where the clause is silent, and that lengths and boundaries were counted. It
   does not say how many are wrong.

## Consequences

- Code in the reviewer's cell runs as the same user as the agent. A test that stopped the agent and took over its conversation is not ruled out by point 5.
  It would have to be made for this, and the design should give a running reviewer a channel its code cannot reach.

## Re-evaluate when

- A review fails on point 5 without an attack.
