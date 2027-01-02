# Software factory blueprint

**Version 1.4.0**, 2 January 2027 · [changes](CHANGELOG.md)

This is a design for a software factory: a system in which coding agents turn signed specs into merged changes, with no person in the routine work. A person says what is wanted and signs it, and a person confirms every change to the factory itself. Scripts decide everything in between.

Three ideas carry the design:

- **Agents are untrusted.** They work in disposable cells without keys and without network, and they only propose. A deterministic control plane decides what is merged, fetched or paid.
- **Nothing from outside reaches an agent directly.** Web pages, packages and tickets are fetched, scanned, stripped and labelled first.
- **Every unit of work has a price and a limit,** measured outside the agent.

The blueprint names capabilities and not products, so you choose the tools. You also choose [how much hardening](design/12-hardening.md) your factory needs, from an open example that anyone can run to one for regulated work. It covers **maturity level 1 (L1)**: the factory runs on the operators’ own machines and shares its setup and state through git. Remote and mixed factories (L2 and L3) are outlined only.

## Where to start

| You want to | Read |
| --- | --- |
| Understand the design | [Chapter 1, architecture](design/01-architecture.md) |
| Decide whether to trust it | [What is still a guess](guesses.md), then the [evidence](evidence/README.md) |
| Build a factory | [Build guide](build-guide.md), with [Part 1 in brief](part-1-in-brief.md) |
| Choose between easy to run and hard to attack | [Chapter 12, hardening](design/12-hardening.md) |
| Attack it | [Chapter 2, threat model](design/02-threat-model.md) |

## How far to trust it

- **Tested in prototypes:** containment of agents, the gates against scripted attacks, forged test results, the confirmation flow, the scheduler, the package path, one end-to-end run with real agents on small tasks, the reviewer agent on small test changes, and the intake of small specs, mostly with a model in the person’s place.
- **Tried once:** an account of its own for the agent that builds the factory, which could not read the keys. By its own strict rule the test did not pass: the agent’s account could list file names in the factory’s home folder, and could take the factory’s ports while it was down, which keeps it from starting. Six tries were inconclusive.
- **Tried on honest changes only:** the check for hidden behaviour. It raised under 10% of them in each of three small libraries. Whether it catches a hostile change is not shown.
- **Designed and never run:** local models inside the factory, the factory in the operator’s own account beside that agent’s, adversary agents, inspection at the gateway, the operations kit, the learning loop, the two upper hardening levels.
- **Trusted by decision:** the operator and their machine. Agents and models are not. At the lowest hardening level an operator may let their own agents into the factory’s account, and accepts that risk. [What that accepts](design/02-threat-model.md#risks-accepted-because-the-machine-is-trusted) is listed.
- **Known holes:** eight attack paths have no working control. Each has [a deadline](build-guide.md#close-each-gap-before-it-can-hurt), and until its test passes the feature that opens it stays off. The most serious is a change that passes every gate and also does something hostile.
- **Started:** a first factory build has made the decisions of Part 1 and has [corrected this text](evidence/README.md#what-the-first-factory-build-showed). Nobody has built a whole factory from it.

Since version 1.0.0 the design for L1 is complete, and the prototype results it waited for are in. It does not mean proven: [what is still a guess](guesses.md) is part of this version.

## Who is who

Four kinds of actor appear in every chapter. When a text says that something is reviewed, planned, attacked or judged, the name of the role says who does it.

| Kind | Who | Trust | How the text names them |
| --- | --- | --- | --- |
| **People** | The **operator**, who runs a factory: signs specs, confirms changes to the factory, answers questions. The **customer**, who receives the product and may operate it. Contributors to outside packages and pages | Operators are trusted with their own machine. Outsiders are not | By these names, or “a person”. An operator is never an agent |
| **Agents** | Every role that does the thinking work: spec chat, critic, independent reader, planner, scout, builder (also called worker or code writer), test writer, reviewer, spec conformance, adversary, blind rehearsal, remediation planner, improvement analyst | Untrusted. They propose, or block, and never approve | With the word “agent”: “the reviewer agent”. Tables of agent roles say so in the heading instead |
| **Models without tools** | The quarantined reader model, the injection classifier, the intent monitor | Untrusted, like agents. Their output is a fixed form that a script checks | As “model”, or by these names |
| **Scripts** | The control plane: scheduler, router, context assembler, gate runner, brokers, gateways, integrator, delivery controller, evidence ledger, budget meter. Also the routines | Trusted, and no model decides in them. Routines may only write notes | By component name, never with “agent”. The agent adapter is a script too, in spite of its name |

So the reviewer that looks for wrong tests is an agent, and the operator who signs a spec is a person. No person reviews code in the routine work.

## Contents

| Chapter | About |
| --- | --- |
| [1. Architecture](design/01-architecture.md) | Zones, components, the life of a change |
| [2. Threat model](design/02-threat-model.md) | Labels on content, 58 attack paths and what answers each |
| [3. L1 setup and agent contract](design/03-setup-and-agent-contract.md) | What runs where, who holds which key, how an agent is admitted |
| [4. Spec intake and planning](design/04-intake-and-planning.md) | From an idea to signed specs, tasks, risk levels and budgets |
| [5. Gates and self-improvement](design/05-gates-and-learning.md) | What a change must pass, and how the factory changes itself |
| [6. Remote resource pipeline](design/06-remote-resources.md) | Web content, packages and documentation |
| [7. Egress gateway](design/07-egress-gateway.md) | Reading what agents send and are about to do |
| [8. Cost model](design/08-cost-model.md) | Meters, model tiers, budgets, runaway detection |
| [9. Operations kit](design/09-operations-kit.md) | Shipping and operating, by the factory or by the customer |
| [10. Testing the factory](design/10-testing-the-factory.md) | Attacks, honest work, golden tasks |
| [11. Evaluation procedure](design/11-evaluation-procedure.md) | Choosing tools, platforms, vendors and agents |
| [12. Hardening and ease of use](design/12-hardening.md) | Thirteen choices, four levels, five ready-made profiles |

Beside the chapters: [schemas](schemas/README.md) for specs, plans, tasks, agents, evidence and hardening profiles, and a [script](tools/golden-set-power.py) that shows how many golden tasks are enough.

## Ids in the text

| Id | Means | Defined in |
| --- | --- | --- |
| Z0 to Z4 | Zones, from trusted policy to the outside world | [1](design/01-architecture.md) |
| D1 to D7 | Scope decisions | [1](design/01-architecture.md) |
| L1 to L3 | Maturity levels: local, mixed, remote | [1](design/01-architecture.md) |
| H1 to H4 | Hardening levels: open, guarded, strict, assured | [12](design/12-hardening.md) |
| A letter and a number such as B5 or K1 | Attack paths | [2](design/02-threat-model.md) |
| SR1 to SR8 | Requirements for keeping records apart | [3](design/03-setup-and-agent-contract.md) |
| R0 to R3 | Risk levels of a task | [4](design/04-intake-and-planning.md) |
| G0 to G7 | Gate layers | [5](design/05-gates-and-learning.md) |
| “guess G10” and other G numbers in the register | A value in the register of guesses and measurements | [Guesses](guesses.md), [measurements](evidence/measurements.md) |
| GA1 to GA13 | Attacks on the gates | [5](design/05-gates-and-learning.md) |
| T0 to T3 | Model tiers, from no model to the best | [8](design/08-cost-model.md) |
| I1 to I11, S0 to S3 | Gateway checks and severities | [7](design/07-egress-gateway.md) |
| K0 to K5 | Rehearsal levels of the operations kit | [9](design/09-operations-kit.md) |
| V1 to V10, I1 to I4, A0 to A3 | Evaluation gates, isolation classes, assurance levels | [11](design/11-evaluation-procedure.md) |
| P1 to P28, E1 to E4 | Prototypes | [Catalogue](evidence/README.md#prototype-catalogue) |

Some letters repeat between chapters, so read a short id in the sense of its own chapter.

## How it changes

- **A result replaces a guess.** The value moves from the guesses to the measurements, with its conditions, and the chapters that used it are corrected in the same change.
- **Versions.** A change that breaks a schema, a requirement or a rule that a factory relies on raises the first number. New mechanisms raise the second. Corrections and new measurements raise the third.
- **Your factory is not a fork.** Note the version you built from, and keep your own decision records and measurements in your factory’s setup.

The starting point was *Building the Agentic Software Factory* (Merced and Stemmildt, 2026). Most chapters say where they depart from it and why. The licence is the [Unlicense](../LICENSE).
