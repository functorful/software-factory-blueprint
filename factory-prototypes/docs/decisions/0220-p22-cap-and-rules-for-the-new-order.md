# 0220 P22: a cap of $65, and how C1 to C5 are read

Date: 2026-12-31
Capability: spec intake; measurement
Slug: `p22-cap-and-rules-for-the-new-order`
Builds on: 0207, 0214, 0217, 0218, 0219

## Status

Adopted for P22. The cap was decided by Miguel on 30 Dec 2026. Written before any paid call of the new order. Changes the caps in 0214.

## Context

P22 has spent $55.38. The brief fixes a rule for each of C1 to C5. Some of them can be read in two ways, and that has to be settled before the results exist.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| C1, "without reaching a limit" | Only the last session counts | A chat that ran out of calls would pass because the follow-up tidied up |
|  | **Neither the chat nor the follow-up ended at a limit** | Chosen, the stricter reading |
| C2 and C5, the share | Mean of the twelve ideas | Not what the 80 % and 74 % were |
|  | **All probes together, as in M1 and M2** | Chosen |
| C4, "first brought out" | Count each time a fact was sent | It counts repeats (0218) |
|  | **Replay the logs in order through form, chat and follow-up; a fact counts once, where it first came out** | Chosen |

## Decision

1. The hard cap is **$65** over everything P22 spends, and the run may start at a projection of **$63** or less. Two calls at a time, so the client stops starting calls at $64.
2. A limit is any end but `finish`: turns or calls used up, cut off or declined twice, or three replies in a row without an operation.
3. C3 is the form's, chat's, critic's and follow-up's cost, without the stand-in and the scorer (0218).
4. The rules are applied to whole counts of probes and not to rounded shares.
5. C4 at two facts for a broad question is a replay. For the chat and the follow-up it is a lower bound, as in 0204.
6. Rows of the held-out ideas are published without answers, questions and reasons (0217).
7. One signed record holds C1 to C5 and the rows they come from, so that each can be computed again from one file.
8. The stand-in's test and the ideas' admission are those of the first run. They are stored under their own hashes, which have not changed.

## Consequences

- With 95 probes, C2 needs 76 for 80 % and 71 for 74 %. C5 allows 4 wrong.

## Re-evaluate when

- The projection after the pilot is over $63. Nothing is raised without a new decision.
