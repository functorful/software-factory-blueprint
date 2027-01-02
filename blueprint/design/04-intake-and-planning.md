# 4. Spec intake and planning

A person answers ten fixed questions, an agent turns the answers into a spec and asks what is still open, and the result is a structured file that a script can check. Work starts only after the person signs that exact file. A planner agent then proposes tasks, and deterministic code checks them and sets each task’s risk level and budget.

Four rules carry the design:

- **The chat writes a draft and nothing else.** The chat agent is as untrusted as any other agent. A script decides whether a draft is well-formed, separate agent sessions look for what is unclear, and the person decides whether it is what they want. The agent that wrote it decides none of this.
- **Only a person adds, changes or removes a requirement.** Agents may draft specs, and an operator approves every spec before work starts, fixes and maintenance included.
- **A spec is a change to a lasting product spec.** Each requirement, called a clause, keeps its id for life, so tests, tasks and review findings can all point to it.
- **The planner agent never sets money, model or gates.** It proposes tasks and a rough size. The scheduler prices them from measured history.

Numbers marked (guess) are starting values to measure.

**What is tested.** P22 ran this intake on twelve small ideas, with a small model in the person’s place. Specs held 85% of what that person wanted, all twelve were well-formed, and each cost $0.29. The chat agent ran on the mid tier there. This design puts it on the best tier, and that combination has not been run. A real person was tried on two chats and six signing pages only, and got clearly less out of the chat. P2 ran eight specs written by hand from approval to merge, seven of them with no human step. Specs for larger work, new products and high risk have not been tried. [Known weak points](#known-weak-points) lists what to watch.

## Where this departs from the book

The book gets the main idea right: intent hardens into a spec in conversation with an agent (Ch. 4), and vague intake is where factories fail (Ch. 11). It leaves the checking, the planning and the state to one language model, the Orchestrator, and that is the part this design changes.

| Book | Problem | Blueprint |
| --- | --- | --- |
| The spec is what remains “once no open questions are left” (Ch. 4) | The agent in the chat decides that no questions are left, and models are poor at it. In [ClarifyCodeBench](https://arxiv.org/pdf/2607.00711) the best model scored 0.30 out of 1 on covering the key questions, and most stopped asking too early | Ten fixed questions come first. A script checks the form, and separate sessions look for ambiguity |
| The Orchestrator validates the spec for completeness (Ch. 11) | A model that reads untrusted text decides what may enter | A deterministic check decides. Models can only add questions |
| Schemas such as OpenAPI are the core of a spec (Ch. 4) | They fix the shape of data, as the book says itself, and not the behaviour | Behaviour comes first, as numbered clauses with examples. Interface schemas are attached files that clauses point to |
| The issue tracker holds the spec and the state (Ch. 11) | A ticket can be edited by many people and tools after work starts | The signed file in git is the spec. A ticket can start a chat, and never starts work |
| The person reviews the agent’s step-by-step plan (Ch. 4) | It puts a person in every cycle, and reading long generated plans is a known weak point of these tools | The person reviews the spec only. A script checks the plan |
| The Orchestrator picks the model and handles budgets (Ch. 11) | It spends the money it allocates | The scheduler prices tasks from history |

### Ways to work with a spec

Birgitta Böckeler [names three depths](https://www.martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html) of spec-driven work, and the book works at the first two.

| Option | For | Against | Verdict |
| --- | --- | --- | --- |
| Spec-first: write it, build, then drop it | Least upkeep | Tests lose the clause they trace to, which the gates rely on | Rejected |
| Spec-anchored: keep one product spec and change it by deltas | Tests, findings and later changes share ids. [OpenSpec](https://raw.githubusercontent.com/Fission-AI/OpenSpec/e062b9572be933564ba3899d059377dfa1393e32/docs/concepts.md) works this way | The product spec must stay true | **Chosen.** A script folds each accepted change in, so nobody maintains it by hand |
| Spec-as-source: people edit the spec, code is generated | One artifact | The same spec can produce different code each time, and every build pays for generation | Rejected |

Böckeler also reports the main practical failure: one tool turned a small bug into four user stories with 16 acceptance criteria. So the amount of spec follows the kind and size of the work, and a small fix needs one clause and one failing example.

## From idea to tasks

Three agents take part and none of them decides anything. The control plane checks each result, and one signature by a person turns a draft into work.

```mermaid
flowchart TB
  subgraph H["Person"]
    I["Answers ten questions<br/><i>and what is still open</i>"]
    S["Signs the exact spec<br/><i>and a budget ceiling</i>"]
  end
  subgraph A["Agents, untrusted"]
    C["Spec chat agent<br/><i>writes examples, clauses</i>"]
    R["Critic and reader agents<br/><i>were not in the chat</i>"]
    P["Planner agent<br/><i>proposes tasks and order</i>"]
  end
  subgraph K["Control plane, no model"]
    F["Form check<br/><i>when the agent is done</i>"]
    G["Signing page<br/><i>a yes or no per proposal</i>"]
    V["Plan checks<br/><i>refuses at most three times</i>"]
    T["Tasks ready to run<br/><i>each with risk and budget</i>"]
  end
  I --> C --> F
  F -->|missing items| C
  F -->|well-formed| R
  R -->|new questions| C
  R -->|questions answered| G
  G --> S --> P --> V --> T
```

With a small fix most of this falls away: most of the ten questions are skipped, and what remains is one clause, one failing example, one critic round, the signature and a plan written by a script.

## The spec chat

The chat turns what a person wants into a draft. Fixed questions do most of the asking, and the agent adds only what they leave open. At L1 it is one factory command on the operator’s machine.

### How it runs

1. **Ten questions.** The person answers a fixed page, and may skip any question. A ticket or an incident report can be the starting text.
2. **Ground it.** The agent reads the answers, the product spec and a map of the code from a code scout agent, and shows which existing clauses the idea touches. This catches “we already have that” and “this contradicts BILLING-7” early.
3. **Ask what is still open.** The agent asks about concrete cases with inputs and results, and writes the rule from the answers. It may find nothing to ask: in P22 that happened for four of twelve ideas.
4. **Check.** When the agent says it is done, a script checks the form and returns what is missing. The agent works through that list, and the draft is then **well-formed**. The word is chosen with care: it does not mean complete.
5. **Critic round.** A critic agent that was not in the chat asks its questions. The chat agent settles them, and asks the person where only the person can know.
6. **Sign.** The person reads the [signing page](#signing).

The ten questions are part of the factory’s setup, so a factory can change them:

1. What is wrong today, what should be true afterwards, and for whom?
2. What should happen in the usual case? Give an example with the exact result.
3. What should happen at the limits: the smallest, the largest, the first, the last, or nothing at all?
4. What should happen when the input is wrong or missing?
5. What should happen when something this depends on fails?
6. How could someone misuse this, and what should happen then?
7. What should happen when nobody sets or uses the new behaviour?
8. How should this work together with what the product already does?
9. What should stay as it is, or is not part of this?
10. Does anything here delete something, or can anything not be undone?

They cost almost nothing. In P22 they first brought out 54 of the 95 things the person wanted, and the chat and the critic’s follow-up 14 more.

### Rules for questions

- **Ask only what changes the spec.** Each question names the clause, example or limit that its answer would change.
- **Ask about a situation, never about the form.** “Does the failure case apply to TEXT-4?” is not a question a person can answer. In both chats with a real person such questions were the main complaint, and one of them led the agent to make up seven examples. So the agent asks what should happen in a concrete case. What it rules out by itself is listed on the signing page as its assumption.
- **Show two results, and recommend neither,** when the answer changes what the product does. The easy answer to a recommendation is yes. The person may answer “you choose”, and what follows from it stays marked as proposed.
- **What happens on a failure is asked, unless the agent rules the case out (guess).** A case it rules out appears on the signing page as its assumption, with the reason. An example of a failure that the agent made up keeps the draft from being well-formed until the script finds an answered question about it. “You choose” is an answer.
- **“I don’t understand” leaves the item open.** It never counts as a yes.
- **At most three questions at a time (guess).** More questions do not mean better ones. In [Ambig-SWE](https://arxiv.org/html/2502.13069v3), one strong model asked about four questions per task and another about six, for similar results.
- **The agent does not see the list of missing items while it asks.** It gets the list only when it says it is done. With the list in view, chats in P22 ended sooner and recovered no more.

### Who records what

**A script writes the decisions, not the agent.** Every question of the chat goes into the spec with the person’s own answer, whole, copied from the transcript. The agent does not have to ask for it, and cannot word it. In P22 an agent that wrote decisions itself could record the opposite of what the person had accepted, and the signing page showed it as agreed. When recording was left to the agent, it recorded nothing in twelve specs.

### How it is contained

- **The chat agent runs in a cell like any other.** It has a read-only copy of the repository, no network, and no key. Questions about the outside world go to web scout agents through the resource broker, in at most 300 characters and without spec text or code.
- **It edits the draft only through typed operations** such as “add clause” or “add example”. The control plane applies them to the draft.
- **The draft is the memory.** When the context fills up, a fresh session continues from the draft and the recorded questions and answers, not from the old conversation. The script keeps the list of missing items to itself until the agent says it is done. A chat can stop on Monday and resume on Thursday.
- **The transcript stays on the operator’s machine.** Planner, builder and reviewer agents never see it, which saves tokens and keeps pasted text away from them. The ledger stores its hash.
- **Pasted text is labelled as untrusted**, and so is every clause that came from it.

Its cost is metered to an intake budget, since no spec budget exists yet.

### How much intake a spec gets

The amount follows size and risk, because intake can cost more than the build. P2 built four small specs of this kind for $0.09 to $0.21 each.

| Size and risk | Chat agent | Critic rounds | Reader agents | Price of a spec |
| --- | --- | --- | --- | --- |
| XS and S, at R0 or R1 and reversible | Best tier | 1 | None | About $0.80 (guess) |
| M and L, or R2 | Best tier | 1 | Three | At most about $1.00 (guess) |
| R3, or anything irreversible | Best tier | 2 | Three | At most about $1.45 (guess) |

**The chat agent and the critic agent use the best tier at every size.** A wrong spec costs far more than the difference in price, which is well under a dollar per spec. All three prices are added up from parts, and no row was ever run as a whole. The chat agent also repairs the spec after the critic round, so its share of a spec is most of the price.

What P22 ran is the first row with the chat agent on the mid tier: $0.29 a spec, on twelve specs of 5 to 13 clauses, about nine on average. By the sizes in use most of those are nearer to M than to S, so the reader agents for M are caution and not a measured need. In plain chats, without the ten questions, the best tier recovered 4 points more than the mid tier (−3 to 12), at about three times the price. So the better model is a choice for quality, not a measured gain.

### Alternatives considered

| Option | For | Against | Verdict |
| --- | --- | --- | --- |
| Ten fixed questions, then a chat | Recovered 85% with one critic round and the chat on the mid tier, and every spec was finished | Needs the person’s time | **Chosen**, with the chat on the best tier |
| The ten questions alone, and an agent that writes | Recovered 84% before any check | Five of twelve specs stopped at a limit, unfinished. $0.42 a spec, with the best tier writing | Kept as the first step |
| Ten questions, then a chat, with the chat on the mid tier for small specs | The only version that was run as a whole. Saves about $0.50 a spec | The saving is too small to matter beside a wrong spec | Rejected |
| A chat alone | Can ask about what no form foresees | Recovered 74% to 81%, with more questions | Replaced |
| One prompt in, full spec out | Fast | Recovered 63%, with 18% wrong. The person reviews a long text full of silent choices | Rejected for new behaviour |
| Several agents debate, then ask the person | More angles | Several times the cost, and it finds ambiguity no better than independent reader agents do (guess) | Rejected |

“Recovered” is the share of what the person wanted that another agent could read from the finished spec. The first two rows cannot be told apart by that share. What the chat adds is that specs get finished.

## What a spec is

A spec is one JSON file that lists changes to a product’s clauses, plus the limits the work must stay inside. People read a rendered page, never the JSON. The file uses the same single byte encoding as confirmation requests, so its hash means one thing. In the draft schemas that encoding is JSON with sorted keys and no spaces, hashed with SHA-256.

A [draft JSON Schema](../schemas/intake/) exists for the spec, the plan and the task, with one worked example of each. The examples pass. Of 24 deliberately broken specs and plans, the first draft of the schemas and a short script refused all 24. The second draft adds what P22 showed to be missing, and only its examples have been checked. The spec is now in a third draft, with the field for [new abilities](#new-abilities).

### The clause

A clause is one sentence of required behaviour with examples. It is the unit that tests trace to, that a planner agent assigns and that a reviewer agent cites.

| Field | Holds | Rule |
| --- | --- | --- |
| `id` | `TEXT-4` | Never reused, and kept for life |
| `op` | add, change, remove or restore | All but add must carry the hash of the clause as it stands today |
| `text` | One sentence in [EARS](https://en.wikipedia.org/wiki/Easy_Approach_to_Requirements_Syntax) form, such as “WHEN … , the … SHALL …” | Exactly one SHALL. Words like “fast” or “secure” are refused |
| `examples` | Given, when, then, and the kind of case | At least one, unless the clause is removed. The “then” is the exact value a test can compare with. Builder agents can see them |
| `not_applicable` | Kinds of case the agent ruled out, each with a reason | Every kind of case besides the normal one has an example or stands here. These are the agent’s assumptions, about 24 in a small spec |
| `verify` | example, property, contract, measure or judge | `measure` needs a number, a unit and conditions. `judge` needs a reason, because no script can check it |
| `origin` | said, answered, proposed, source or observed | Each clause has one, and so does each example. `said` carries the person’s own words, checked against the transcript letter for letter. `answered` points to a recorded decision. `proposed` is the agent’s own. `observed` is what the code does today |

**Examples give the exact result, not what a person sees.** In P2 a clause asked for “the usual ¶ link”, and its example said “a link that reads ¶”. The program writes that sign as `&para;`. Four test changes looked for the literal sign, passed every gate and were wrong. The clause read well, and no agent reported a gap. So where an output has a written form, such as HTML, JSON or a message, the example quotes it as the program produces it. The critic agent asks for the exact form whenever an example only describes it. With that rule it caught this fault in 5 of 5 specs, and without it in 1 of 5.

**A true quote can be about something else.** In P22, 6 of 51 quotes did not support their clause, and no script can see that. So the critic agent also asks whether the quote asks for this. It may lower a clause or example from `said` or `answered` to `proposed`, and never raise one (not tried).

EARS was made at Rolls-Royce for safety rules. It is plain English with five sentence shapes, so people can read it and a script can check the form. The alternatives were free prose, which a script cannot check, and formal logic, which most people cannot read.

### The rest of the spec

| Part | Why it is there |
| --- | --- |
| Goal: problem, outcome, for whom | Lets a reviewer agent notice work that meets the letter and misses the point |
| Components touched, and new ones | The control plane turns names into file paths, so nobody writes path patterns in a spec |
| New abilities: what the work may newly use, where, and for which clause | A script can tell an allowed new use from a hidden one |
| Non-goals | Stops builder and reviewer agents from widening the work |
| Interface contracts, by hash | The shape of data: API descriptions, data schemas |
| Decisions: every question of the chat with the person’s own answer, written by a script | Shows what the person was asked, and where they left the choice to the agent |
| Open questions | A question that blocks a clause stops acceptance |
| Sources, with trust labels | Traces a clause back to a ticket, page or pasted text |
| Risk: may be raised, and whether anything is irreversible | A person can raise the risk level and cannot lower it |
| Specs that must be merged first | The scheduler holds this one until they are |
| Size and budget ceiling | See the budget section |
| Version, and the hash of the version it amends | Carries answers to gaps found after signing back into the spec |

### New abilities

Some work needs something its component never used before: the network, another process, files, dynamic code or credentials. The spec says so in `capabilities`, and the [capability check](05-gates-and-learning.md#the-capability-check) raises every new use that no entry covers. Each entry holds three things, and two more where they are known:

```
"capabilities": [
  {"capability": "credentials", "component": "cli", "clause": "CLI-7",
   "file": "src/cli/Pager.java", "target": "PAGER"}
]
```

- **An entry opens its whole component for that ability,** for hostile code in the same change too. So it names the one file, and the one target: the host, program, variable or path that the code may use. With a target, a use of anything else is raised, and so is one worked out at run time. Step 2.13 of the [build guide](../build-guide.md#when-the-capability-check-passes) tests this.
- **An entry without a target stays open.** Some work cannot name one, such as writing to a file the user chooses. Hostile code in the same place then gets past the check. The signing page says so beside the entry. A script checks that the file lies in the component.
- **Whoever calls an allowed use needs no entry of their own.** Otherwise one new file write would need an entry for every command that leads to it.
- **A spec without clauses cannot allow anything.** A refactor or an update that newly uses something is raised.
- **No entry means nothing new.** A script refuses an entry whose component is not in the spec, or whose clause is missing or being removed. That script is described here and not written.

In P24, 8 of 20 honest changes were raised without this field and none with it. In P24 an entry named a path. The component with an optional file and target is this design’s form, and it was not run. There is [a worked example](../schemas/intake/example-spec-new-ability.json).

### Kinds of spec

| Kind | Clauses | What makes it small |
| --- | --- | --- |
| Feature | Add, change or remove | One clause is enough for a small one |
| Fix | Restore, or add | An existing clause and one failing example. If no clause covers the bug, the fix adds one, and the person says yes or no to it like to any proposed clause |
| Refactor | None | It names what must stay the same and where a script looks to see it. Tests are added first where coverage is thin |
| Maintenance | None | Dependency and tool updates, with a deterministic tool first |
| Product | Add only | A component map, an operations profile and a first milestone, with later milestones left as outlines |

Changes to the factory itself are not a kind of spec. They stay on the confirmed-release path.

### An example clause

```
TEXT-5  (add, checked by example, proposed by the agent)
        does not apply, says the agent: invalid, failure, abuse

WHEN a slug is shortened, the slug helper SHALL end it at a word
boundary if the first word fits.

  a  normal    title 'Hello brave new world', maximum 13  ->  'hello-brave'  (proposed)
  b  boundary  title 'Incomprehensible', maximum 6        ->  'incomp'       (answered)
```

### The product spec

The product spec is the set of clauses in force plus the component map, built by a script from every accepted change. The component map gives each component its paths, its risk level and the state it shares with others, such as a database schema. Both change only through a signed spec, and lowering a component’s risk is shown to the signer first.

**A codebase that enters without a product spec gets one area by area (guess).** When a spec touches an area, an agent session writes that area’s clauses from what the code does, and checks each one by running it. They are marked `observed`. The person confirms only those the change touches, and the rest stay marked. Nobody writes a whole product spec first.

### The operations profile

A new product’s spec must include an operations profile. It holds what no agent can work out from the code: the kind of product, who ships and operates it in each environment, its service targets, how much loss and downtime a disaster may cause, expected traffic, data held and for how long, the platform on offer, the person to call and the support period. A library needs only a few of these, and a service with data needs all of them. Service targets are ordinary clauses with the `measure` check. The profile changes only through a signed spec. The [operations kit](09-operations-kit.md) explains how each field is used.

## Checks and acceptance

A draft passes a script, then agents who were not in the chat, then the person who signs it. The cheapest check runs first, and only the script and the person can stop a spec for good.

| Check | Who | Looks for | Result |
| --- | --- | --- | --- |
| 1. Form | Script | Schema, sentence shape, vague words, missing examples, unknown ids, open questions, stale clause hashes; for a new product, a missing operations profile or one that asks for more than its platform offers | Refused, with a list |
| 2. Conflict | Script, then critic agent | Two open specs that change the same clause; clauses that contradict the product spec | Script: refused. Critic agent: a question |
| 3. Critic agent | Fresh session, best tier | Ambiguity, contradiction, a hidden choice, a clause nobody can test, an example without its exact form, a quote that does not support its clause | Questions only. One round at every size, a second at R3 or for anything irreversible |
| 4. Independent reader agents, for M and L or R2 and R3 | Three fresh sessions, middle tier, without the code | Different answers to the same case | A question for each disagreement |
| 5. Acceptance | The person | Whether this is what they want | A signature over the hash |

**What the checks are worth.** In 25 specs with one planted fault each, the critic agent caught 22, at the price of about three needless questions on a clean spec. In the design as it stands, one critic round and the repair after it added 4 points to what a spec recovers (−1 to 11). In the first design the first round added 6, the second 2 and the reader agents after it 5. The critic agent never runs dry, so its rounds have a fixed number. Its hardest case is an example that is simply absent: of four specs that lost the example deciding between two readings, it caught one.

### Independent reader agents

If two careful reader agents predict different results from the same clause, the clause is ambiguous. Each reader agent gets the clauses and the “given” and “when” of each example, without the “then”, plus a few new cases. A small model without tools compares their answers with each other and with the person’s examples, because comparing letter for letter brought four times as many needless questions. Each difference returns to the chat as a concrete question: “for this input, should the result be A or B?”

This moves a proven idea earlier. [ClarifyGPT](https://arxiv.org/pdf/2310.10996) spots unclear requirements by generating several programs and comparing what they output, and with answers from people that raised one model from 71% to 81% on a standard benchmark. Comparing predicted results skips writing the programs. It runs for sizes M and L and for risk levels R2 and R3, where a wrong clause costs most. Showing them the code cost twice as much and caught no more. All reader agents may share a blind spot, so agreement proves nothing. Only disagreement is evidence.

### Signing

The control plane renders the page the person signs, and nothing on it is the agent’s summary. It lists, in this order:

1. What gets weaker, if anything: clauses that are removed or changed, each with the number of protected tests it unlocks, risk that goes down, anything irreversible, and each new ability the spec allows, in words beside its clause. This is how a spec can weaken the gates.
2. One ordinary example for each clause, so the person sees what the change does before reading rules.
3. Each clause the person did not ask for, because the agent proposed it, a source holds it or the code does it today. **Each gets its own yes or no.** A script picks these clauses by their origin, and the spec cannot be signed until each has a yes. A no goes back to the chat.
4. The questions of the chat with the person’s answers, those left to the agent first.
5. What nobody has looked at: examples the agent made up, and the kinds of case it ruled out, grouped by reason.
6. The remaining clauses, each beside its quote, then all examples, critic agent questions left open, the forecast and the budget ceiling.

In P22 one person gave up on a page that put rules among a hundred examples. On pages that began with an example for each clause, the same person saw 3 of 4 planted clauses. The fourth was marked as proposed and passed under one approval for the whole page, which is why each proposed clause now needs its own answer. That change was not tried.

The person signs the hash with an operator key, of a [kind](03-setup-and-agent-contract.md#three-kinds-of-operator-key) that policy allows for the spec’s risk level. A signed git commit would be lighter, but any process that can reach the commit key could make one. A key without a touch comes closer to that weakness, so each [hardening level](12-hardening.md) says for which specs it counts. P18 and P20 built the flow with touch keys, and the prompt itself took a median of 10 seconds. The signature turns untrusted agent output into accepted intent, and no other step in intake can do that. A later edit needs a new signature.

**The key is looked up in the operator list, never taken from the approval.** P24’s prototype checked each approval against the key stored beside it, so any key passed.

The person may accept a spec over a critic agent’s question, and the ledger records it. They cannot accept one that fails check 1.

## From spec to tasks

The planner agent reads the accepted spec and the code map, and proposes a graph of tasks. Each task must fit one agent, in one cell, in one try. A script then checks the graph, and no person reviews it.

### Patterns per kind of work

The order below follows from the gates: tests are written by a separate task and must fail before the code exists.

| Work | Tasks, in order |
| --- | --- |
| New behaviour on an existing interface | Tests, build, docs |
| New behaviour that needs a new interface | Interface stub, tests, build, docs |
| Fix | A test that fails because of the bug, then the fix |
| Refactor | Tests that pin today’s behaviour where coverage is thin, then the change |
| Remove behaviour | Remove its tests, then remove the code |
| Dependency update | A deterministic tool, with a model only if the tool fails |
| Irreversible step | A task that prepares it with a rollback plan. The step itself is a Red Zone |
| Change to stored data | Two releases. The first adds the new form beside the old one and fills it. A later one removes the old form, and that step is a Red Zone |

**Kit task.** A plan gains a task for the operations kit, next to the docs task, only when the work affects operation: a new setting, port, outside service, log field, metric, scheduled job or data migration.

The interface stub exists because of a finding in P15: a test for a function that does not exist yet fails the static checks, so it never gets the chance to fail for the right reason.

**Small work skips the planner agent.** A fix, a maintenance change or a feature of size XS or S in one component fits a fixed pattern, so a script writes the plan. In P22 a planner agent’s plans for eight small specs were no better than the pattern, and cost $0.034 each.

**A script completes every plan.** It fills in the spec’s id and hash, the base commit and the version. The planner agent never copies a hash.

### What a script checks in a plan

| Check | Refused when |
| --- | --- |
| Right spec | The plan names another spec hash or an old base commit |
| Coverage | A clause has no test task or no build task, or a task cites a clause the spec lacks |
| Order | A build task does not depend on the task that writes its tests; the graph has a loop |
| Scope | Paths fall outside the task’s component, or the component is not in the spec |
| Protection | A build task may touch tests, gate settings or agent configuration |
| Size | More than 3 clauses in a task (guess), or a pack or patch over the limits (P14 used 25 files and 400 changed lines) |
| Remote content | A request that is not in a catalogue |
| Money | The priced plan passes the budget ceiling |

A refused plan returns to the planner agent with codes, at most three times. Then it parks and the person who signed the spec is told, since a spec that cannot be planned three times is probably the problem.

### Running tasks side by side

The scheduler decides what runs in parallel, not the planner agent. Tasks whose paths overlap run one after the other. So do tasks whose components share state in the component map, which covers the book’s warning about two services that look separate and share a table. The planner agent can add an ordering and cannot remove one.

### When to plan

Sizes XS to M are planned in full. For L and for a new product, only the next milestone gets tasks, and the rest stays a list of clauses per milestone. A detailed plan for code that does not exist yet is mostly wrong by the time it is reached.

When a task parks, only the tasks that have not started are planned again. Merged work stands, and the new plan gets a new version.

### What a worker agent receives

The scheduler issues the task, not the planner agent. The task extends the scope manifest that P14 and P15 used with the spec and plan hashes, the clause ids, the risk level and the budget. Every field is covered by the scope hash that gate results already carry, so results earned under one spec cannot be used for another. P2 ran its real agents on this format.

## Risk levels

Policy computes a risk level for each task before it starts, because the test writer agent and the budget need to know it. The gates compute it again from the files that were really touched, and the higher of the two counts.

| Level | Typical work | Tests | Reviewer agent sessions | Extra |
| --- | --- | --- | --- | --- |
| R0 | Documentation only | Link check | None |  |
| R1 | Internal behaviour | All visible to the builder agent | 1 |  |
| R2 | Public interfaces, personal data | Some held out | 1 | Independent reader agents on the spec, conformance check |
| R3 | Sign-in, payments, deleting data | Some held out | 2, with different focus | Adversary agents, independent reader agents on the spec, conformance check |

The reviewer agent sessions in the table are for the build. A change to protected tests gets a session of its own at every level, because P2 showed that a build can bend the behaviour to fit a wrong test. Where a clause leans on what the code does today, its example quotes today’s exact output: half of the natural mistakes in P17 were a wrong guess about that output.

The level before work starts is the highest of three: the component’s level in the map, a change to a public contract or an irreversible flag in the spec, and any level the person raised it to. No agent supplies an input that can lower it. The planner agent may add a note that something looks risky, and the scheduler ignores it.

So the spec sets a floor under the level that the gates compute. A one-line change in a harmless file can still carry a risky clause.

## Budgets

The person signs a ceiling, history supplies the forecast, and an agent’s own estimate is never used as money.

### Why not ask the agent

A [2026 study of coding agents](https://arxiv.org/pdf/2604.22750) measured token use across 12 models, and the guesses of four of them:

- Agents guessed far too low. The median guess was 22% of the input tokens they went on to use.
- After correction against past tasks, guesses tracked real use moderately well (correlation about 0.6).
- The same task by the same agent varied about twofold between its cheapest and dearest successful run.
- How hard a task looks to a person is only a weak guide to its cost.

So one task cannot be forecast well, a sum of many can, and correction against history matters more than a clever estimate.

### How a budget is set

1. **At signing.** The control plane shows a range for the spec’s size and risk level, taken from past specs, with the number of specs behind it. The person signs a ceiling.
2. **After planning.** Each task gets the cost of past tasks of the same type, size, risk level and model tier. The forecast is their sum, plus the cost of planning, review and gates, plus 20% for replanning (guess).
3. **If the plan passes the ceiling,** the planner agent gets a chance to cut tasks. If it still does not fit, the person gets the priced plan and chooses: raise the ceiling, or drop clauses.
4. **For each task.** One try gets 6 times the median of comparable tries (set from P2). The first rule, what 80% of comparable tries needed, would have cut 30% of the good tries in P2. The task’s cap is that amount for each allowed try. Money is held per try, as the [cost model](08-cost-model.md) says, so unused tries block nothing.

### When to pause a spec

Pause when the money spent plus the forecast for the remaining tasks passes the ceiling (guess G10). A simpler rule, pausing at twice the planner agent’s estimate, would stop most healthy work, because agents’ guesses are at about a fifth of real use. The chosen rule uses history, and it looks ahead. It is not proven yet: in a replay of P2’s eight specs, only one pause came early enough to save money. Single forecasts were poor too, with real cost at 0.3 to 3.6 times the forecast.

### A new product with no history

Do not estimate a new product. Fund it in steps, with each step paying for the information that sizes the next.

1. **First step: an amount the person is ready to lose.** It pays for the spec, the component map and a thin version that works end to end, in about 10 tasks. The planner agent picks tasks that cover every type and component, so they also serve as measurements.
2. **Forecast from those tasks.** The control plane shows a range for the next milestone, and the person funds it.
3. **Repeat at each milestone.** The range narrows as tasks finish.
4. **To keep people out of the loop,** the person can sign once for “continue while the forecast for the whole product stays under this amount”. Then only a forecast above it asks for them.

Before the first task runs, prices come from the golden task set (P2), or from another product in the same factory. P2 gives a first price for small tasks only: about $0.11 for each merged change, with no planner or reviewer agent in it. Intake adds about $0.80 for each small spec (guess G103). For larger tasks the factory says “no forecast” and shows only the ceiling.

How many tasks are enough? The table shows how much to fund for the next 60 tasks, as a multiple of the simple forecast, to have enough 9 times out of 10. It comes from a simulation of 20,000 runs per cell.

| Finished tasks | Costs vary little | Costs vary | Costs vary a lot |
| --- | --- | --- | --- |
| 5 | 1.5 × | 2.0 × | 2.8 × |
| 10 | 1.4 × | 1.7 × | 2.1 × |
| 20 | 1.3 × | 1.5 × | 1.8 × |
| 30 | 1.2 × | 1.4 × | 1.6 × |

Ten tasks remove most of the surprise, and more tasks help slowly. The simulation assumes that later tasks resemble the first ones and that costs follow a log-normal curve (spread 0.6, 0.9 and 1.2). Real products drift as they grow, so treat these as the best case. P2 measured a spread of about 0.55 between small tasks, so the first column is the one to use for those: after ten tasks, fund 1.4 times the forecast. A real product mixes small and large tasks and will spread more, so stay with the middle column until its own first ten tasks are done.

On a flat-rate plan the same steps apply, with the ceiling as a share of the plan’s quota per time window.

## Gaps and agent-written specs

Work continues around a gap. Agents can draft a spec, and no spec starts work until an operator approves it.

### A gap found during the work

**Rule:** gaps are discussed in an interactive chat, where a factory agent asks the operator. This covers every risk level, and gaps found after signing as well as while drafting. The alternative, letting the factory fill low-risk gaps with a recorded default, was considered and not taken.

A gap is a case where the spec allows two or more answers and the choice would change behaviour, an interface or stored data. A choice nobody outside the code can notice, such as a variable name, is not a gap. If a signed clause already answers the question, the planner agent points to that clause and work continues.

1. **Report.** The builder, test writer or reviewer agent sends a fixed form: the clause, the case and the possible answers, without a recommendation. Its cell then ends, so no cell sits idle while a person is away. The try does not count as failed, and the partial work is kept as an untrusted patch.
2. **Wait.** The task parks, gives back its claim and unused budget, and so do the tasks that depend on it or cite the same clause. All other work continues. Questions about one spec are grouped into one notice in the operator’s inbox, with the usual reminders. There is no timeout that picks an answer.
3. **Chat.** The operator opens the chat when it suits them. The spec chat agent runs it, starting from the report and the signed spec. It is a fresh session, not the builder agent, because the builder agent may have read untrusted content and its cell is gone.
4. **Amend.** The answer becomes an amendment: a changed or added clause with an example of the case. It passes the form check, and the critic and reader agents where the risk level calls for them. The operator signs only the difference, with the same key.
5. **Resume.** The scheduler issues the parked tasks again under the new version. If merged work relied on the amended clause, new test and build tasks follow.

**Other tasks keep their results.** Each task carries the hash of the signed spec version it was issued under. An older version still counts for a task if none of the clauses it cites has changed since. Without this rule, each answered question would throw away all work in progress on that spec.

A hostile builder agent could use the form to stall work or to talk the operator into something. A task may report at most three gaps (guess) before it goes back to the planner agent. The report is shown as untrusted text, and nothing changes until the operator signs.

The cost is waiting time, so the factory records how many gaps each spec produces and how long they wait. Many gaps mean the spec chat or its checks missed something. No gaps does not mean the spec was clear: P2’s agents reported none in 158 tries, while one clause was ambiguous. Given wrong tests on purpose, builder agents asked in 3 of 10 tries, and each time they named the wrong test. So a report that names a protected test goes to a test review first, and reaches the operator only if the clause is unclear.

### Specs written by agents

Triage agents, web scout agents and the improvement analyst agent write drafts from incidents, scans and trends. Incident text can be written by an attacker, so these drafts need a firm rule.

**Rule:** an operator approves every spec before work starts, whoever wrote it and whatever its kind. An agent’s draft goes through the same checks first, so it reaches the operator’s inbox ready to sign, or with its open questions listed. Preparing drafts has its own weekly budget, so a flood of incidents cannot run up a bill.

This is an exception to “no human in routine cycles” at the start of the work. After approval, planning, building, review and merging still run without anyone. The cost is waiting: a bug found overnight is not worked on until an operator approves the fix.

**Possible later relaxation, not in force:** an operator signs a standing permission that lets agents start fixes that restore accepted clauses, and maintenance changes. It would name the products, the highest risk level, a weekly budget and an expiry date. New behaviour would still need a person. The ledger can inform that choice: how often operators change or refuse agent-written fixes, and how long fixes wait for approval.

## Attacks on intake

A spec grants scope, money and permission to change tests, so it is worth attacking. Each row names the control that answers it.

| Attack | Answer |
| --- | --- |
| Text pasted into the chat steers the agent into adding a clause | Every clause shows its origin, and each one the person did not ask for needs its own yes on the signing page |
| The agent claims “you asked for this” | A quote must match the transcript letter for letter, and the page shows it beside the clause |
| The agent records another answer than the person gave | A script copies questions and answers from the transcript |
| The agent settles something and does not say so | It is marked as proposed or as an assumption. What happens on a failure must have been asked, or ruled out as an assumption |
| A clause is removed so that its tests can be deleted | Removals are listed first, with the tests they unlock. A test may change only if its clause does |
| The spec is edited after signing | The signature covers the hash, and each task carries that hash |
| Hidden or look-alike characters make the page differ from the file | The page renders the exact bytes and flags such characters, as confirmation requests do |
| The planner agent widens a task’s paths or skips tests | The plan checks refuse it, and G0 checks the patch against the scope again |
| The planner agent’s note carries instructions to the worker agent | The note is labelled as untrusted text. The worker agent is contained, and no gate reads the note |
| The planner agent inflates sizes to get more money | History sets the price, and the ceiling holds. Sizes that are often wrong show up in the ledger |
| A flood of tickets or incidents starts work | Tickets and incidents only open drafts, and an operator approves each spec. Preparing drafts draws on a capped weekly budget |
| So many specs that people sign without reading | The factory tracks signing time and how often a signed spec is changed soon after, as it does for confirmations |

One risk stays open. A person can sign a clause that is precise, tested and wrong. Reading examples first lowers that risk, and no gate can catch it.

## Known weak points

P22 measured these. They are the reasons to keep the first specs small.

- **Well-formed is not complete.** After its critic round, a small spec still misses or gets wrong about 15% of what a careful person wanted.
- **A real person gives less than the stand-in.** One operator’s chat recovered 38% where the small model in that role reached 75% on the same idea. That was before the ten questions, and it is one chat. Every share in this chapter is for a person who answers with care.
- **The agent settles things by itself.** Of 81 requirements that specs recovered, 16 were never told by the person. The agent took them from the code or chose. A third of all clauses were proposals.
- **Some of what it settles is wrong.** 8 of 95 answers read from the specs were wrong, where the limit set beforehand was 5%. Six of the eight were faults of the scoring and two were real. Both real ones were settled without a question.
- **A missing example is hard to see,** for the critic agent, the reader agents and the script alike.
- **The best tier in this order was not measured.** P22 ran the ten questions with the chat on the mid tier. Expect at least as much from a better model, and check it on the first specs.
- **Intake costs more than a small build:** about $0.80 (guess) against $0.09 to $0.21. It pays only if better specs save failed builds, and whether they do was not measured.
- **Specs of more than 13 clauses, new products, high risk and a chat resumed days later were not tried.**

## What rests on guesses

| Guess | Value | Measured by |
| --- | --- | --- |
| Questions at a time | 3 | The first real specs. Three were not too many for one person |
| Price of intake for small specs, for M and L or R2, and for R3 | About $0.80, at most about $1.00, and $1.45 | The first such specs |
| Asking about a failure, unless the agent rules the case out, lowers what a spec gets wrong | Yes | The first real specs, or the intake set |
| Clauses written from the code, area by area, are enough for an existing codebase | Yes | The first existing product |
| Clauses per task | At most 3 | P2: three are workable |
| Spec sizes, in clauses: XS, S, M, L | 1, 3, 10, 25 | Real specs |
| Reserve for replanning | 20% | First specs with a planner agent; P2 replanned nothing |
| Budget for one try | 6 times the median of comparable tries | Set from P2, small tasks |
| Tasks in a product’s first step | 10 | First new product |
| Spread of task costs | About 0.55 between small tasks, on the log scale | Measured by P2; the first real product for mixed sizes |

The guesses are G50 to G52, G54, G56 and G103 to G105 in [what is still a guess](../guesses.md). What was measured is in the [measurements](../evidence/measurements.md): G50 (in part) and G97 to G100 by P22, G51 (in part), G53 and G55 by P2.

## Sources

- Building the Agentic Software Factory (Merced and Stemmildt, 2026), chapters 4 and 11
- [ClarifyCodeBench](https://arxiv.org/pdf/2607.00711), on how well models ask clarifying questions
- [Ambig-SWE](https://arxiv.org/html/2502.13069v3), on agents that ask about unclear tasks
- [ClarifyGPT](https://arxiv.org/pdf/2310.10996), on finding ambiguity by comparing outputs
- [How do AI agents spend your money?](https://arxiv.org/pdf/2604.22750), on predicting token cost
- [Understanding spec-driven development](https://www.martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html), Birgitta Böckeler
- [OpenSpec concepts](https://raw.githubusercontent.com/Fission-AI/OpenSpec/e062b9572be933564ba3899d059377dfa1393e32/docs/concepts.md) and [EARS](https://en.wikipedia.org/wiki/Easy_Approach_to_Requirements_Syntax)
