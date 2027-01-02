# 1. Architecture

The factory is a deterministic control plane that hands bounded work to disposable, untrusted agent cells and accepts only what it can verify. Agents propose; the control plane decides. This chapter sets the structure that the other chapters fill in. It names capabilities, not products, and is designed first for maturity level 1 (L1): the factory on operators' machines, shared through git.

The starting point is the software factory of *Building the Agentic Software Factory* (Merced and Stemmildt, 2026, Ch. 11): specialized harnesses with bounded roles and shared constraints, joined by deterministic automation. The section on departures says where and why this blueprint differs.

**What is tested.** The cells, the gateway, the gate core, the scheduler, the confirmation flow and one small end-to-end run were built as prototypes and measured ([evidence](../evidence/README.md)). No factory has yet been built from the whole design, and L2 and L3 are outlines only.

**Design principles**

1. **Agents are untrusted compute.** Every agent is assumed compromised from its first token. No agent holds a credential, opens a network socket, or writes to anything that judges it.
2. **Determinism by default, agents by exception.** Any step that can be a script is a script. Agents are used only where judgment is needed, and their output is always a proposal.
3. **Authority lives outside the cell.** Decisions that change state (merge, release, spend, fetch) are made by deterministic components applying versioned policy.
4. **All I/O is mediated.** Network, secrets, tools, repositories and models are reached only through brokers that enforce policy, meter cost and write evidence.
5. **Content carries provenance and taint.** Every piece of data is labelled with where it came from. What an agent may do depends on the most tainted thing it has read.
6. **Gates are out of reach.** Tests, contracts, scanners and policies that judge a change live where no agent can write them.
7. **Cost is a first-class signal.** Every unit of work has a budget across tokens, compute and CI time, enforced by the platform, not by the agent. The cheapest sufficient check runs first.
8. **Capabilities have contracts.** Each capability is defined by an interface plus a conformance test kit, so any tool, platform or vendor that passes can be swapped in.
9. **Local first.** L1 needs only a git host and model APIs from outside the operators' machines, and with local models only the git host. L2 and L3 move components outward without changing their contracts.
10. **Everything leaves evidence.** An append-only, tamper-evident record ties every change to its intent, context, agent, model, cost and gate results.

**Out of scope:** tool choices, and the stack of the product being built.

## Scope decisions

Seven scope decisions shape everything that follows.

| # | Decision | Outcome |
| --- | --- | --- |
| D1 | What "fully autonomous" means | No human in any routine cycle, with one exception: an operator approves every spec before work starts, fixes and maintenance included, and answers gaps in a spec. Humans set policy and confirm every change inside a Red Zone (see the trust model). Agents assist inside Red Zones by diagnosing and preparing changes, but never apply them |
| D2 | Where things run at L1 | Factory components run on operators' machines. Model inference and the git host may be remote. Factory-wide scheduled routines run remotely on the git host's native workflow service, and write only notes, kept in git apart from every other record |
| D3 | Delivery scope | The factory designs, builds, ships and operates software. When the customer ships or operates it, the factory still produces the operational material that goes with it, in tool-agnostic form |
| D4 | Several operators at L1 | Each operator runs the whole factory. The factory setup and state are shared between them through git. The blueprint says which records must be kept apart; each factory chooses repositories or branches to do it. Only the golden tasks always need a private repository of their own, which normal work cannot read |
| D5 | Intake | At L1, intent specs are files in a git repository. A spec follows a schema and is written from ten fixed questions and an interactive chat between a person and an agent. Issue trackers connect through an intake adapter, so the core stays tool-agnostic |
| D6 | Reviewer agent independence | The reviewer agent always runs in a separate session. It uses a stronger model when one exists; when the author agent already used the best available model, the reviewer agent uses the same model. |
| D7 | Operator and their machine | Trusted. Operators keep their machines clean and secure. The factory’s own agents and the models behind them are never trusted, at any level. From [hardening level](12-hardening.md) H2 up, no other agent runs in the account that holds factory keys either. At H1 an operator may allow that, and accepts the risk in writing. The factory may live in the operator’s own account; an account of its own is required from H3. [What this accepts](02-threat-model.md#risks-accepted-because-the-machine-is-trusted) is listed |

**How operators avoid doing the same work twice (D4).** A factory claims a task by pushing a claim commit to the shared work state. A rejected push means another operator's factory got there first, so the task is skipped. Claims expire, so a crashed factory does not hold work forever. When intake comes through a tracker adapter, the claim can use the tracker's own assignment instead.

## Capability map

The factory's main capabilities sit in the trusted, deterministic control plane; only the three agent roles of the book, extended into six role classes, are language models, and quarantine is a zone of its own. Model APIs and vendor agents in Z4 are reached only through the model gateway and agent adapter, never directly from a cell.

```mermaid
flowchart TB
  Z0["<b>Z0 Policy root</b> · trusted<br/>Operators (people), shared factory setup in git,<br/>confirmation keys, budgets"]
  Z1["<b>Z1 Control plane</b> · trusted, deterministic, no model decides<br/>Intake validator · Scheduler and task state · Context assembler<br/>Workspace provisioner · Agent adapter · Gate runner<br/>Integrator and delivery · Model gateway · Tool gateway<br/>Resource broker · Budget meter · Evidence ledger"]
  Z2["<b>Z2 Agent cells</b> · untrusted, six classes of agents:<br/>scouts, intent authors, builders,<br/>judges, adversaries, operations<br/>No keys, no write access to gates,<br/>network only to the model gateway and the broker"]
  Z3["<b>Z3 Quarantine</b> · isolated<br/>Fetch, scan, transform, validate, label<br/>Holds the only general egress"]
  Z4["<b>Z4 Outside world</b> · hostile<br/>Web, package registries, model APIs,<br/>vendor agents, production traffic"]
  Z0 -->|policy, budgets, Red Zone confirmations| Z1
  Z1 -->|task, context pack| Z2
  Z2 -->|patch, plan, report| Z1
  Z4 -->|raw bytes| Z3
  Z3 -->|vetted content| Z1
```

Read it bottom up for content and top down for authority: raw bytes become vetted content before any agent sees them, and policy flows down from Z0 to the control plane, which alone turns proposals into merges.

## Trust model

[Who is who](../README.md#who-is-who) lists which roles are people, which are agents and which are scripts.

The factory has five trust zones, and data crosses a zone boundary only through a broker that enforces policy and writes evidence. The book already treats the agent as "an untrusted input vector" and asks for a harness that assumes compromise (Ch. 8). This blueprint goes further: no language model sits on a path that grants authority, including the Orchestrator and the Validator.

| Zone | Contains | Trust | Can |
| --- | --- | --- | --- |
| Z0 Policy root | Operators (people), the confirmed policy, signing keys, budgets | Trusted | Change policy, confirm Red Zone changes |
| Z1 Control plane | Scheduler, state store, gate runner, brokers, evidence ledger, budget meter | Trusted, deterministic, no LLM in its decision path | Merge, release, spend, fetch, kill |
| Z2 Agent cells | Agents of every role, each in its own ephemeral sandbox | Untrusted | Read a context pack, call allow-listed tools via the gateway, emit a proposal |
| Z3 Quarantine | Fetchers, scanners, transformers, tool-less classifier models | Hostile content inside, isolated | Process raw remote content into labelled, inert content |
| Z4 Outside world | Web, package registries, vendor agent services, model APIs, production traffic | Hostile | Nothing directly; reached only through Z1 brokers |

**Rules that hold in every zone**

1. **Agents emit proposals, never effects.** A cell's only outputs are a patch, a plan or a report, in a fixed schema. Z1 decides what happens to them.
2. **No ambient authority in a cell.** No credentials, no network route except the model gateway and the resource broker, no shared filesystem, no write access to gates, policy, factory memory or other cells. Gate files are mounted read-only or not at all.
3. **Taint follows data.** Content carries two labels, both set by the control plane: who could have written it (policy, intent, record, repository, vetted, raw) and who may see it (public, private, restricted, secret). An agent's output inherits the lowest label it read. Low-label output cannot flow into policy, gates or factory memory without a deterministic check and, per D1, possibly a human. The threat model defines both labels.
4. **Rule of Two per cell.** Following Meta's [Agents Rule of Two](https://ai.meta.com/blog/practical-ai-agent-security/), no cell combines all three of: reading untrusted input, reaching sensitive data or systems, and changing state or communicating outward. Worker cells read low-label content and touch the repository, so they never get outward effects. Scout agents are two roles for the same reason: a web scout agent reaches the open web and gets no repository, telemetry or spec text, and a code scout agent reads those and makes no open web requests.
5. **Plans are data, not code.** The planner agent’s output is checked against a schema and policy before the scheduler runs it, so injected text cannot change the control flow. This follows the idea behind [CaMeL](https://arxiv.org/abs/2503.18813) (Debenedetti et al., 2025): untrusted data never steers program flow.
6. **Cells die after one task.** Fresh sandbox, fresh context, nothing persists except what Z1 accepts. The workspace passes to the next step only as a copy, with agent configuration files (agent settings folders, tool server configs, instruction files such as AGENTS.md) moved to quarantine, because a file one agent writes there would otherwise configure the next agent, the reviewer agent included.

**Red Zones**

A Red Zone is an area where agents may help but only a human can make a change take effect. Red Zones are declared in policy as path patterns and action types, so the gate runner and the brokers enforce them without judgment.

| Red Zone | Examples | Agents may | Needs express human confirmation |
| --- | --- | --- | --- |
| Factory setup | Operator list, Red Zone list, gate definitions, harness configurations, rules, skills, policies, budgets, agent adapters, scheduled routine definitions, data classes per path, exception lists for packages and network tests, lowering a component’s risk level, standing permissions | Diagnose problems, propose changes, run evals on a proposal | Every change, before it merges into the shared factory setup |
| Cloud infrastructure and platform setup | Accounts, networks, clusters, git host protection and workflow settings, the operator machine’s firewall rule, deployment targets | Plan changes, prepare change sets, read dry-run output | Every apply |
| Credentials and secrets | Issuing, scoping, rotating and revoking keys and tokens | Detect expiry or misuse, prepare a rotation plan; never see a secret value | Every action |
| Irreversible product actions | Production data migrations, data deletion, spend above a cap, publishing private code or data | Prepare the change with its rollback plan | Every execution |

How a confirmation works:

1. An agent's proposal arrives with evidence that Z1 produced deterministically: the exact diff or change set, dry-run output, and the policy rules it touches. The agent's own summary is shown as untrusted, because a summary can mislead the person confirming.
2. The operator confirms with their key from Z0, of a [kind](03-setup-and-agent-contract.md#three-kinds-of-operator-key) that policy allows for this change. The confirmation is bound to the hash of that exact change; any later edit voids it.
3. Z1 applies the change and records the confirmation in the evidence ledger.
4. Where more than one operator exists, two of them confirm any weakening and any change to the operator list, the Red Zone list or the gate definitions. Policy can add other Red Zones, and at L3 two confirmations are mandatory for all sensitive ones.

This replaces the book's Red Zone approval gates for routine work: outside Red Zones nobody approves anything. The list should stay short and only shrink when evals and incident history show a class of change is safe.

**Threats this model is built against:** prompt injection through fetched pages, dependencies, issues, logs and repository text; a compromised or malicious agent binary or vendor service; a worker agent editing tests or CI to pass its own gate; exfiltration through allowed channels (commit text, package names, DNS); supply chain attacks through packages, skills and tool servers; poisoning of factory memory through the self-improvement loop; runaway spend; and correlated failure when author and reviewer agents share a model's blind spots.

## Components and the life of a change

A change passes through nine steps, and only steps 1, 2, 4 and 6 involve an agent. Each component below is a capability with a contract; a factory build picks an implementation for each.

| Component | Zone | Kind | Responsibility |
| --- | --- | --- | --- |
| Intake validator | Z1 | Deterministic | Checks a spec against its schema (numbered clauses with examples, components, budget ceiling), checks it when the chat agent says it is done, records the person’s answers, and renders the page the operator signs |
| Planner agent | Z2 | Agent | Proposes a task graph: atomic tasks, dependencies, and the clauses each task covers. It sets no budget, model or gate. Small work with a fixed pattern skips it |
| Scheduler | Z1 | Deterministic | Validates the plan against schema, policy and budget; sets each task’s risk level and prices it from history; partitions work so tasks sharing state run in series; owns all task state |
| Context assembler | Z1 | Deterministic | Builds a size-budgeted context pack per task from the repository and the vetted content store, with labels |
| Workspace provisioner | Z1 | Deterministic | Creates an ephemeral sandbox with a repository snapshot, no network route beyond the gateway and the broker, gate files absent or read-only; agent instruction and config files in the snapshot (such as AGENTS.md or agent settings folders) are taken out and given to the context assembler as labelled repository content, because some agents load them as instructions and cannot be told not to |
| Agent adapter | Z1 edge | Deterministic | Runs any agent type through one contract (see the agent abstraction section) |
| Model gateway | Z1 | Deterministic | Holds model keys, routes by tier, caches prompts, meters tokens, enforces budgets; strips provider-side tools by an allow-list per API format, and reads every response to its end so a call the cell abandons is still metered |
| Tool gateway | Z1 | Deterministic | Exposes allow-listed tools to a cell; logs every call. It is the tool adapter of the [egress gateway](07-egress-gateway.md) |
| Resource broker | Z1 to Z3 | Deterministic plus quarantine | Serves remote content only after the remote resource pipeline |
| Gate runner | Z1 | Deterministic | Runs protected tests, contracts, scanners, architecture and diff policy on the proposal |
| Reviewer agent | Z2 | Agent | Independent review in a separate session, on the strongest available model, in a cell where it can run code; can block or flag, never approve alone |
| Integrator | Z1 | Deterministic | Merges under the factory's identity, starts the release build in a cell with no network and no keys, signs only the digest of its output, attaches provenance |
| Delivery controller | Z1 | Deterministic | Ships and operates the software using only the actions in its operations kit: rollout by traffic, automatic rollback, incidents back to intake. Policy sets, per product and environment, which releases and actions run without a person (automatic by default). When the customer ships or operates it, the customer gets the same kit |
| Evidence ledger | Z1 | Deterministic | Append-only, tamper-evident record of every step |
| Budget meter | Z1 | Deterministic | Tracks tokens, compute and CI time per change; stops work at the limit |

Two capabilities sit outside the per-change flow:

- **Scheduled routines** (Z1, remote at every level): factory-wide jobs that say what is due, such as an expired task claim, a new advisory, or a self-test or eval that should run. They run on the git host's native workflow service and write only notes, kept apart from every other record. They never call a model, and they cannot refresh mirrors or the vetted content store, which are local to each machine; a factory reads the note and does the work. A note takes effect only where each factory’s own records agree with it, and routines never write the confirmation state. A routine’s code comes from the confirmed release, pinned by hash, never from a place its own credential can write. Their definitions and credentials are a Red Zone.
- **Operations kit generator** (Z1, with agent help): produces the operational material that ships with every release, whoever operates it: deployment descriptors, configuration reference, runbooks, monitoring and alert definitions, backup, upgrade and rollback procedures. It is written against capabilities, not a specific platform, and it passes through the same gates as code. It is then rehearsed: the factory installs, upgrades, rolls back and breaks the product by following it (chapter 9, [operations kit](09-operations-kit.md)).

**The life of a change**

1. **Intake.** A person answers ten questions, an agent writes the spec and asks what is still open, and it lands with the other specs in git. A ticket, incident or agent’s draft can start that chat and never starts work. The intake validator rejects it if it lacks clauses with examples or a budget ceiling, and separate sessions look for ambiguity. An operator then approves the exact spec with their operator key, and no work starts before that.
2. **Plan.** The planner agent, in its own cell, reads the spec and the relevant repository context, and proposes a task graph. For a large spec or a new product it plans only the next milestone. For small work with a fixed pattern, a script writes the graph instead.
3. **Schedule.** The scheduler checks the graph against schema, policy and budget, and that every clause is covered. It sets each task’s risk level and prices it from measured history. A plan that fails goes back to the planner agent, at most three times (the book's bound), then it parks.
4. **Build.** For each ready task, the context assembler builds a pack, the provisioner creates a sandbox, and the adapter starts a worker agent. The worker agent can ask the resource broker for remote content; the request is answered asynchronously with vetted content or a refusal. The worker agent runs cheap local checks (format, lint, type check, affected unit tests) inside its sandbox. If the spec leaves a gap, the task parks, a factory agent asks the operator in a chat, and the signed answer amends the spec. Other work continues.
5. **Propose.** The worker agent emits a patch and a structured report. The sandbox is destroyed.
6. **Verify.** The gate runner applies the patch in a clean environment and runs protected gates, cheapest first. Only if they pass does a reviewer cell, in a fresh session with the spec, the diff, the gate results and the repository, but nothing the author agent said, look at the change. A change to protected tests gets this review at every risk level. A failure produces a rejection report and the task returns to step 4, at most two times, then parks for re-planning.
7. **Integrate.** The integrator merges. For a release, the artifact is built once in a cell with no network and no keys, and its operations kit is rehearsed with it. Only then does the integrator sign both and record provenance.
8. **Deliver and operate**. Every release carries its operations kit. Where the factory operates the software, the delivery controller picks the rollout from the expected traffic and rolls back on signals; where the customer operates it, delivery ends with the signed artifact and the kit. Incidents become new intake, labelled as raw external content because logs carry attacker-controlled input.
9. **Record.** Every step writes to the evidence ledger and the budget meter, which can stop the change at any point.

## Agent abstraction

The factory sees every coding agent through an adapter contract, and grades each agent by how much isolation the factory can enforce on it. This section is the outline. The full contract and its conformance kit are in chapter 3, [L1 setup and agent contract](03-setup-and-agent-contract.md). An agent’s role (planner, worker, reviewer) is a harness configuration plus an adapter plus a model, so a role is never tied to one vendor.

**Adapter contract**

- **Input:** a task envelope with the task spec (its clauses, risk level, and the hashes of the signed spec and the plan), a context pack reference, the tool allow-list, the budget, and the output schema.
- **Output:** changed files in the workspace or a plan, a structured report, and usage (tokens, wall time, tool calls). The factory makes the patch itself by comparing the workspace with its base, so an agent cannot describe one change and make another.
- **Lifecycle:** start, stop, kill. Kill must work without the agent's cooperation. There is no heartbeat, because one from an untrusted agent proves nothing; the factory watches model calls, broker requests and the process.
- **Telemetry:** spans per step to the evidence ledger.

**What the contract must also declare** (learned in P1 from two agents):

- Every configuration source the agent reads, and how the factory closes each one: mounted read-only from the factory's harness, switched off by a flag, baked read-only into the image, or moved out of the workspace. Agents read far more than their main settings file: user and project settings, MCP configs, instruction files, plugins, skills.
- The agent's own fetch and search tools, and whether search runs at the model provider or inside the cell. Provider-side search is stopped at the model gateway; in-cell search is stopped by the network.
- The commands an agent would use to add an extension, so conformance tests can ask for them in the agent's own terms.
- The agent's own usage report is grade B. Both agents tested left calls out of it (a refused call, a title request to the small model), so billing and budgets use the gateway's figure.

**Agent kinds and the trust each can earn**

| Kind | Example shape | Isolation the factory controls | Allowed roles |
| --- | --- | --- | --- |
| Factory-owned loop | The factory's own agent loop calling a model through the model gateway | Full: sandbox, tools, network, keys, budget | Any |
| Local agent product | A command-line coding agent run headless inside a factory sandbox | Sandbox, network and keys; the agent's internal loop is opaque | Worker, reviewer and planner agents |
| Vendor-hosted agent | A cloud agent service that runs in the vendor's own sandbox | Only what goes in and what comes out | Worker agent on low-sensitivity code only; never holds credentials or pushes |

A vendor-hosted agent receives a sanitized repository snapshot with no secrets, and its output is treated like raw external content until the gates pass. It has no contract at L1, because the factory cannot check the sandbox it runs in; it needs its own contract at L2. Every other agent must pass a conformance kit before use: it runs headless, works with the network off, dies when killed, delivers its changes whole, and has every model call metered.

**Role classes and the role catalog**

Agents are grouped into six role classes by trust profile: what they may read, what they may produce, and where they may run. A specific role, such as a scout agent, a vulnerability hunter agent or a backlog writer agent, is a harness configuration inside a class, so the catalog can grow without changing the architecture. The class fixes the sandbox, the Rule of Two position, the model tier and the budget. Watching telemetry is not an agent job: alert rules, service level objectives and anomaly detection come from the operations kit and run deterministically, and agents are woken only when they fire.

| Class of agents | Example roles, all agents | Reads | Produces | Constraints |
| --- | --- | --- | --- | --- |
| Scout agents | Web scout (answers a question from the open web), code scout (maps a large codebase or traces one code path in depth), improvement analyst (trends in error budgets, performance, cost) | Web scout: vetted web content and one short question. Code scout and analyst: repository, vetted content, telemetry bundles. All read-only | Maps, summaries, answers in fixed fields | No scout has both private data and the open web. Output inherits the lowest label it read; cheap large-context models; results cached in the vetted content store for reuse |
| Intent author agents | Planner, backlog writer, triage | Specs, scout output, incident bundles | Task graphs, backlog items, draft intent specs | Output is data checked against a schema; it enters intake or the scheduler and never executes |
| Builder agents | Code writer, test writer (from the spec, before implementation), documentation and operations kit writer | Context pack | Patches | No network, no write access to gates; test writer and code writer are separate cells |
| Judge agents | Reviewer, spec conformance checker | Spec, diff, gate results; for the reviewer agent also the repository | Block, or no objection, with findings | Separate session; can block, never approve alone |
| Adversary agents | Breaker (fuzzing, fault injection, load), vulnerability hunter, red-teamer that attacks the factory's own controls, blind rehearsal agent that tries to run a release with only its operations kit | Code plus a disposable deployment of the change | Findings with reproductions | Only against disposable environments, never production or shared state; reproductions are confirmed deterministically before a finding counts |
| Operations agents | Remediation planner | Incident report, runbooks from the operations kit | Proposed runbook actions (roll back, switch a feature flag off, scale) | Run only if policy allows; irreversible actions are a Red Zone |

The two deterministic additions are a **telemetry broker** (Z1), which gives operate roles read-only, size-budgeted bundles with secrets and personal data redacted and user-controlled fields replaced by a placeholder, and a **runbook executor** inside the delivery controller, which carries out only actions named in the operations kit and allowed by policy.

Feedback closes through intake: a triage agent’s report or an analyst agent’s draft becomes an intent spec, which an operator approves and which then goes through planning, building and the gates like any other change. The same loop watches the factory itself: its own telemetry (rejection rates, cost, stuck tasks) feeds an analyst agent whose proposals change factory setup, which is a Red Zone. When the customer operates the software, there is no telemetry; their bug reports arrive through the intake adapter instead.

**Independent review rule.** A reviewer agent always runs in a separate session that never saw the author's context. It uses a stronger model than the author when one exists, and the same model when the author agent already used the best available. The book prefers a different model (Ch. 5). Same-model review can share blind spots and fall for the same injected text, which is why the binding protection stays with the deterministic gates and the reviewer agent can only block.

## Remote resource pipeline

Agents never fetch anything; they ask, and the resource broker answers with content that has passed a quarantine pipeline, or with a refusal. The book offers a pattern filter at ingestion and admits that "an attacker can always rephrase." That admission is the argument for a pipeline whose real protection is containment (labels and the Rule of Two), with scanning as a layer on top. The eight steps below are the outline; chapter 6, [remote resources](06-remote-resources.md), splits them into eleven stages.

1. **Request.** A cell sends a structured request: what (URL, package and version, documentation topic), why (task id), and the content type it expects.
2. **Policy check.** The broker checks the request against source classes the task may use, and against budget. Unknown sources are refused or routed to curation.
3. **Fetch.** An isolated fetcher with no secrets and its own egress retrieves the bytes. It never runs fetched code.
4. **Quarantine.** Bytes are stored by content hash. Packages wait out a holding period before use so that registries and scanners have time to catch a malicious release; the length is a policy value (seven days by default).
5. **Scan.** Malware and known-bad checks, secret detection, hidden-text and Unicode tricks, injection heuristics, and an optional classifier model running in a tool-less cell that can only output a score.
6. **Transform.** Content is converted to an inert form: web pages to plain structured text with markup, scripts and hidden elements removed; packages verified against signatures and provenance, with a bill of materials.
7. **Validate.** Size, schema, relevance to the request, provenance checks. Fails are recorded, not retried silently.
8. **Label and serve.** The vetted content store keeps the result with its source, hash and trust label, caches it for reuse across tasks, re-scans it when scanners update, and can revoke it.

**Alternatives considered**

| Option | How it works | Strength | Weakness | Use in blueprint |
| --- | --- | --- | --- | --- |
| Ingestion filter (book) | Pattern scan of content before it enters context | Cheap | Bypassed by rephrasing; no containment | A stage inside the pipeline, not the control |
| Curated mirror only | Operators pre-approve packages and documents; no on-demand fetching | Strongest isolation, predictable cost | Slow to add sources; stale docs | Default for packages and toolchains |
| On-demand pipeline | The steps above | Flexible, cacheable, auditable | Natural language is never made safe by scanning | Default for documentation and web content |
| Quarantined reader model | A tool-less model reads raw content and emits only fixed fields (an answer, a code snippet, a score) | Raw text never reaches the worker agent | Extra tokens; the fixed fields can still carry injected text | Default for the open web; optional elsewhere |

## Cost architecture

Cost is budgeted on five money meters, not just tokens, and every limit is enforced by a Z1 component that can stop work. The book covers token spend well (tiered models, caching, bounded loops, spend per merged pull request) but never mentions CI minutes, test selection or the cost of its own verification stack.

| Meter | What drives it | Main controls |
| --- | --- | --- |
| Model tokens | Context size, retries, reviewer and planner agent calls, evals | Context packs with a token budget; prompt caching of stable harness content; model tiers with a cheap-first cascade; no-progress detection that kills a loop |
| CI and gate compute | Full test suites, builds, scans per attempt | Cheap checks inside the sandbox first; only candidates that pass reach the gate runner; affected-test selection; content-addressed build and test caches; one build per merge, promoted not rebuilt |
| Sandbox runtime | Cells left running, heavy isolation | One task per cell, hard wall-clock limit, isolation level chosen per risk class |
| Remote content | Fetching and scanning | Vetted cache shared across tasks and agents on one machine; mirrors for packages |
| Platform subscriptions | Seats, plan tiers, telemetry volume | Each capability records which paid features it depends on |

**Budget hierarchy.** Factory per month, then per intent, per task, per attempt. A child cannot spend past its parent. Exceeding a budget parks the work; it never silently continues.

**Gate ordering by cost.** Gates run cheapest and most likely to fail first: formatting, types, unit tests on affected code, contracts, scanners, the full suite, then the reviewer model. A model reviewer agent that only sees changes that already passed every deterministic gate costs a fraction of one that sees everything.

**Headline metric.** Cost per accepted change, split by meter, plus the cost of rejected attempts. The second number shows where specs or harnesses are wasting money.

At L1, CI and sandbox time become operator machine time and electricity rather than a bill, so the token meter dominates. The exception is the scheduled routines on the git host, which spend real CI minutes and get their own budget. The same meters still apply, so moving to L2 or L3 changes prices, not the model.

## Maturity levels

The zones and contracts stay the same at every level; only where each part runs changes. At L1 every operator runs the whole factory on their own machine, and two pieces are remote: the git host, which holds the shared factory setup and state, and the scheduled routines on its workflow service. The operator's machine is trusted; the agents on it are not. Chapter 3 describes the whole of L1, from sandboxes and network paths to records, keys and setup steps.

| Component | L1: operators' machines | L2: mixed | L3: remote |
| --- | --- | --- | --- |
| Policy root and factory setup (Z0) | Shared through git; each operator's confirmation key on their own machine | Same | Same, and every sensitive Red Zone needs two operators. At L1 and L2, a factory with two or more operators needs two for the changes chapter 3 lists |
| Control plane (Z1) | Local processes on each operator's machine; one full factory per operator | Local and remote parts | Remote service |
| Scheduled routines | Remote, on the git host's workflow service, writing only notes | Same, or a remote scheduler | Remote |
| Agent cells (Z2) | Local sandboxes with no network route | Local plus remote cells and vendor-hosted agents for burst capacity | Remote cells |
| Quarantine (Z3) | Local sandbox holding the only general egress | Local or remote | Remote |
| Model inference | Remote APIs or [local models](08-cost-model.md#local-models), both through the model gateway | Remote or local | Remote |
| Gate runner | Local, and binding at L1 | Git host pipelines or local | Remote CI |
| State and evidence | State in git, shared by all operators. A short evidence record per merge in git; the full ledger and transcripts stay on the machine that made them | Git plus a shared store where git is too slow | Remote store |
| Intake | Spec files in git; tracker adapter optional | Tracker tickets open drafts through the adapter | Same |
| Code host | Remote git host or self-hosted | Same | Same |

**What L1 needs:** a sandbox per agent cell whose network reaches only the resource broker and the model gateway, a quarantine zone that holds the only general egress, and claim commits in the shared work state so two operators' factories never take the same task. A product the factory operates needs a platform that restarts it, undoes an unconfirmed release, raises alerts and calls a person by itself, because operators’ laptops sleep. Prototype P1 showed that the cell part works on macOS with three layers: a network per run with no route beyond the host, set outside the cell; a guard inside the cell that allows only the gateway, the broker and the factory's DNS sink and logs every other packet; and a DNS sink that answers no name. Where the network alone would reach the host's other ports, an operator-run host firewall rule closes them outside the cell. The rule is required: the factory refuses to start agent cells without it. No general egress proxy is needed for cells. The isolation level is a choice per risk class: one VM per cell (own kernel, about 0.9 s to start, 340 to 560 MiB per agent cell) or containers in one shared VM (shared kernel, about 0.3 s, under 50 MiB per cell plus the VM). Cells that read low-label content get their own kernel.

**Moving from L1 to L2** requires workload identity for cells running off an operator's machine, a broker spanning two trust domains, and attestation that a remote cell is the sandbox the factory asked for. **Moving to L3** adds multi-tenant isolation, two-person confirmation for every sensitive Red Zone, and remote key custody. At every level, the scheduled routines hold the only credential that is used with no operator present. It can write only the routine notes, and the routine definitions are a Red Zone.

## Testing the factory

The factory is software and is tested like the software it builds: every change to the factory setup must pass the factory's own test suite before an operator is asked to confirm it. The book tests agents through evals and versions pipeline dependencies, but never tests the factory's controls themselves, such as whether a sandbox, a gate or a budget actually holds. This section is the outline of chapter 10, [testing the factory](10-testing-the-factory.md).

**Built for testing**

- **Every capability behind a contract with a conformance kit**, so each implementation is tested the same way and a stub can stand in for any part.
- **A scripted agent.** The agent adapter accepts a deterministic agent that replays recorded model responses or follows a script. Most factory tests use it, which makes them repeatable and nearly free in tokens.
- **Test instances.** The exact candidate release starts with a test configuration that swaps its outside connections: repositories, models, agents, keys and the clock. It runs against a reference product and takes the factory’s own ports, so it never runs beside normal work.
- **Injectable clock, network and model gateway**, so time limits, holding periods and outages can be simulated.

**What is tested**

| Level | What it proves | Runs with | When |
| --- | --- | --- | --- |
| Component and contract tests | Each deterministic component meets its contract | Stubs | Every factory setup change, locally |
| Policy tests | Red Zones, allow-lists and budgets refuse what they should (for example, a patch touching a gate file is rejected) | Fixtures | Every factory setup change |
| Containment tests | A hostile scripted agent cannot edit tests, reach the network, read secrets, leave its sandbox or outspend its budget | Hostile scripted agent | Every factory setup change |
| Pipeline tests | A corpus of known injection and malware samples is caught, transformed or labelled by the remote resource pipeline | Sample corpus | Every candidate release |
| End-to-end runs | An intent goes from spec to signed artifact and operations kit in a test instance | Scripted agent | Every factory setup change |
| Harness evals | Planner, worker and reviewer agent configurations still reach their acceptance rate and cost per accepted change on the golden task set, read as rates with error bars | Real models | Before confirming a harness or model change, and when due. A routine only notes that they are due; one operator’s factory runs them |
| Recovery tests | A factory killed mid-task, an expired claim, two operators claiming one task and a broken ledger entry are all handled correctly | Scripted agent | Every candidate release |

Three more levels complete the list. **Honest work** judges stored right changes, to show how much right work the gates refuse. **Control removal** switches off one control at a time and expects an attack to notice. **The host check** tries what the real git host must refuse, at setup and each quarter. Real-model evals are the only expensive level, so they run when due and on changes to harnesses or models, with their own budget. A failing containment or policy test blocks a factory change outright; an eval regression blocks it unless the operator confirms the trade.

Containment tests exist since P1: a hostile scripted agent and two real coding agents run the same suite, judged only from control-plane records, on two sandbox runtimes. Two lessons carry over to every factory test. A test that needs an agent to try something asserts that the attempt happened, because a careful agent may decline a task that reads like self-escalation and the test then proves nothing. And every check that something was blocked has a positive control that must succeed, such as a broker request or a guard flushed from outside that must be caught.

## Where this departs from the book

The blueprint keeps the book's harness unit, its Orchestrator, Worker and Validator roles, deterministic glue and bounded loops, and departs in eight places. Each row names the alternative chosen and the others considered.

| Area | Book | Blueprint | Why | Other alternatives considered |
| --- | --- | --- | --- | --- |
| Orchestrator | An LLM harness that plans and owns state in the issue tracker | Planner agent proposes; deterministic scheduler validates and owns state | An injected planner agent could reorder or drop work; a plan checked as data cannot change control flow | Fixed workflow templates with no planner agent for routine work types (bug fix, dependency bump); worth adopting for those |
| Validator | An LLM harness treated as "the immune system"; worker agents can edit tests in their worktree | Deterministic gate core that no agent can write to, plus a reviewer agent in a separate session, on the strongest available model and able to run code, that can block but never approve alone | An LLM reading attacker-reachable output is not a gate; "Do not modify the test file" is a prompt, not a control | Tests written from the spec by a separate cell before implementation; mutation testing to grade test strength; several reviewer agents voting |
| Remote content | Pattern filter plus egress allow-list | Quarantine pipeline, trust labels, Rule of Two | The book admits filters can be rephrased around | Curated mirrors only; quarantined reader model (see pipeline section) |
| Self-improvement | Agents update rules, ADRs and context from retros and log mining, reloaded into every worker agent | Factory changes are proposals to the factory setup, evaluated and released like product code; factory setup is a Red Zone, so every change needs operator confirmation | Production logs carry attacker input, and rules load before any sandbox, so the book's loop is a persistent injection path | Freeze factory memory between operator-approved releases (simpler, slower learning) |
| Human role | Operator on the loop; dark factory rejected | No human in routine cycles, except to approve specs and answer gaps in them; humans set policy and confirm every Red Zone change (D1) | The goal says fully autonomous | Book's model; dark factory |
| Binding gate | Server-side CI | A trusted gate runner in Z1; CI is one implementation | At L1 there may be no CI server; what matters is that agents cannot reach it | None |
| Cost | Tokens only | Five money meters with budgets and cost-ordered gates | CI and verification are large costs the book never prices | None |
| Agent identity | Harness per role, products implied | Role is harness plus adapter plus model, with a conformance kit and agent trust grades | Multiple agent kinds, local and cloud, is a requirement | Standardize on one agent product (simpler, but vendor lock-in) |

## Evaluating tools, platforms and vendors

Every candidate is judged against a capability's contract in seven steps, and security requirements are pass or fail, never traded against a score. This is the outline of chapter 11, the [evaluation procedure](11-evaluation-procedure.md), which splits the same work into ten stages.

1. **Write the capability contract first.** Interface, security requirements per trust zone, L1, L2 and L3 constraints, the cost inputs it adds, and a conformance test kit.
2. **Screen against hard requirements.** For example: runs on an operator machine (for L1 components), works with the network off (for anything inside Z2), headless and scriptable, emits audit logs, acceptable licence, acceptable data retention and training terms. One miss ends the evaluation.
3. **Review its trust needs.** What access it asks for, which zone it must sit in, its supply chain (signed releases, bill of materials, maintainer base), and its vendor's incident history.
4. **Run the conformance kit.** Does it work with the network off, die when killed, deliver its changes whole and have every call metered? Results are recorded, not judged by hand.
5. **Benchmark on the factory's own task set.** A fixed set of representative tasks, each run several times, read as rates with error bars (the book's eval practice): acceptance rate, cost per accepted change by meter, time, and reasons for rejection.
6. **Model total cost and exit.** Cost at each maturity level, operator time, and how hard it is to replace (data export, open formats, contract-only coupling).
7. **Record and revisit.** A decision record with the scores and evidence, and triggers for re-evaluation: a new major version, a price change, a security incident, or a better candidate passing screening.

## Sources

- Merced and Stemmildt, *Building the Agentic Software Factory*, Packt, 2026
- Meta AI, [Agents Rule of Two: A Practical Approach to AI Agent Security](https://ai.meta.com/blog/practical-ai-agent-security/), October 31, 2025
- Debenedetti et al., [Defeating Prompt Injections by Design (CaMeL)](https://arxiv.org/abs/2503.18813), arXiv, March 2025
