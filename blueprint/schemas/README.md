# Schemas

Draft JSON Schemas (2020-12) for the files that pass between a person, the agents and the control plane. Every example is fictional and validates against its schema.

| Folder | File | Used in |
| --- | --- | --- |
| `intake/` | `spec`: what a person signs. `plan`: what the planner agent proposes. `task`: what the scheduler, a script, issues | [Chapter 4](../design/04-intake-and-planning.md) |
| `agent-contract/` | `adapter-declaration`: what the factory must know about a coding agent. `builder-report`: what a builder agent returns | [Chapter 3](../design/03-setup-and-agent-contract.md) |

**These are drafts.** A schema cannot express every rule, so a script checks the rest: that ids exist, that every clause has tasks, and that task order has no loop. P2 used the task format with real agents. The spec format has [known weak points](../design/04-intake-and-planning.md#known-weak-points) that prototype P22 measures, so expect changes to it before version 1.0.0.
