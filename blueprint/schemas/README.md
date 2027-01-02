# Schemas

Draft JSON Schemas (2020-12) for the files that pass between a person, the agents and the control plane, and for the records the control plane keeps. Every example is fictional and validates against its schema.

| Folder | File | Used in |
| --- | --- | --- |
| `intake/` | `spec`: what a person signs. `plan`: what the planner agent proposes and a script completes. `task`: what the scheduler, a script, issues | [Chapter 4](../design/04-intake-and-planning.md) |
| `evidence/` | `ledger-entry` and `ledger-head`: one line of the evidence ledger, and the signed note that names the last one. `run-manifest`: what ran and under which conditions | [Chapter 8](../design/08-cost-model.md#cost-meters), [chapter 11](../design/11-evaluation-procedure.md#the-run-manifest) |
| `hardening/` | `profile`: the thirteen hardening choices of a factory. Five ready-made profiles, to copy | [Chapter 12](../design/12-hardening.md) |
| `agent-contract/` | `adapter-declaration`: what the factory must know about a coding agent. `builder-report`: what a builder agent returns | [Chapter 3](../design/03-setup-and-agent-contract.md) |

**Hashes.** A hash in the examples is the SHA-256 of the file’s compact JSON: keys sorted, no spaces, UTF-8. In Python: `json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)`. The indentation of the files here is only for reading.

**The evidence formats** are signed with the machine’s evidence key. The `hash` of a ledger entry is taken over the entry without that field. The `hash` in a ledger head or in a manifest’s `ledger_head` is that of the last entry, copied. **A signature** covers the file without its `signature` field: take the hash of that, as above, and sign its 64 lower-case hexadecimal characters as ASCII, for the purpose named in the signature. A script checks what the schemas cannot, for example that a run ended after it started. No factory has used them yet. The short evidence record of a merge has no schema here; [chapter 3](../design/03-setup-and-agent-contract.md#several-operators-one-setup) lists what it holds.

**The hardening profile** is checked by the schema for its form and its [dependencies](../design/12-hardening.md#which-choices-depend-on-each-other). A script checks the rest: that each choice weaker than the stated level is listed as an exception, that no exception has passed its date unseen, that two operators are listed where two must sign, and that B10 is closed where the factory signs releases itself. The [level table](../design/12-hardening.md#the-choices) is what it compares with. No factory has used this format yet.

**These are drafts.** A schema cannot express every rule, so a script checks the rest: that ids exist, that every clause has tasks, and that task order has no loop. P2 used the task format with real agents. The script also checks the origins: that a quote is in the transcript, that `answered` points to a recorded decision, that every kind of case has an example or is ruled out, and that an example of a failure proposed by the agent has an answered question behind it. The spec and plan formats are in their second draft, changed after P22, and no run has used that draft yet. The spec has since gained `capabilities`, after P24, which makes it a third draft. For that field the script checks that the component is in the spec, that the clause is in it and not being removed, and that a file lies in its component. `example-spec-new-ability.json` shows the field.
