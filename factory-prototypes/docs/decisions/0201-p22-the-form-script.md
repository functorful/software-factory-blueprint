# 0201 P22: the form script, and one field the schema lacks

Date: 2026-12-29
Capability: spec intake, check 1
Slug: `p22-the-form-script`
Builds on: 0003 (standard library only), 0091 (canonical encoding), the intake design

## Status

Adopted for P22. Written before the code and before any paid call.

## Context

The design lets a script say when a spec is complete. The draft schema accepts a clause with one normal example, a quote that is just `yes`, and
a sentence without SHALL. A script can see an empty field and can't see a missing requirement, and P22 measures how much that matters.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| How the schema is checked | The `jsonschema` package | A dependency in the control plane, against 0003 |
|  | **A small validator for the keywords the schema uses** | Chosen. It refuses a schema with a keyword it does not know, and was compared once with `jsonschema` |
| A case nobody thought of | Only an example counts | Every clause would need five examples |
|  | **An example, or a recorded "does not apply" with a reason and the turn in which the person confirmed it** | Chosen |
| The quote `yes` | A minimum length | `30 seconds` is a good quote and short |
|  | **A quote needs a word that is not mere agreement** | Chosen. An agreement makes a clause proposed and accepted, never said |

## Decision

1. The schemas are copied from commit `d085074` of pull request 10 into the prototype. The copy adds one field to a clause: `not_applicable`, a list of `case`, `reason` and, once confirmed, `confirmed` (the turn).
2. The script returns codes, each with a place. One list serves two uses: a spec with any code is refused, and in the arms with the list the chat agent sees it.
3. Beyond the schema it checks: one SHALL and an EARS opening; vague words; unique ids of clauses and examples; every one of boundary, invalid, failure and abuse covered or confirmed as not applicable; no open question that blocks a clause; quotes; hashes and ids of accepted clauses; no invisible or direction-changing characters.
4. A quote must be in the person's own typed words of the turn it names: not in the agent's words, not in text the person pasted.
5. What the agent can't set: schema, id, product, priority, version, size and budget. A script fills them. Size comes from the number of clauses.

## Consequences

- `complete` means that this list is empty and nothing more. H3 measures what it is worth.
- Four kinds of case per clause make the list long on purpose. How many questions that costs is in M8.

## Re-evaluate when

- H3 fails, or the schema of the blueprint gets a field of its own for this.
