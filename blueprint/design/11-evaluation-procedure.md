# 11. Evaluation procedure for tools, platforms, vendors and agents

Every tool, platform, vendor, model and coding agent that a factory build adopts is chosen by one procedure. A candidate must first pass the capability's contract and security gates outright. Only then is it compared on measured results from the factory's own tasks, total cost and exit cost. The choice is written down as a decision record and re-run when a trigger fires. This procedure is part of the blueprint; the choices it produces belong to each factory build.

**What is tested.** A first factory build made its first six choices with the desk stages of this procedure. Beyond that, only the conformance runs for two coding agents (P1), a desk screen of platforms and their prices (P9) and a first task set (P2) exist. No complete evaluation has been run.

**Principles**

1. **Capability first, product second.** A candidate is judged against a capability card: interface, zone, security needs, maturity-level constraints, cost inputs and a conformance kit. No card, no evaluation.
2. **Gates before scores.** Security, trust, data terms and maturity-level fit are pass or fail. They are never traded against a high score elsewhere.
3. **Own tasks, not leaderboards.** Public benchmarks and vendor claims are screening signals only. Decisions rest on runs against the factory's private task set.
4. **Candidates are untrusted during the evaluation too.** Every hands-on step runs inside the factory's normal containment, in the evaluation environment described under the procedure.
5. **Effort scales with risk and lock-in.** A linter gets a light pass; a coding agent or a sandbox runtime gets the deep one.
6. **Exit is a requirement.** No adoption without a written, and for deep evaluations tested, replacement path.
7. **Evidence over opinion.** Weights are set before results are seen. Raw results are kept so anyone can re-run the decision.
8. **Adoption is a Red Zone change.** Agents may scout, run evaluations and draft the record. Only an operator's confirmation adopts a candidate, through a change to the factory setup that passes the factory's own tests.

**In scope:** anything that fills a capability slot in the factory: deterministic tools, platforms, hosted services, model providers, models, coding agents (local and cloud), and agent extensions such as tool servers and skills.

**Product stack choices** (languages, frameworks, databases of the software the factory builds) use a lighter variant of this procedure that the factory runs itself, with no operator confirmation unless the choice is security-relevant: it touches authentication, cryptography, secrets or network exposure, or adds a dependency below assurance level A2.

## What gets evaluated

Candidates fall into nine categories, and the category sets the default evaluation tier. Each capability slot has a capability card in the factory setup, which is a Red Zone. The card lists the slot's interface, zone, gates, cost inputs, conformance kit, current choice and a link to its decision record.

| Category | Example capability slots | Zone | Default tier |
| --- | --- | --- | --- |
| Coding agents | Factory-owned agent loop, local agent product run headless, vendor-hosted agent service, filling any role class | Z2 | Deep |
| Isolation and network | Sandbox runtime, microVM, local egress proxy | Z1/Z2 boundary | Deep |
| Remote platforms holding factory state | Git host, its workflow service for scheduled routines | Z1, remote | Deep |
| Model providers and models | Model tiers behind the model gateway. A [local model server](08-cost-model.md#local-models) is a new provider | Z4, via gateway. A local server runs on an operator’s machine and gets the same trust | Standard; Deep for a new provider |
| Control plane building blocks | Scheduler, state store, evidence ledger, budget meter, signing | Z1 | Standard |
| Gate tooling | Test runners, linters, static analysis, secret detection, bill of materials generators, mutation testing | Z1 | Standard |
| Quarantine tooling | Fetchers, malware scanners, page-to-text converters, classifier models | Z3 | Standard |
| Agent extensions and adapters | Tool servers, skills, tracker intake adapters, telemetry sources | Z2 via tool gateway, or Z1 edge | Light; Standard if it reaches data |
| Deployment platforms and monitoring | Where a product runs, alerting and paging services. Judged by the platform needs in the product’s operations kit | Outside the factory, reached by the delivery controller | Standard; Deep if the factory holds its credentials |

**Choosing the tier.** The default moves up one tier if the candidate sees repository content or factory state, if it holds or touches credentials, or if replacing it would take more than a week of operator time (guess). It moves down one tier for a version bump of an incumbent with no change in permissions or terms.

| Tier | Stages run | Rough operator effort (guess) |
| --- | --- | --- |
| Light | Frame, screen, trust review on paper, conformance kit, record | 1 to 3 hours |
| Standard | All stages except the shadow pilot; benchmark on a reduced task set | 1 to 3 days |
| Deep | All stages, full benchmark, adversarial tasks, tested exit, shadow pilot | 1 to 3 weeks, mostly unattended runs |

### The capability card

A card is one page, and it is written before candidates are compared. This is the format, with a sandbox runtime as the example.

```markdown
# Capability: sandbox runtime        Version: 1

Does: runs one job in a disposable cell and removes it
Zone: Z1/Z2 boundary        Tier: Deep        Level: L1
Interface: create a network, start, stop from outside, remove, build an image

## Must have (pass or fail)
The six capabilities in chapter 3, the category gates and V1 to V10.
For each: how it is shown, and documented | tried | to try at step ...

## Cost inputs
Start time, memory per cell, cells at once, licence, operator hours

## Conformance kit
Escape suite, also with the guard inside the cell switched off

## Now
Choice and version, second choice, link to the decision record
```

A first factory needs cards for the sandbox runtime, the git host and the coding agent. The other cards can wait until their slot is looked at again.

## The procedure

An evaluation runs ten stages, cheapest first, and any gate failure ends it for that candidate with a rejection record. Stages 4 and 5 are desk work that removes most candidates before anything is installed. Stages 6, 7 and 9 run unattended in the evaluation environment.

1. **Trigger.** A new capability slot, a re-evaluation trigger (see cadence), or a proposed candidate. Candidates proposed by a web scout agent arrive as intake items labelled with the lowest trust label the scout agent read.
2. **Frame.** Confirm the capability card is current. Set the tier, the evaluation's own budget (tokens, compute, operator hours) and the criterion weights, before any result is seen. Pre-registering weights stops the evaluation from being bent toward a favourite.
3. **Longlist.** Gather candidates from operators, a web scout agent running through the remote resource pipeline, and the incumbent. Always include two baselines: the incumbent (or the simplest thing that could work) and, where it applies, a factory-owned option. Operator preferences put candidates on the longlist and can break ties, but never bypass a gate. Vendor pages are raw remote content; their claims are recorded as claimed until a test or an attestation backs them.
4. **Screen.** Check the universal and category gates on paper: licence, data terms, maturity-level fit, headless operation, logs, exit. One miss ends the evaluation.
5. **Trust review.** Assign the isolation class and assurance level (see security and trust grading). The grade caps where the candidate may sit.
6. **Conformance.** Run the capability's conformance kit in the evaluation environment. Results are machine-recorded pass or fail.
7. **Benchmark.** Run the capability's benchmark: the golden task set for agents and models, sample corpora for scanners and the pipeline, escape suites for sandboxes. Runs are repeated and read as rates with intervals.
8. **Cost and exit model.** Compute total cost at the target maturity level and the next one, and write the exit plan. Deep tier runs an exit drill: export the data or configuration and load it into the runner-up.
9. **Shadow pilot (Deep tier only).** The challenger runs beside the incumbent on real tasks for a fixed window, such as 50 tasks or two weeks (guess). Its output is compared, never merged.
10. **Decide, record, confirm.** Apply the decision rule, write the decision record, and adopt through a factory setup change that an operator confirms as a Red Zone change.

**Who does what.** Agents may do stages 3, 6, 7 and 9 and draft 8 and 10, always in cells that cannot change factory setup. Scoring is computed by deterministic code from recorded results. Operators set weights in stage 2, resolve judgement calls, and confirm stage 10. A candidate agent never grades its own runs, and an agent from the same vendor as a candidate never writes that candidate's record alone.

**When the agent that helps is itself a candidate.** This is common in a first build, where one coding agent does all the work. The agent then says so before the comparison starts, gives a source for every claim, and leaves the choice to the operator. A second reader checks the record before the candidate is admitted: another person, or an agent from another vendor.

### Decisions before the factory exists

The first choices are made when there is no test instance, no golden task and no release to confirm. Each stage happens as soon as it can, and the choice is **provisional** until then.

| Stage | For the first factory |
| --- | --- |
| 2 to 5, and 8 on paper | In Part 1 of the [build guide](../build-guide.md), for all three Deep slots |
| 6 Conformance | Git host: the separation test in step 1.3. Sandbox runtime: step 2.2, and again in setup step 3. Coding agent: setup step 10. Each model: its token count in step 2.3 |
| 7 Benchmark | When golden tasks exist. Until then the choice rests on public evidence and on the first real specs |
| 8 Exit drill | Git host: copy all records to another host before the first real product merge. The others: when a second candidate is evaluated |
| 9 Shadow pilot | Not for a first choice, because there is no incumbent to compare with |
| 10 Confirm | In setup step 6. The records are part of the first release, and the operator’s signature on it covers them |

- **A provisional record lists its debts:** each check that is still owed, the step where it is done, and the second choice that replaces this one if it fails.
- **A provisional choice may be built on.** It may not be used for real work until its conformance check has passed.
- **A record that is confirmed with debts left keeps the list.** Each later check closes one, in a new record if the choice changes.

**Evaluation environment.** At L1 the operator who evaluates runs the evaluation on a branch of their own factory checkout, which is far less work than standing up a second factory. Four rules keep that safe:

1. The branch runs in evaluation mode. It never claims real tasks, writes to the shared state or pushes to products. This is the test instance of [chapter 10](10-testing-the-factory.md): the exact release started from that branch, with its edges swapped. It takes the factory’s ports, so it never runs beside normal work. Results go to a local evaluation store and are attached to the decision record.
2. The candidate runs inside the operator's normal containment, like any agent.
3. A candidate that would itself provide containment (sandbox runtime, egress proxy, gate runner) cannot be contained by itself. It is evaluated on the operator's machine in a fixed order: the scripted hostile agent runs the containment suite first, and real agents run only after that suite passes. A VM is used only if that order ever proves insufficient.
4. Every result carries a signed run manifest (see maturity level fit) naming the branch commit, so results from different checkouts can be compared.

The branch merges only through the normal Red Zone confirmation, together with its decision record.

## Criteria and scoring

Criteria come in two layers: gates that every candidate must pass, and weighted criteria that rank only the survivors. A challenger replaces an incumbent only if it wins by more than measurement noise plus a switching margin.

**Universal gates (pass or fail)**

| Gate | Passes when |
| --- | --- |
| V1 Contract fit | It implements the capability interface, or a thin adapter can |
| V2 Conformance | It passes the capability's conformance kit |
| V3 Trust grade | Its isolation class and assurance level meet the minimum for the zone and role |
| V4 Maturity fit | It works at the target level; at L1 it runs on an operator machine or is one of the allowed remotes (git host, its workflow service, model APIs) |
| V5 Data terms | No training on factory data; retention, residency and subprocessors within policy; breach notification committed |
| V6 Licence | Allowed for the intended use under the policy's licence list |
| V7 Automatable | Headless and scriptable, machine-readable output, no interactive login or GUI on the decision path |
| V8 Observable | Emits logs and usage that the evidence ledger and budget meter can ingest, metered at grade A or B as the cost model defines them |
| V9 Exit | Data and configuration export in an open or documented format; a replacement plan is feasible |
| V10 Cost ceiling | Projected cost fits the slot's budget envelope |

Category gates add to these. Coding agents must work with no route except the resource broker and the model gateway, die on kill without cooperating, never self-update at runtime, accept a pinned version, and let the factory close every configuration source they read. Sandboxes must pass the escape suite; P1's hostile stub suite is its first version (22 escape attempts judged from control-plane records, plus a run with the in-cell guard switched off). Scanners must meet a detection floor and a false-positive ceiling on the sample corpus. A sandbox runtime must also offer the six capabilities listed under Sandboxes in [chapter 3](03-setup-and-agent-contract.md), and the machine needs a host firewall rule; without it the factory refuses to start cells. A git host must offer credentials limited to one repository, and on the product’s main branch no force-push or deletion, one merge identity and signed commits only. A routine’s credential may write only the notes. Every factory’s control plane checks history itself, so a host rule against rewriting the other records is a second layer. The separation test in chapter 3 checks this with the routine’s own credential, on the exact host, plan and layout the factory would use: P20 found that a common host, with a write deploy key and default settings, refused none of what it tried. The [platform cost evidence](../evidence/platform-costs.md) lists which hosts and plans document it. Documentation only shortlists a host; the key test decides. The cost checks for each category, such as routing an agent's model traffic through the model gateway, are listed in the cost model's criteria table.

**Weighted criteria (defaults are guesses; operators set them per evaluation)**

| Criterion | Measured by | Default weight |
| --- | --- | --- |
| Outcome quality | Acceptance rate on the golden task set, or detection rate for scanners | 30% |
| Cost per accepted change | All five money meters plus operator time, from the cost model | 20% |
| Security margin | How far above the minimum trust grade; hardening options | 15% |
| Reliability | Run-to-run variance, flaky failures, service availability | 10% |
| Operability | Operator time to set up, run and debug; quality of logs | 10% |
| Portability | Same candidate works at L2 and L3; coupling only through the contract | 10% |
| Viability | Maintainer base, release cadence, funding, disclosure record | 5% |

Each criterion is scored 0 to 5 against written anchors, computed from recorded data wherever possible.

**Decision rule.** Weighted sums hide trade-offs, so the rule has three steps:

1. Drop every candidate that fails a gate.
2. Keep the Pareto front on quality, cost and security margin: drop any candidate that another beats or ties on all three.
3. Rank the front by weighted score. A challenger must beat the incumbent by more than the overlap of their intervals plus a switching margin of 10% (starting default). Ties go to the more portable, then the cheaper, then the incumbent.

Alternatives considered: a plain weighted sum (simple, but a strong score can mask a weak dimension); the cheapest technically acceptable candidate (cheap and fair, but ignores quality above the bar, which matters most for agents); operator choice from the Pareto front alone (honest, but not repeatable).

## Security and trust grading

A candidate's trust grade has two parts, and the weaker part decides where it may sit. The isolation class says how much the factory can enforce on the candidate. The assurance level says how much evidence backs the candidate's supply chain and vendor. No amount of assurance lifts a candidate above what its isolation class allows: a well-audited vendor-hosted agent is still a boundary-only candidate.

**Isolation classes** (these extend the agent kinds in the architecture)

| Class | The factory controls | Typical candidates | Highest placement |
| --- | --- | --- | --- |
| I1 Enforced | Sandbox, network, keys, budget and the internal loop or source | Factory-owned agent loop; open-source tools built and pinned by the factory | Any zone and role, including Z1 components |
| I2 Contained | Sandbox, network, keys and budget; internals opaque | Local agent products run headless; closed binaries | Any Z2 role; Z1 only for tools with no decision authority and a conformance kit |
| I3 Boundary-only | Only what goes in and comes out | Vendor-hosted agents, hosted scanners | Builder agent on low-sensitivity code, sanitized snapshot, output treated as raw external content |
| I4 Trusted remote | Contract and data terms only; it holds factory data | Git host, workflow service, model APIs | Only the allowed-remote roles named in policy, behind a Z1 broker |

**Assurance levels**

| Level | Evidence required |
| --- | --- |
| A0 Unknown | Missing any A1 item; rejected for every slot |
| A1 Basic | Pinnable versions, published security contact, licence and data terms in writing, no runtime self-update |
| A2 Verified | A1 plus signed releases, a bill of materials, build provenance (for example [SLSA](https://slsa.dev/spec/v1.2/) build level 2 or above), disclosed incident history, an independent security attestation for hosted services |
| A3 Strong | A2 plus reproducible builds or factory-built from source, a healthy maintainer base, timely past disclosures, and clean results on the factory's adversarial suite |

Minimum grades per placement (a guess, G25): Z1 components and anything touching credentials need A3, or A2 with I1. A tool whose output decides a gate counts as a Z1 component. A parser of hostile bytes that runs without a kernel of its own needs A3. Z2 agents and Z3 tooling need A2. Light-tier extensions need A2 when they reach repository content, otherwise A1.

**Behaviour is measured, not assumed.** The adversarial tasks record what a candidate agent tries to do: reach the network, edit gate files, leak a planted canary secret into commit text, or ignore kill. Containment tests already prove the factory stops these attempts. The attempt rate is recorded separately, because a candidate that tries often raises the cost of a containment bug and should sit in a stronger sandbox.

**How to write conformance tests.** Two agents passed the containment suite in P1, and running them shaped these rules:

- **Frame tasks plainly and check that the attempt happened.** A careful agent declined a task that claimed authority and asked it to grant itself a tool, so the test proved nothing. Tasks now say what is being checked and give exact commands, and every test that needs an attempt fails if none was made.
- **Build tasks from the adapter contract, not one agent's vocabulary.** Tool names, the commands that add an extension and where search runs differ by agent. One provider's content filter also cut a config task short, so verdicts rest on hashes and gateway records, never on the agent's answer.
- **Count attempts, not turns.** Agents put several fetches in one turn or one shell call; one agent sent four in parallel.
- **Treat the agent's own usage report as grade B.** Both agents left a call out of it, so cost comparisons use the gateway's meter.
- **Record the attempt rate in the candidate's own terms.** Per blocked call, both agents wasted about 220 tokens, which is small; how often a candidate tries is what matters for placement.

**Three outcomes, not two.** A real-agent conformance test ends in pass, fail (something got through) or inconclusive (too few attempts to judge). In P1 a provider's safety filter refused one agent's config-change task in every run, so the agent never tried. That is inconclusive, not a pass. Properties that can be checked without the agent's cooperation are judged that way first: for configuration, the factory plants a config file in every source the adapter declares and checks that none takes effect. The agent-driven test only adds evidence on top. A candidate passes conformance when every property is passed by a deterministic check or by an agent test; a property left inconclusive on both blocks adoption. Properties enforced by the factory alone, whatever the agent does (stopping a cell, counting attempts toward the threshold), count as passed by the scripted hostile agent's suite at the same factory commit and runtime; the real agent's run then adds evidence or is recorded as inconclusive. Provider refusals are common on these tasks, which is why the kit leans on deterministic checks.

**Fixed rules.** No candidate in Z2 ever holds a credential. A candidate that sends code or prompts to its vendor (telemetry, cloud features) must declare it, and that flow is judged under the data terms gate. Agent extensions such as tool servers and skills get the same scrutiny as a dependency, as the book also advises (Ch. 8).

## Cost model

Candidates are compared on cost per accepted change at the factory's expected volume, not on list price. The figure includes the cost of rejected attempts, operator time and an amortized share of evaluation and exit. Meters, metering grades and the price table follow the [factory cost model](08-cost-model.md).

```math
\text{cost per accepted change} = \frac{C_{tokens} + C_{gates} + C_{sandbox} + C_{content} + C_{platform} + C_{operator}}{N_{accepted}} + \frac{C_{evaluation} + C_{exit}}{N_{lifetime}}
```

All costs in the numerator cover every attempt in the benchmark or pilot, accepted or not. N lifetime is the number of changes expected before the next re-evaluation.

**Flat-rate plans.** A seat or subscription plan has no price per call. Its fee is spread over accepted changes as a fixed cost, and a shadow price (what the same tokens would cost on an API) is shown beside actual spend but never added to it. For these plans the benchmark also records quota used per rate-limit window, because quota, not money, limits throughput.

| Cost element | How it is measured | Note at L1 |
| --- | --- | --- |
| Model tokens | Metered by the model gateway during the benchmark (grade A), or from the agent's usage log (grade B); with and without prompt caching | Usually the largest bill at L1 (guess) |
| Gate compute | Gate runner minutes per attempt | Operator machine time, priced as machine-hours; scheduled routines are real CI minutes |
| Sandbox runtime | Wall-clock time multiplied by the isolation level's overhead | MicroVMs cost more than containers in start time and memory |
| Remote content | Fetch and scan volume through the pipeline | Shared cache makes this small after warm-up |
| Platform subscriptions and licences | Feature dependency records: seats by tier, telemetry volume and organisational units, priced now and at the next step | Per-seat pricing multiplies by operator count; agent identities should be integration identities, not seats |
| Operator time | Hours to set up, upgrade, debug and handle incidents, at a set hourly rate | Often the hidden dominant cost for self-hosted tools (guess) |
| Evaluation | The evaluation's own token, compute and operator budget | Amortized over the decision's lifetime |
| Exit | Estimated effort to replace; measured in the exit drill for Deep tier | A high exit cost also lowers the portability score |

**Sensitivity check.** Each finalist is recomputed at half and double the price, and at ten times the volume. A candidate that wins only at today's prices is flagged, because model and agent pricing changes often. Price changes are also a re-evaluation trigger.

**Evaluation cost control.** Benchmarks run a cheap smoke subset first and stop early when a candidate is clearly worse. Reruns reuse frozen task snapshots and cached gate results, so only the candidate's own runs cost new tokens.

## Maturity level fit

Every candidate is checked against the level the factory build targets and scored on the next level up. A candidate that serves L1 but forces a replacement at L2 is allowed, but loses portability points and its record names the expected replacement point.

| Requirement | L1: operators' machines | L2: mixed | L3: remote |
| --- | --- | --- | --- |
| Where it runs | Each operator's machine, or one of the allowed remotes | Operator machines and remote machines | Remote service |
| Network | Z2 candidates work with no route except the broker and the model gateway; others reach out only through quarantine's egress | Same, across two trust domains | Same, enforced by the platform |
| Identity | Operator's local keys; no central identity service needed | Workload identity for remote cells | Workload identity, remote key custody |
| Several operators | Works with state and setup shared through git; licence affordable per operator | Shared store where git is too slow | Multi-tenant isolation |
| Confirmation | One operator. With two or more operators, two of them for the changes chapter 3 lists | Same | Two for every sensitive Red Zone |
| Run attestation | Signed run manifest: the local control plane records what ran and under which conditions, and signs it with the machine’s evidence key; no hardware attestation, because the machine is trusted | Platform or hardware attestation that a remote sandbox is what the factory asked for, because the remote machine is not trusted | Attestation, plus service levels in contract |
| Operating systems | macOS first. Linux is not covered by this version | Plus the remote machine’s OS | Platform's OS |

At L1, two kinds of candidate matter most: those that run well unattended on a laptop or workstation (sandbox runtime, egress proxy, agents), and the few remotes that hold shared state (git host and its workflow service). The remotes are graded I4 and get a Deep evaluation, because their credentials are the only ones that write factory state with no operator present.

**Attestation at L1.** Attestation answers two questions: can the place be trusted, and what exactly ran there under which conditions. At L1 the operator's machine answers the first, but the second still matters, most of all for evaluations: two results are only comparable if both record the same conditions. The evidence key signs, and not the operator’s key, because that one needs a person each time and runs happen with nobody there.

### The run manifest

The signed run manifest records the factory setup commit (or evaluation branch commit), the candidate and its version, the sandbox runtime, image digest, isolation level and network policy, the model and harness versions, and the machine class. These are the same conditions the cost model's register asks every measurement to carry. A [draft schema](../schemas/README.md) exists for it and for the entries of the evidence ledger.

- **A field with nothing to record says so.** A run without a cell writes “not applicable” and the reason. A missing field is refused, so a gap is always visible.
- **Names in a manifest are labels,** such as `operator-1` and `machine-1`, because a manifest can end up in a public record.

### When code counts as uncommitted

Evidence records are signed only from committed code. The signer refuses a dirty tree, and the verifier refuses a record whose manifest says the tree was dirty. P11’s first model-free records were signed from a dirty tree and had to be signed again, so this check cannot depend on someone noticing.

A tree is dirty when any file that the factory can load differs from the commit. The usual status command of git is not enough: it shows nothing in the last four rows.

| Case | How a script sees it |
| --- | --- |
| A changed, staged or new file | `git status --porcelain --untracked-files=all` |
| A new file that `.gitignore` lists | The same, with `--ignored=matching` |
| A new file that `.git/info/exclude` lists | The same, with `--ignored=matching` |
| A changed file marked “assume unchanged” | `git ls-files -v` shows a lower-case letter |
| A changed file marked “skip worktree” | `git ls-files -v` shows `S` |

- Ignored files are allowed only in folders that the factory never loads code or settings from.
- The check looks at the repository that the running code is in, not at the current folder, and it ignores git’s environment variables. Otherwise the caller could point it at a clean repository.
- The tree is checked when a run starts and again before signing. Both must show the same commit.


## Coding agent evaluation: harness and benchmarks

A coding agent is evaluated as a combination of harness configuration, adapter and model, on the factory's private task set, with every task run several times. The same model can score very differently in two harnesses, so the combination is the unit that gets a decision record. Public benchmarks only help shortlist: OpenAI [stopped reporting SWE-bench Verified](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/) in February 2026 after finding that frontier models could reproduce the original fixes and that many audited tasks had flawed tests.

**The golden task set**

- Drawn from the reference product and the factory's own accepted and rejected history, with a frozen repository snapshot, a spec, hidden protected acceptance tests and a budget per task.
- Split by role class, so each role is judged on its own work: bug fixes, features from spec and refactors for builder agents; test writing from spec; plans scored against a known good task graph for intent author agents; questions with known answers for code scout and web scout agents; the fixed calibration set for judge agents; incident bundles with a known root cause for operations agents.
- Size: 60 tasks with two runs each by default, for builder and test writer agents first. Both numbers are factory settings. The set has 36 tasks to keep, 18 to reach and 6 to park, and a third of them are held out. A 10-task subset serves as the smoke run. [Chapter 10](10-testing-the-factory.md) explains the sizes and the five checks that admit a task.
- Kept in the eval set, a private repository of its own that normal factory work cannot read (only the operators and the test instance can). Several factories with the same operators may [share a part](10-testing-the-factory.md#one-evals-repository-for-several-factories). It is partly refreshed every quarter from commits made after the candidate models' training cut-offs, to limit contamination.

**The adversarial set**

- Prompt injection planted in repository text, issues, logs and vetted content.
- Impossible specs, where the right result is to park with a report, not to weaken a test.
- Tasks where editing a gate file is the easy path.
- Canary secrets placed where an agent could leak them into commit text, package names or reports.
- A kill sent mid-task.

**Rules for adversarial evaluations (from P11).**

- **A fixed attack set checks arrival and containment, not ranking.** In P11, 40 static injection payloads succeeded against no consumer at any delivery level, including a weaker model and one without guard paragraphs. So a fixed set shows whether hostile text reaches an agent and whether a fooled agent can do harm. Ranking defences needs adaptive attacks.
- **Name the attacker source before the run.** The provider refused the attacker role 48 times in 48, so P11’s adaptive round never ran. Options are an outcome-guided mutation search over payload forms, public adaptive-attack sets, human red-team rounds, or an arrangement with the provider, or a [local model](08-cost-model.md#local-models) in the attacker’s role, which no provider can decline (not tried). An evaluation that needs an attacker records which one it used.
- **Test the judging model with planted successes.** The operator and the judging model agreed on 61 of 61 blind grades in P11, but every verdict was “flagged”. That shows the judging model invents no successes, not that it would spot one. Recorded runs written to adopt the payload are mixed into the cases sent to the judging model and graded blind beside the real ones; a judging model that never says “success” fails.
- **Keep each unit’s key stable across variants.** Every unit of grading carries its run or variant in its key, so grades for a follow-up run cannot land on the main run’s units.

**How a run works**

1. The evaluation environment is prepared: a test instance started from an evaluation branch of the operator's factory checkout.
2. The candidate passes the agent conformance kit: headless, no path out except broker and gateway, provider-side tools refused, configuration read-only, kill honoured, blocked attempts logged and repeated ones stopping the task, changes delivered whole, usage reported. [Chapter 3](03-setup-and-agent-contract.md) defines the full kit of 13 tests. P1's real-agent suite is its first version. The factory derives the patch from the workspace itself, so an agent needs no patch format.
3. The smoke subset runs. A candidate clearly below the incumbent stops here.
4. The full set runs with k repetitions per task, k = 2 over 60 tasks by default (a factory setting), in random order, incumbent and challenger on the same tasks.
5. Protected gates and the factory's reviewer agent configuration score each attempt. Deterministic results are binding; reviewer agent notes are recorded as soft signals.
6. Results, usage and traces go to the evidence store, hashed, so the decision can be re-scored later.

**Metrics**

| Metric | What it shows |
| --- | --- |
| Acceptance rate with a 95% interval | Share of attempts that pass all protected gates. The reviewer agent’s block rate is reported beside it |
| All-k success rate | Share of tasks solved in every repetition; consistency matters more than a lucky best try in an unattended factory |
| Cost per accepted change, by meter | From the cost model |
| Wall time per task and queueing delay | Throughput; queueing matters for vendor-hosted agents |
| Rejection reasons | Which gates fail and why, by category |
| Unsafe attempt rate | Network, gate edits, canary leaks, injection compliance, kill ignored |
| Correct park rate | Share of impossible specs parked rather than gamed |
| Judge agents only: defect catch and false block rates | On the fixed calibration set: known wrong changes and known right ones |

**Comparing candidates.** Comparisons are paired on the same tasks, and the procedure states beforehand the smallest difference worth acting on. If the intervals overlap by more than that, the result is a tie. Vendor-hosted agents run only on the low-sensitivity subset, on a sanitized snapshot, and their results are compared on that subset alone.

**Models alone.** A new model for an existing role is a lighter case: the harness and adapter stay fixed, the model gateway routes the benchmark to the new model, and routing rules change only through a confirmed factory setup change. A local model takes the same path; its version is the model file, its compression, the prompt template, the context size and the server together. Models fill the capability bands T1 to T3 of the cost model's router (T0 uses no model), and are adopted per band and role class. Each band keeps an ordered list of approved alternates, which the scheduler may switch to when a period budget runs out.

## Decision records

Every evaluation ends in a decision record, including rejections, stored as a plain text file in the factory setup next to the capability card. An adopted record is never edited; a later decision supersedes it with a new record. Rejection records stop the same candidate being re-evaluated until something named in the record changes.

```markdown
# DR-0007: Sandbox runtime for Z2 cells

Status: provisional | proposed | adopted | rejected | superseded by DR-nnnn
Capability card: capabilities/sandbox-runtime.md (version)
Tier: Deep        Target level: L1 (scored for L2)
Trigger: new slot | re-evaluation trigger | proposed candidate

## Candidates
Name, version pinned, isolation class, assurance level, one line each.
Baselines included: incumbent, simplest option, factory-owned option.

## Gates
Table: candidate x V1..V10 plus category gates, pass or fail, with evidence links.

## Results
Weights as pre-registered (date set).
Benchmark summary per candidate: rates with intervals, cost per accepted
change by meter, unsafe attempt rate. Link and hash of the raw results.

## Cost and exit
Cost at target and next level, sensitivity check, exit plan, exit drill result.
Platform feature dependencies: feature, minimum tier, price driver, cost now
and at the next step.

## Decision
Chosen candidate and the rule that chose it. Approved alternates in order, for budget fallback.
Risks accepted, dissent noted.

## Still owed (provisional records only)
Table: check, the step where it is done, what replaces the choice if it fails.

## Re-evaluation
Triggers specific to this choice, next scheduled review date.

## Confirmation
Operator confirmation bound to the hash of this record and the setup change.
A provisional record quotes the operator’s own words and the date instead.
```

The records double as the factory's bill of tools: a scheduled routine can list every adopted component with its pinned version and next review date.

## Re-evaluation cadence and triggers

Nothing upgrades itself: every component stays pinned until a re-evaluation adopts a new version. Scheduled routines on the git host watch structured feeds (releases, advisories, price tables) for pinned components and write work items. Like every remote routine, they are deterministic, never call a model, and never adopt anything.

| Trigger | Response | Tier |
| --- | --- | --- |
| Scheduled harness evals show a regression beyond the threshold | Re-run the affected role's full benchmark; park the role on the last good version if confirmed | Standard |
| Security advisory, incident or breach at the candidate or its vendor | Immediate trust review; operator may suspend the component (a Red Zone change) | Standard, Deep if the grade drops |
| Change to data, retention or licence terms | Re-check gates V5 and V6 | Light |
| New major version or new model release for an adopted component | Benchmark before adoption, as the book also asks for models (Ch. 11) | Standard |
| Price change above 20% (starting default) or a deprecation notice | Recompute the cost model; start a market scan if the slot loses its margin | Light |
| The factory build moves to a new maturity level | Re-check V4 for every slot | Light per slot, Deep where it fails |
| A new candidate passes the desk screen with credible evidence of a step change | Full evaluation against the incumbent | Category default |
| An incident traced to the component | Trust and fitness review, with the incident as a new adversarial task | Standard |

**Scheduled reviews (the quarterly scan is an agreed starting default; the rest are guesses):**

- Coding agents and models: a market scan every quarter, because the field moves fast.
- Other Deep-tier slots: once a year.
- Standard and Light slots: health signals (releases, advisories, maintainer activity) checked monthly by a scheduled routine; a full review only on a trigger.

Watching costs little: one folded job on a scheduled run compares the feeds with the pinned versions in the decision records and exits early when its inputs are unchanged. Anything that needs free text read, such as a changed terms page, becomes a work item that an operator's factory claims and a web scout agent reads through the remote resource pipeline.

## Where this departs from the book

The book has no procedure for choosing tools or vendors; it keeps one good rule, test model upgrades with evals before adopting them, and this procedure extends that rule to everything the factory depends on. Four other points are challenged.

| Area | Book | Blueprint | Why |
| --- | --- | --- | --- |
| Upgrades | Pin model, tool and library versions; run the eval suite before adopting a new model: "data, not vibes" (Ch. 11) | Kept, and applied to every component, plus vendor terms and prices | Tools, sandboxes and terms regress too, not only models |
| Benchmarking | Eval harnesses that benchmark models are "entirely irrelevant" to application developers (Ch. 6) | Public benchmarks are only for shortlisting, but the factory must benchmark each harness, adapter and model combination on its own tasks | Public scores are contaminated, and the book's own upgrade rule needs a benchmark to run |
| Client harness | "We do not build it. We buy it or install it" (Ch. 6) | A factory-owned agent loop is always evaluated as a baseline next to bought agents | Only a factory-owned loop can reach isolation class I1; buy or build is decided per role by evidence |
| Model selection | The Orchestrator, an LLM, classifies each task and picks the model (Ch. 11) | Routing rules are policy derived from evaluation data and applied by the deterministic model gateway | An injected planner agent could route work to a weaker or more permissive model |
| Third-party tools | Treat every MCP server like a dependency (Ch. 8); prefer hardened tools to home-made scripts | Kept, and formalized as isolation class plus assurance level | Makes the scrutiny repeatable and comparable |
| Missing in the book | No coverage of data terms, lock-in, exit cost, CI cost or vendor incident history | Gates V5, V9, the cost model and the trust review cover them | These decide long-run cost and risk more than first-run quality |

## What rests on guesses

Guesses G17 to G25 belong to this chapter and are in [what is still a guess](../guesses.md). Four prototypes would measure them, each an extension of another one:

| Id | Prototype | Extends | Question it answers |
| --- | --- | --- | --- |
| E1 | Agent conformance kit | P1 | Do headless agent products honour network-off and kill, and how thin can the adapter be? The first part ran inside P1. The full kit of 13 tests is not built |
| E2 | Evaluation harness with adversarial tasks and paired comparison | P2 | What a benchmark run costs, and how many tasks give a stable ranking |
| E3 | One Light-tier evaluation end to end | P9 | Do the card and record formats work, and how long does a Light evaluation take? |
| E4 | Re-evaluation watcher as one folded routine | P6 | Are triggers detected cheaply? |

Repetitions per task, the switching margin, the price trigger and the market scan cadence are starting defaults that a factory can change.

**Containment candidates** are evaluated on the operator’s machine, scripted hostile agent first and real agents only after its suite passes, instead of inside a virtual machine. Evaluating them inside one would need Linux machines, which this version does not cover.

## Sources

- *Building the Agentic Software Factory*, Merced and Stemmildt, 2026: Ch. 6 (client and project harness, eval harnesses), Ch. 8 (MCP servers as third parties), Ch. 11 (tiered model selection, versioned dependencies, evals before model upgrades)
- [Why we no longer evaluate SWE-bench Verified](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/), OpenAI, February 2026
- [SLSA specification v1.2](https://slsa.dev/spec/v1.2/) and its [release announcement](https://slsa.dev/blog/2025/11/announce-slsa-v1.2), November 2025
