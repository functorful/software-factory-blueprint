# Schemas

Draft JSON Schemas (2020-12) for the files that pass between a person, the agents and the control plane. Every example is fictional and validates against its schema.

| Folder | File | Used in |
| --- | --- | --- |
| `intake/` | `spec`: what a person signs. `plan`: what the planner agent proposes and a script completes. `task`: what the scheduler, a script, issues | [Chapter 4](../design/04-intake-and-planning.md) |
| `agent-contract/` | `adapter-declaration`: what the factory must know about a coding agent. `builder-report`: what a builder agent returns | [Chapter 3](../design/03-setup-and-agent-contract.md) |

**Hashes.** A hash in the examples is the SHA-256 of the file’s compact JSON: keys sorted, no spaces, UTF-8. In Python: `json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)`. The indentation of the files here is only for reading.

**These are drafts.** A schema cannot express every rule, so a script checks the rest: that ids exist, that every clause has tasks, and that task order has no loop. P2 used the task format with real agents. The script also checks the origins: that a quote is in the transcript, that `answered` points to a recorded decision, that every kind of case has an example or is ruled out, and that an example of a failure proposed by the agent has an answered question behind it. The spec and plan formats are in their second draft, changed after P22, and no run has used this draft yet.
