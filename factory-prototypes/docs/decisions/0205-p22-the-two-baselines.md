# 0205 P22: one prompt, and a form of ten questions

Date: 2026-12-29
Capability: measurement; baselines
Slug: `p22-the-two-baselines`
Builds on: 0202, 0204

## Status

Adopted for P22. Written before the code and before any paid call.

## Context

The design rejected one prompt and kept a form as the fallback. Neither was measured.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| The form's questions | Written with the ideas at hand | They would fit the facts |
|  | **Written and committed before the ideas, from the fields and kinds of the schema** | Chosen |
| How a baseline writes a spec | One JSON answer | The schema's rules can't all be given to the provider |
|  | **The chat's own operations, without asking or list** | Chosen, so that all arms write in one way |

## Decision

1. The ten questions are in `form.json` and get their own commit before any idea.
2. The stand-in answers each by the rule of 0204. A question no fact answers gets `I don't mind`.
3. Both baselines run on T3 and get what the chat gets: module, page, accepted clauses, opening message. They write with the draft operations in at most four calls, so that a refused operation can be repaired. They never see the list.

## Consequences

- The form can bring out at most ten facts, and an idea has six to ten.

## Re-evaluate when

- The recomputed numbers at two facts a question turn the result.
