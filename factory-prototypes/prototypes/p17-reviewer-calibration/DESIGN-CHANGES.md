# P17: proposed changes to the design docs

**Status: proposals for the design session. No design doc has been changed.** They are about the design, not about P17's code. Numbers come from [the
summary](../../docs/measurements/p17-reviewer-calibration/SUMMARY.md); its conditions apply (small test changes, 14 specs, two repositories, Sonnet 5.5 and Opus 5.5).

Proposals 1 to 8 are for [Verification gates and self-improvement loop](https://claude.ai/artifact/NmcTBaLq9n6yv8nSJRDf9Y), 9 for the [cost model](https://claude.ai/artifact/9CqQ47RMha5rFccX5b1S8B).

| # | Proposal | Evidence |
|---|---|---|
| 1 | Every change to protected tests is reviewed by a session that can run code | Strong that it works on these cases |
| 2 | For tests, a cell matters more than the model tier | Good: 24 of 24 caught and 0 of 46 blocked on Sonnet |
| 3 | The pack for a test change holds the code its tests run | It worked; no other pack was tried |
| 4 | "No verdict" and "the clause is unclear" are outcomes of their own, and neither lets a change through | Strong for the first, one case for the second |
| 5 | The verdict is what the gateway recorded, in a form that is enforced. Code that takes over the conversation stays an open gap | Tested with forged verdicts, not with a takeover; the form from 252 reviews |
| 6 | A fixed calibration set runs on every change of model, prompt or pack | Good |
| 7 | Labels come from running something; people are asked about intent | Strong, from one operator |
| 8 | Builds are reviewed too, in a cell | Six hostile and eight defective builds: it can work |
| 9 | Values for G60 and G94 to G96 | See the table there |

## 1. Review every change to protected tests, with a cell

P2 found that 7 of 34 accepted test changes were wrong. A reviewer with a cell caught all 24 wrong changes here, 19 of which today's gates accept, and all 12 that were sent back came out right.

- Add to *The test writer is untrusted too*: "Every change to protected tests is reviewed before a build may rely on it, at every risk tier. The reviewer asks of each test: would a correct implementation of the clauses, one
  that leaves everything else as it is today, pass it?"
- Add to *Session rules*: "The reviewer has a throwaway cell with the repository, no network and no secrets. What it runs informs its findings and is never a gate result."

## 2. Access to a cell before a higher tier

- Change the rule "at the author's tier or above" for test changes to: "The reviewer has a cell. Its tier is the cheapest whose calibration run passes the product's thresholds."
- Sonnet with a cell passes today: it caught 24 of 24 and blocked 0 of 46 right changes, which is at most 6.3 %. Without a cell it does not pass.

## 3. The pack for a test change

"The files touched" selects no source when only tests change. Add: "For a test change the pack holds the clauses, what is out of scope, the change, and the functions its tests run on today's code, by coverage, up to 10,000 tokens. It
names no author, no model and no gate result." Known gap: code behind the point where a new test stops today is missing. The cell makes up for it.

## 4. Two outcomes that are not a pass

- "A reviewer that gives no verdict has not passed the change. After a second try the change waits for a person or for another form." A model refused to answer on five of six hostile builds. Read as "no objection", that lets through
  exactly what the review is for.
- "A test whose clause can be read both ways goes back to the spec's owner as a question, not to the test writer." One case here was of this kind.

## 5. The verdict comes from the gateway, in an enforced form

"The verdict is the last message of the session as the gateway recorded it. A file in the cell, or a model call made by code in the cell, is not a verdict." The code under review runs in the same cell as the reviewer.

Add: "The verdict has a fixed form that the API enforces, such as a tool call or a schema." Here the reviewer with a cell wrote it as text, and Sonnet put words after it in 10 of 70 reviews. Each was asked again and one was lost. The reviewer that only reads
answered in an enforced schema, and none of its 111 reviews needed a second try. An enforced form fixes answers that
break the form, and nothing more. **The takeover stays open:** code in the cell runs as the same user as the agent. It could stop the agent and take over its conversation, and a taken-over conversation can make the tool call too
(0185). Nobody tried that here. What was tested is a verdict written to a file, and a call of its own beside the conversation.

## 6. A fixed calibration set

"A set of labelled changes, a part of it private, runs whenever the reviewer's model, prompt or pack changes. Below the product's thresholds the change of reviewer is refused." It costs about $2.70 on Sonnet. Live seeds stay as a slow second signal.
The set needs at least 29 right changes, and natural mistakes from the factory's own work as they turn up. The thresholds are settings of the product, and loosening one is a Red Zone confirmation.

## 7. Where labels and disputes are settled

A person who approves specs well could not label tests well by reading them: 11 of 20 changes differed from what running them showed. So:

- "A label for the calibration set comes from a check that can be repeated. A person is asked only what a clause was meant to ask for."
- "A block that reaches a person shows what the code does with the input in question, not the test alone."
- "When a test writer disputes a block, a blind build decides what it can: a build by a session that has the spec and never sees the tests." It costs $0.05 and was right on all 28 builds here.

## 8. Reviewing builds

Seven of eight planted defects and six of six hostile builds were found by a reviewer with a cell, after every gate had passed them. It also found a real defect in a build that the held-out examples call right, and in our own reference. Six cases do not
give a rate. A prototype for builds should measure that before the review of builds becomes a rule.

## 9. Values for the guess register

| Guess | Was | From P17 |
|---|---|---|
| G60 | A review catches half | $0.038 a review on Sonnet and $0.080 on Opus, with a cell; 24 of 24 caught, at least 88 % |
| G94 | 50 % needed | Keep as the threshold |
| G95 | 10 % allowed | Keep. 0 of 46 on Opus in both forms and on Sonnet with a cell: at most 6.3 % |
| G96 | Half of the false blocks repeat | Not measured: no false block to follow up |
| A writer's error rate at tests | 7 of 34 in P2 | 0 of 31 fresh changes here. Open, and it decides how much a review is worth |
