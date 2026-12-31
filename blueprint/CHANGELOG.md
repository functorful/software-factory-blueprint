# Changes

## 1.0.0, 31 December 2026

The results of prototype P22 are in, and with them the first version for maturity level 1 is complete.

- Intake starts with ten fixed questions. The chat agent then asks only what they leave open.
- The chat agent no longer works from a list of missing items. A script checks when the agent is done, and the draft is then “well-formed”, not “complete”.
- A script records every question of the chat with the person’s own answer.
- The person is never asked whether a case “does not apply”. What happens on a failure is asked, unless the agent rules the case out and says so on the signing page. No recommendation is given on what the product should do.
- One critic round at every size, a second at R3 or for anything irreversible. Reader agents for M and L or R2 and R3.
- The spec chat uses the strongest available model at every size. P22 measured the new order with a mid tier model, so the stronger model in this order is not measured.
- The signing page starts with examples, and each clause the person did not ask for gets its own yes or no.
- **Schemas, second draft:** an origin on every example, `not_applicable`, `answered` and `observed` as origins, a turn on every decision, `keeps` for a refactor, `after` for order between specs, and a fix may add a clause. Specs of the first draft do not validate.
- G50 is measured in part and G97 to G100 are measured, G100 on one person. G103 to G105 are new. Attack path S5 moves from “design only” to “partly tested”.

## 1.0.0-rc.2, 30 December 2026

The results of prototype P17 are in.

- Every change to protected tests is reviewed by a reviewer agent that can run code in a throwaway cell.
- The reviewer agent stays on the strongest available model for every review.
- The verdict is a tool call in an enforced schema. No verdict never passes, and an unclear clause goes to the operator.
- Code that the reviewer agent runs must be kept away from its session. Designed, not tested.
- A fixed calibration set replaces defects seeded among real reviews.
- G60 is measured. G101 and G102 are new, and so is prototype P27, reviews of builds. Attack paths B4 and B7 move from “design only” to “partly tested”.

Still open in this version: the results of prototype P22.

## 1.0.0-rc.1, 29 December 2026

The first complete version, for maturity level 1.

- Eleven design chapters, a build guide, the list of guesses, the evidence, and draft schemas for specs, plans, tasks and agents.
- Open until prototype P17 reports: the reviewer agent session on changes to protected tests, its limits, and what the reviewer agent is given.
- Open until prototype P22 reports: the spec chat, the critic agent, the independent reader agents, the signing page and the spec format.
