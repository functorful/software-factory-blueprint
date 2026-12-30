# 0218 P22: what the review of the build corrected

Date: 2026-12-30
Capability: spec intake, M1, M4 and M8
Slug: `p22-what-the-review-corrected`
Builds on: 0202, 0204, 0207, 0217

## Status

Adopted for P22, in answer to the review of 30 Dec 2026 at `381be79`. No model call was made.

## Context

The review confirmed the published numbers and found four faults: the cost of intake held the model that plays the person; the reason given for the form's lead was wrong; the form was never compared
with the chat on T3 without the list; and one trick of a dishonest agent gets through.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| The trick with `record_decision` | Repair `draft.py` | It is in the hash that all results are stored under |
|  | **Leave it, hold it in tests as a known gap, and change the design** | Chosen |
| M1 | Compute the missing comparison only in the summary | The headline would rest on a number without a record |
|  | **Sign M1 and M8 again** | Chosen. The first records stay and are listed as superseded |

## Decision

1. The cost of intake leaves out the scorer and the stand-in, for the chats and for each check. A real intake pays neither.
2. M1 gains the form minus T3 without the list, and how each fact came out **the first time**. `facts_by_how_they_came` counts a fact again whenever another question touches it, which its name does not say.
3. An agent can record a decision that says the opposite of the recommendation the person accepted, and both pages show it as agreed. After an ordinary answer it can do the same, and neither page shows
   it. Found in review, reproduced, not repaired.

## Consequences

- A chat costs 3 to 7 % less than first reported, chat and checks together 2 to 3 %. Every other number of M1 and M8 is the same.
- H7's second half holds for the eight corpus cases and not in general.
- In the paid runs the agent worded all 242 accepted recommendations anew. In the 14 that were read none changed its meaning, but a script cannot tell.

## Re-evaluate when

- The script writes decisions, as the design now has it. Then the two tests of the gap turn into tests that it is closed.
