# 0219 P22: the new order as one path

Date: 2026-12-31
Capability: spec chat
Slug: `p22-the-new-order-as-one-path`
Builds on: 0202, 0204, 0205, 0206, 0218

## Status

Adopted for P22. Written before the code and before any paid call. The brief is `docs/briefs/p22-combined-order.md`.

## Context

The design now starts with the form, lets a T2 agent ask what is still open, checks at the end and adds one critic round. No such path ever ran. The modules of the first run are in the hash its results are stored under, so they may not change.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| Where the path lives | A new mode in `chat.py` and `draft.py` | It would throw away the stored results |
|  | **A module of its own, `combined.py`, that uses the frozen ones and replaces what the four rules change** | Chosen. Its hash covers the frozen files and itself |
| The form's answers | Take those stored for the arm `form` | The path would not have run as a whole |
|  | **Ask the stand-in again** | Chosen |
| When the agent sees the list | After every reply once `finish` was refused | It is a guide again from then on |
|  | **Only as the answer to a `finish` that was too early** | Chosen |
| An answer longer than a decision may be (300 characters) | Refuse it | The agent could do nothing about it, and the spec would lose a decision |
|  | **Cut the copy and end it with `…`** | Chosen. The whole answer is in the transcript under the question's id |

## Decision

1. The prompt is P22's, with only the sentences replaced that the four rules contradict. The code names each replaced sentence and fails if it is no longer there.
2. `ask` has a text and nothing else. `record_decision` has the question's id and nothing else. Another field is refused.
3. The script copies the person's answer. A plain "yes" is an answer here, because no question carries a recommendation. "I don't mind" is none: the agent chooses and marks the clause `proposed`.
4. A mark `does not apply` needs no confirmation. The output lists every mark as an assumption of the agent.
5. The agent ends a session with `finish`. If something is missing it gets the list, and the call counts.
6. The critic reads the draft as step 2 left it, also when step 2 ended at a limit. If the critic asks nothing, or gives up twice, there is no follow-up and the spec and its scores stay as they are.
7. The follow-up is a new session, as in 0202, at most 4 turns and 10 calls.

## Consequences

- Several things differ from every stored arm at once: the form, the model with the list at the end, no confirmations, no recommendations. A difference cannot be put down to one of them.
- `confirm` also brought out facts (0218: 4 of 52 with T2 and the list, counted the first time). That way is gone.

## Re-evaluate when

- C1 fails because drafts reach a limit after a refused `finish`.
