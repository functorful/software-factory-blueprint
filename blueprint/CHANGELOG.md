# Changes

## 1.0.0-rc.2, 30 December 2026

The results of prototype P17 are in.

- Every change to protected tests is reviewed by a reviewer agent that can run code in a throwaway cell.
- At risk level R1 or below, a cheaper model that passes calibration may review test changes. Everything else stays on the strongest model.
- The verdict is a tool call in an enforced schema. No verdict never passes, and an unclear clause goes to the operator.
- Code that the reviewer agent runs must be kept away from its session. Designed, not tested.
- A fixed calibration set replaces defects seeded among real reviews.
- G60 is measured. G101 and G102 are new, and so is prototype P27, reviews of builds. Attack paths B4 and B7 move from “design only” to “partly tested”.

Open until prototype P22 reports: as below.

## 1.0.0-rc.1, 29 December 2026

The first complete version, for maturity level 1.

- Eleven design chapters, a build guide, the list of guesses, the evidence, and draft schemas for specs, plans, tasks and agents.
- Open until prototype P17 reports: the reviewer agent session on changes to protected tests, its limits, and what the reviewer agent is given.
- Open until prototype P22 reports: the spec chat, the critic agent, the independent reader agents, the signing page and the spec format.

Version 1.0.0 follows when both results are in.
