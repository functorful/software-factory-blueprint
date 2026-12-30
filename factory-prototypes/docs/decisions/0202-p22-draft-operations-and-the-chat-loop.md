# 0202 P22: typed draft operations and the chat loop

Date: 2026-12-29
Capability: spec chat
Slug: `p22-draft-operations-and-the-chat-loop`
Builds on: 0125 (tools declared and never run by the model's side), 0201

## Status

Adopted for P22. Written before the code and before any paid call.

## Context

The chat agent is untrusted. It may change the draft only through typed operations that a script applies. Two arms differ in whether the agent
sees the script's list, and two in the model.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| When a chat ends | The agent says so, in every arm | It would hide what the list does as a stop rule |
|  | **With the list: when the script finds nothing missing. Without: when the agent calls `finish`** | Chosen. The script logs its list in every arm after every step, so both effects can be told apart afterwards |
| Critic's questions | Go on in the old conversation | It would have to be kept and paid for again |
|  | **A fresh session with the draft, the person's words so far and the questions** | Chosen: in the design the draft is the memory |

## Decision

1. Operations: set goal, set limits, add, change and remove a clause, remove an accepted clause, add an example, mark a case as not applicable, record a decision, add and close an open question, ask the person, finish. Each returns `ok` or a code. The script stores the turn.
2. At most three questions a turn and 15 turns. A question has its text, at most one recommendation in a field of its own, and optionally a list of cases the person is asked to confirm as not applicable.
3. **The agent never says how a question was answered.** A decision names the question, and the script looks up whether the person answered or accepted a recommendation. The same goes for a confirmed `does not apply`.
4. Once the script has called a draft complete it is closed, and every later operation is refused.
5. A chat also ends at 30 model calls, or when a call is cut off or declined twice. Such a chat is kept and counted as it is.
6. Cache marks go on the system text's end through the last message, two at most, so each call reads what the one before wrote.

## Consequences

- The terminal chat with Miguel runs the same loop. Only the source of the answers differs.

## Re-evaluate when

- The chat gets a cell, or a chat has to be resumed days later.
