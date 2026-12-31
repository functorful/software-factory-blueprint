# 0212 P22: what the first pilot found

Date: 2026-12-29
Capability: spec intake; measurement
Slug: `p22-what-the-first-pilot-found`
Builds on: 0202, 0204, 0208, 0211

## Status

Adopted for P22. Written after the first pilot, which stopped at its cap: $8.09 of $9, with 23 of its 30 units done. Changes 0202 point 5.

## Context

- All twelve ideas were admitted. Every full spec gave 100 % of the probes, every opening message 0 %.
- In the designed arm, `title-tidy` used all 30 calls. For the last 23 the only item on the list was a character that does not show, inside a recorded decision. The question held an emoji made of several parts, and **the script copies the question into the decision, so no operation could repair it**. The three checks on that draft had the same item from start to end.
- In 19 of those calls the agent used no operation, and the script kept showing the list.
- Whole, this pilot would have cost about $8.40. The brief guessed $6.40. A follow-up after a check costs about as much as a chat, which the guess did not see.

## Options considered

| Question | Option | Why, or why not |
|---|---|---|
| The copied question | Let the form pass such characters in decisions | The signing page would show text that hides something |
|  | Refuse the question when it is asked | A person may well be asked about an emoji |
|  | **Write the character out as `\u{200D}` in the copy** | Chosen: the page shows it, and nothing is lost |
| An agent that does nothing | Go on to 30 calls | Pays for a list nobody can shorten |
|  | **End after three replies in a row without an operation** | Chosen, with an end of its own, `stuck` |
| The 23 results | Run all again | About $6 for units the repair cannot have changed |
|  | Keep all | Six stand on the fault |
|  | **Keep what the repair cannot have changed** | Chosen; a script decides from the stored rows |

## Decision

1. What the script copies into a spec is made visible first (`form.visible`).
2. A chat, a baseline or a follow-up also ends after three replies in a row without an operation.
3. `python -m p22.carry` copies stored results to the new store when the repair cannot have changed them. A chat runs again if one of its questions had a refused character, or if it had three idle replies in a row. A check runs again if the chat or a check before it does. Carried rows say where they come from. The old store stays, and its cost still counts.
4. **The stand-in's test stays as it ran.** The code was stricter than 0211 point 5: it also refused a right set of facts at a neighbouring level. That gave Haiku 47 of 60 (78 %), so matching moved to Sonnet. By the recorded rule it is 54 of 60, exactly the limit, and Haiku would have stayed. Sonnet keeps the job, so that every arm meets the same person. Sonnet itself was not tested.
5. No prompt changed.

## Consequences

- Six units run again: three arms and three checks of `title-tidy`. They cost $3.14 the first time.
- **The design needs the same rule:** whatever a script copies into a spec has to pass the script's own checks, or the list holds an item that nobody can clear.
- The repair came after results were seen. It touches the designed arm more than the others, so the report names it.

## Re-evaluate when

- Another chat ends as `stuck`, or its last items are ones no operation can change.
