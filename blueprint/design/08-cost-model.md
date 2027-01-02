# 8. Cost model

The factory manages cost the way it manages security: Z1 measures every unit of work at the brokers, agents never report their own spend, and budgets are enforced by components that can stop work. The headline number stays **cost per accepted change, split by meter**, next to the **waste ratio** (cost of rejected attempts divided by total cost).

The main points:

- **Five money meters, one capacity budget.** Model tokens, CI and gate compute, sandbox runtime, remote content and platform subscriptions are priced. The context window is budgeted separately, because it limits quality before it limits money.
- **Platform feature choices carry their price.** Seats by tier, telemetry volume and organisational units are recorded per factory capability, so a design decision shows its platform cost and next price step before it is taken.
- **Flat-rate plans are a first-class pricing model.** This chapter says plainly what can and cannot be measured with them, and the model gateway measures quota per rate-limit window.
- **Model choice is policy, not the planner agent’s call.** A deterministic router sets a floor tier per role class and escalates on failure. The book lets the orchestrator pick the model; here the planner agent can only hint.
- **The git remote is the merge gate.** Claims and merges are enforced by the remote; verification runs on the operator's machine. Remote scheduled routines stay deterministic and never call models. Together this keeps CI minutes to the routines alone at L1.
- **Runaway detection is progress-based and works at several scales:** a single call, an attempt, a task across attempts, an intent, the whole factory, and workflows that trigger each other through commits.
- **Budgets are reserved before work starts,** like a hold on a card. Agents can ask once per attempt for a small, evidence-backed extension.

**What is tested.** P1 measured meter accuracy, P2 the first real prices, and P10 to P12 the cost of remote content. All prices are for small tasks. Runaway detection, budget extensions, cache batching and the routines’ billed minutes have never been measured. The register of measured values is in [measurements](../evidence/measurements.md) and the rest in [what is still a guess](../guesses.md).

## Principles and departures from the book

The book treats cost as token spend and answers it with three controls: a time budget per task, a bounded retry count, and a fresh context per unit of work (Ch. 11, *AgentOps: Cost management* and *Runaway loop detection*). Those controls are kept. The rest of the book's approach is challenged below.

1. **Measure where the money moves, not where the agent says it moved.** Meters sit in the model gateway, gate runner, workspace provisioner and resource broker. A reading from an agent's own log carries a lower trust grade and is reconciled against vendor usage data.
2. **Price the outcome, not the call.** Cost per accepted change is the unit every lever is judged by. A cheaper model that needs three attempts can cost more than a frontier model that needs one.
3. **No model is the cheapest model.** Formatters, codemods, dependency bots and template generators do routine edits at near-zero cost and full determinism. A task goes to a model only when no deterministic tool covers it.
4. **Cheapest sufficient check first.** Gate ordering applies to every meter: run what is cheap and most likely to fail before what is expensive.
5. **Budgets are policy.** Humans set them in Z0. Agents can see their remaining budget, which helps them plan, but cannot change it. The one request they may make is a small extension, once per attempt, described under [budgets](#budgets-enforcement-and-runaway-detection).

| Book's position | Challenge | Blueprint position |
| --- | --- | --- |
| Cost means LLM tokens | CI minutes, sandboxes and fetching are real bills at L2 and L3, and CI minutes are already billed at L1 for remote routines | Five money meters, including platform subscriptions, plus a context budget |
| Orchestrator classifies complexity and picks the model | The planner agent is untrusted and is paid in the same tokens it allocates; it has an incentive problem and no data | Deterministic router: floor tier per role class, escalation on failure, thresholds tuned from evals |
| Runaway = budget or time exceeded without progress, escalated to a human | Detects late, after the budget is gone; humans are not in routine cycles here | Progress signals kill early; the task goes back to the planner agent with a failure signature; humans only see policy breaches |
| Warm prompt cache for harness, ADRs, schemas | Right, but cache hits depend on scheduling and prompt layout, which the book does not address | Cache-aware prompt layout and scheduler batching by harness |
| Spend per merged PR | Hides waste from rejected attempts | Cost per accepted change plus waste ratio |
| Agentic search (agent greps the repo with its own tool calls) | Accurate but spends tokens on navigation | Hybrid: a budgeted context pack first, agentic search within budget; settle by A/B test |

## Cost meters

Every meter reading is a record in the evidence ledger with a quantity, a unit, a price-table version, a trust grade and a full attribution key. Prices live in a versioned price table in the factory setup, so a vendor price change is a reviewed commit, not a silent drift.

| Meter | Unit measured | Measured at (Z1) | Billed as | Main driver |
| --- | --- | --- | --- | --- |
| Model tokens | Input, cached-input, cache-write and output tokens per call; quota units for flat-rate plans; busy seconds for a local model | Model gateway | Per token, per seat with rate-limit windows, or batch and flex discounts. Machine time for a local model | Context size, attempts, reviewer and planner agent calls, evals |
| CI and gate compute | Runner minutes as billed (after rounding), plus local gate CPU-seconds | Gate runner; git host usage reports for remote routines | Per minute per runner size; free tiers; local machine time | Full suites per attempt, routine cadence, per-job rounding |
| Sandbox runtime | vCPU-seconds, GB-seconds, wall-clock seconds per cell | Workspace provisioner | Local capacity at L1; per-second billing at L2 and L3 | Cells left idle, cold starts, heavy isolation |
| Remote content | Fetches, bytes, scan seconds, cache hits | Resource broker and quarantine pipeline | Egress, scanner licences or compute, mirror storage | Repeated fetches, package installs |
| Context window (capacity, not money) | Tokens in context at each turn, as a share of the model's window | Model gateway | Not billed directly; drives token cost and output quality | Tool output size, long sessions |
| Platform subscriptions | Seats per tier, telemetry volume, organisational units per platform | Telemetry broker for volume; monthly routine reading vendor usage APIs and invoices | Per seat per tier, per GB or metric, per team or workspace | Factory feature choices, number of identities, telemetry volume |

**Attribution key.** Each reading carries: product, intent, plan, task, attempt, cell, call, role class, catalog role, model and tier, harness version, agent adapter, operator, and routine (for remote jobs). A key that does not apply is left out: an intake chat has no task. The [draft schema](../schemas/README.md) of a ledger entry has these keys. It requires an operator or a routine on every reading, and on a model call also the call, role class, model, tier and harness version. This lets the same data answer "what did this feature cost", "which harness wastes most" and "is operator B's machine running more retries".

**Trust grades for readings.** Grade A: the gateway saw the call itself (the agent's model traffic was routed through the model gateway). Grade B: parsed from the agent adapter's usage log. Grade C: estimated from wall clock or vendor invoice only. Agents whose model traffic cannot be routed through the gateway get grade B at best and must be reconciled daily against vendor usage data. Whether an agent supports a routed endpoint is a tool-evaluation criterion.

**Flat-rate plans are allowed.** A seat or subscription plan has near-zero marginal cost until its rate-limit window is exhausted, then work stops or moves elsewhere. The factory supports these plans and is explicit about what it can and cannot measure with them:

| Quantity | Per-token API key | Flat-rate plan |
| --- | --- | --- |
| Tokens per call | Exact, from the model gateway (grade A) | Exact only if the agent's traffic passes the gateway or the agent logs usage (A or B); otherwise unknown |
| Currency per call | Exact, from the price table | Not defined. A shadow price (what the tokens would cost on an API) is an estimate, labelled as such |
| Currency per period | Sum of calls, reconciled with the vendor | The plan fee, a fixed cost spread over accepted changes |
| Quota used and left | Not applicable | Measured where the plan exposes it (response headers, usage endpoint); otherwise inferred from throttling events, with lower confidence |
| Factory-set hard cap | Spend caps at the vendor, per key, project or account, plus the gateway | Only the gateway, and only when traffic passes through it |

**Quota measurement.** The gateway counts calls and tokens per rate-limit window, records every throttling response with its time, and reads any quota data the plan exposes. From that it learns each plan's effective capacity per window, which becomes a measured value with its conditions (plan, client, model, date), and quota headroom becomes a scheduling input. Dashboards show actual spend and shadow-priced estimates side by side and never add them together. A [local model](#local-models) has no price per token either, and is treated the same way.

**Derived metrics.**

- Cost per accepted change, by meter (headline)
- Waste ratio: cost of rejected and killed attempts divided by total cost
- First-pass acceptance rate, by role and tier
- Cache hit rate: cached-input tokens divided by all input tokens
- Escalation rate: share of tasks that climbed the tier ladder
- Cost per intent, and its variance against the forecast from history
- Overhead share: planner agent, reviewer agent, routines and evals as a share of total

## Model tiering per role class

The router is a deterministic Z1 component. It picks a tier from the role class floor, the task's risk class, and the task's history, then escalates one tier at a time on failure. Tiers are capability bands, not products: **T0** no model (deterministic tool), **T1** small and fast, **T2** mid-range, **T3** best available. Which product fills each band, remote or [local](#local-models), is decided when a factory is built, by the [evaluation procedure](11-evaluation-procedure.md).

| Class of agents | Typical roles, all agents | Default tier | Escalation | Why | Batch eligible |
| --- | --- | --- | --- | --- | --- |
| Scout agents | Scout, explorer, dependency mapper | T1, long context | T2 when output fails schema or is too vague for the planner | High volume, read-only, output is tainted and checked anyway | Yes, for background mapping |
| Intent author agents | Planner, backlog writer, spec writer, critic, triage | T3. Triage: T1 | None; already top. Triage: T3 when severity is high | Errors here multiply across every task downstream; volume is low. For small specs P22 found no clear difference between T2 and T3, but the saving is under a dollar a spec. Triage only classifies | Triage only |
| Builder agents | Worker, test writer, refactorer | T0 when a tool covers it, else T2 | T2 to T3 after a failed attempt with a new failure signature | Most tokens are spent here, so the tier choice matters most | No (interactive loop) |
| Judge agents | Reviewer, spec-conformance checker | T3 (best model, separate session) | None | Only sees changes that already passed every deterministic gate, on a small context. A review with a cell costs about $0.08 ([G60](../evidence/measurements.md)), next to $0.11 for a small merged change without review | No |
| Adversary agents | Vuln hunter, red team, fuzz-case writer | T2 | T3 to confirm a finding before it becomes a blocking issue | Scheduled and periodic, so a period budget caps them | Yes |
| Operations agents | Incident diagnoser, runbook drafter | T1 | T3 when severity is high | Simple incidents match a known runbook; diagnosis is reasoning | No |

**Escalation ladder.** A failed attempt gets one more try at the same tier, with the gate’s report, when the report names a fault of form that can be fixed exactly. In P2 the mid tier repaired 6 of 8 such refusals at half the price of the top tier, which repaired 8 of 8. This is provisional: those refusals were nearly all about form, and the sample is eight. Any other failure does not retry at the same tier with the same spec. The router compares the failure signature (gate, test, error class) with earlier attempts. A new signature means the next tier. The same signature twice means the task is wrong, not the model, so it goes back to the planner agent to be split or clarified.

**When a cascade pays off.** Starting cheap and escalating beats starting at the top only when the cheap tier fails rarely enough. With the cost of a full attempt including gates at each tier, and the cheap tier's failure rate:

```math
c_{\text{low}} + p_{\text{fail}} \cdot c_{\text{high}} < c_{\text{high}} \iff p_{\text{fail}} < 1 - \frac{c_{\text{low}}}{c_{\text{high}}}
```

P2 measured a T3 attempt at 2.6 times a T2 attempt (90% interval 2.4 to 2.9), where the price table alone says 2. At that ratio the cascade wins while T2 fails less than about 62% of the time on a task class. T2 failed 17% of first tries, so work starts on T2 for every type P2 measured. A factory with other models puts its own ratio in the formula. Cost per attempt must be measured, not taken from list prices, because a cheaper model often takes more turns and more tokens. These figures hold for small tasks and for the models P2 used.

**Alternatives considered.**

| Approach | Pros | Cons | Verdict |
| --- | --- | --- | --- |
| Orchestrator picks the model (book) | Uses the planner agent’s understanding of the task | Untrusted, unmeasured, and the planner agent can talk itself into the expensive tier | Planner agent may hint; router decides |
| Static tier per role | Simple, predictable | Overpays on easy tasks, underpowers hard ones | Used as the floor |
| Cascade on failure | Pays for capability only when needed | Wastes the cheap attempt when it fails often | Default for builder agents |
| Learned router from eval and production data | Best fit once data exists | Needs volume; a model in the routing path is another untrusted input | Later: thresholds tuned from data, router stays deterministic |
| Best model everywhere | Fewest attempts, least tuning | Highest spend on scout and triage agents, where it buys little | Fallback for intent author and judge agents only |

**Model upgrades** follow the book: pin versions and run the eval suite before adopting a new model. Cost per accepted change is one of the gates of that eval, so a new model that is better but triples cost is a visible policy choice, not an accident.

## Local models

A factory can run any of its tiers on a model of its own. To the rest of the factory, a local model server is one more provider behind the model gateway. Cells still reach only the gateway, and the router, the budgets and the admission rules stay as they are.

**None of this has been built or measured.** Every agent in a prototype’s cell used a remote model. A local model did [write part of two prototypes](../build-guide.md#if-a-local-model-writes-the-code), outside a factory and without a gateway. The values are guesses G106 to G108, and prototype P28 would measure them.

### How it is connected

- **The server is outside every cell.** Cells rarely get access to the hardware that makes a model fast. It runs on the operator’s machine or on another machine that the operators run and keep secure.
- **Only the gateway can call it.** It listens where a cell cannot reach it, and it asks for a token that only the gateway has. The scan in setup step 4 includes its port. A link to another machine is encrypted.
- **The gateway passes model calls and nothing else.** Many servers can also load models, change settings or run tools of their own. Those functions are switched off, or closed at the gateway.
- **It has no way out.** The server gets no route to the internet and does not update itself. It runs in an account that holds no factory keys, because it reads untrusted text all day. At [hardening level](12-hardening.md) H1 it may share the account, as an accepted risk.
- **The model is pinned like any other component.** Its files come in through the quarantine pipeline and are recorded by hash, in a format that holds data and no code. Adding one is a change to the factory setup, so an operator confirms it.
- **Its output is as untrusted as any model’s.** It is private, and that says nothing about whether it is right.

### Which tier it gets

A local model enters a tier by its results, and not because it is cheap or private. What qualifies is the exact combination: model file and its compression, prompt template, context size, server version and settings. A change in any of them is a new model.

1. It passes the conformance tests that a [change of model](03-setup-and-agent-contract.md#conformance-kit) asks for, with the agent that will use it.
2. It runs the golden tasks of each role it should fill, as [chapter 11](11-evaluation-procedure.md#coding-agent-evaluation-harness-and-benchmarks) describes for a model alone.
3. For the reviewer agent, it passes the calibration set.

A new factory has no golden tasks yet. Until it has, use this order:

| Role | Local model from the start? | Why |
| --- | --- | --- |
| Scout and triage agents | Yes | A script checks the form of the answer, and an error costs a retry |
| Builder and test writer agents, first try | Yes, at R0 and R1 | The gates judge the result, and a failed try moves to the next tier. Watch how many tries fail |
| Spec chat, critic, planner | Only if it is the best model you have | A mistake here multiplies through every later task |
| Reviewer agent | Only if it is your strongest model and passes the calibration set | The rules in [chapter 5](05-gates-and-learning.md#model-rules) do not change for a local model |
| A second reviewer agent session, added to the required ones | Yes | It can only block. A model from another family may see what the first one misses. Count how often it blocks right work |

A factory may run every tier locally. Then the best local model is its T3, and it gets no exception from any limit.

### What it costs

**The price per token is zero, and the machine is the limit.** So a local model is measured in tokens and in seconds that the server was busy.

- **The gateway counts.** It records the tokens that the server reports for each call. No bill exists to compare them with, so a script counts a sample of calls again with the model’s own tokenizer. The two must agree within 2% (guess G108). Then the reading is grade A.
- **The money is machine time.** The price table can hold a price per machine-hour for power and wear. Zero is allowed, if the record says so. What the same tokens would cost remotely is a shadow price, shown beside the spend and never added to it.
- **Every budget still applies, in tokens and time.** A runaway agent on a free model costs no money and blocks the machine for everyone. An attempt has the same token limit and the same clocks, and the period budget of a local tier is in hours.
- **Compare tiers on more than money.** At a price near zero, the formula for the cascade always says “start locally”. So add what a failed try really costs: the gates, the review, and the waiting time.

**Capacity is shared.** The model takes memory that cells need too, and calls that run at once slow each other down. The scheduler gets a limit on calls at once per local model, next to its limit on cells (guess G107). Waiting in the server’s queue is not a sign of a runaway, so the clock for model waits starts when the server begins to work. A model that is not loaded yet gets its own, longer limit.

### When it stands in for a remote model

- **When a budget runs out or a provider is down,** the scheduler may switch to a local model that is approved for that role. The reverse holds too.
- **Data classes come first.** Private data that never leaves the machine is the strongest reason for a local model, and policy can allow Restricted content to a local model only. Then no outage and no budget may move that task to a remote one: it waits. Secret content goes to no model at all.
- **It does not replace the shared limits.** Each operator’s machine has its own capacity, so budgets in hours are per machine, while budgets in money stay shared.

| Alternative | Verdict |
| --- | --- |
| Cells call the local server directly, since it is free | Refused. The gateway is where calls are counted, limited, stripped of tools and recorded |
| A local model as a tier of its own, below T1 | Refused. Tiers are bands of ability, and a good local model may belong in a higher one |
| Local for everything private, remote for the rest | A sound policy for a factory with Restricted data. It is a choice and not a default |

## Context window budgets

The context assembler in Z1 builds each cell's starting context as layers with a token budget per layer, and the model gateway enforces a ceiling during the session. The ceiling is set well below the model's advertised window, because answer quality drops on long contexts before the window is full. The exact ceiling is a guess to measure.

| Layer | Contents | Budget rule | Cache behaviour |
| --- | --- | --- | --- |
| 1. Stable prefix | Factory rules, role harness, tool definitions, house style | Fixed per harness version; reviewed when it grows | Cached; identical bytes across all cells of that harness |
| 2. Product prefix | Canonical ADRs, schemas, repo map | Fixed per product revision | Cached; changes only when the product's main branch moves |
| 3. Task pack | Spec, plan step, likely files, failing tests | Per role budget (guess: builder agents 20 to 40k tokens, reviewer agents 10k for a test change and the diff plus 10k for a build) | Not cached |
| 4. Working memory | Tool calls and results during the session | Grows until the ceiling | Not cached |

**Rules the gateway and tool layer enforce.**

- **Prefix bytes are frozen.** No timestamps, task ids or random ordering in layers 1 and 2. One changed byte early in the prompt turns every later cached token into a full-price token.
- **Tool output is capped at the source.** Test runs return failing tests and a bounded log excerpt; file reads return ranges; search returns paths and line numbers first. The full output is kept in the cell for the agent to page through.
- **Ceiling reached means restart, not compaction.** At the ceiling the session ends with a structured handoff note, and a fresh cell starts from layers 1 to 3 plus that note. This is the book's fresh context per unit of work, made mechanical. The handoff note is agent output, so it is tainted and checked against a schema like any other proposal. Model-driven compaction inside the session is the alternative; it is cheaper to build but harder to audit.
- **Turn ceiling as well as token ceiling.** A session that hits its turn limit is treated as a no-progress signal (see runaway detection).

**Scheduler batching for cache hits.** Provider caches expire after minutes to hours, depending on the vendor (5 minutes to 1 hour is common for explicit caches, per the [cost-levers survey](https://www.developersdigest.tech/blog/how-to-cut-llm-api-bill-2026)). Cached input is usually billed at 2% to 10% of the normal input price, and some vendors charge a 1.25x to 2x premium to write the cache. The scheduler therefore groups ready tasks that share a harness and product revision and runs them back to back, so the prefix stays warm. This is a lever the book does not mention and one only a factory has.

**Context pack versus agentic search.** The book prefers agentic search: the agent spends its own tool calls to find what it needs. That is accurate but spends tokens on navigation, and every file read lands in working memory. A precomputed pack is cheap but can miss. The blueprint starts with a pack plus a repo map and allows agentic search within the session budget. Which mix wins is measured, not assumed (prototype P3).

## CI/CD minutes

The target is **no billed CI minutes per accepted change at L1**, plus a fixed, small monthly allowance for scheduled routines. Everything an attempt needs before that runs inside the sandbox or on the operator's local gate runner, where it costs machine time instead of minutes.

**Where CI work runs at L1.**

| Work | Runs on | Billed minutes | Notes |
| --- | --- | --- | --- |
| Fast checks during an attempt (format, types, affected unit tests) | Sandbox | None | The agent runs them itself; results are advisory |
| Protected gates per candidate (full affected suite, contracts, scanners) | Operator's local gate runner (Z1) | None | Results bound to patch hash, base and gate-set version |
| Merge | Integrator (Z1) on the operator's machine pushes a signed merge commit; the git remote enforces | None | See *Merge gate* below |
| Scheduled factory routines | Git host's workflow service | Yes | Own budget; deterministic only |
| Release build and promotion | Git host or local, per product | One build per release | Build once, promote the same artifact |

**Merge gate.** The git remote is the enforcer for both claims and merges; verification runs locally, so neither costs CI minutes.

- **Claims.** Picking up a task is a commit to the shared work state. A second operator claiming the same task makes a conflicting commit, the remote rejects the non-fast-forward push, and that operator moves on. The remote's atomic ref update is the lock.
- **Merges.** The protected branch accepts pushes only from the factory's merge identity and only signed commits. The Z1 gate runner on the operator's machine creates and signs the merge commit after every gate passed, recording the gate results bound to the patch hash and base. Each machine signs with its own merge key, listed in the confirmation state, and on the host all of them belong to the one merge identity. A hosted git service cannot check which release a merge was gated under, so every factory checks new merges when it fetches them. On a bad one it sets the pause and builds nothing on top. Cells never hold that key or any push credential, so an agent cannot merge. If the base moved, the push is rejected and the change is rebased and re-gated.
- **Optional referee.** If operators ever need to check each other, a small remote workflow can verify the gate record on each merge, at about one short job per accepted change. Operator machines are trusted, so it stays off at L1 below [hardening level](12-hardening.md) H4. There a stricter form repeats the gates and costs more minutes.

**Two separate states.** The factory’s shared state is two records with separate histories, not one. Each factory chooses repositories or branches for them, as long as the separation requirements in [chapter 3](03-setup-and-agent-contract.md) hold. The confirmation state holds releases, confirmations, revocations and rollback targets, has a closed layout and one writer, and is checked by the verifier on every commit. The work state holds claims, budget holds, work items, the operators’ inbox, the pause file and a short evidence record of each merge. Routine notes are a third record. A routine’s credential can write only the notes, so it cannot confirm, apply, roll back or revoke.

**Every factory’s control plane holds the work state’s rules when it reads.** Most git hosts run no server-side hook, so every factory applies the rules itself. A factory never moves back to an older work-state tip than one it has accepted, and its next write restores a rewound branch with a plain fast-forward. A routine commit counts only if its date sits between the scheduler commits around it, within the allowed clock skew; otherwise it is ignored whole. Factories that have seen the state keep a pause, a live claim and a settled request through a rewind. They cannot help a machine that joins after a rewind, and anyone with push access can still stop every factory reading the state. The host’s ban on force-pushes and deletion helps with both, as a second layer (see Platform and vendor feature tiers). Without it an operator restores the record from any machine’s copy.

Whether a given git host can restrict a branch to one identity and to signed commits without a premium tier is a platform feature dependency to check per host. The two can sit on different plans: P9 found hosts that restrict a branch to one identity for free but charge for the signed-commit rule, or do not document one ([P9 results](../evidence/platform-costs.md)).

**Scheduled routines are deterministic.** A remote routine never calls a model. Claim expiry sweeps, budget roll-ups, dependency and advisory checks, stale-task reaping and telemetry polls are plain scripts. When a routine finds work that needs an agent, it writes a routine note and an operator's factory claims the work. All routines run as one scheduled job, because hosts bill each job as a full minute at least. Routines write only notes: a note takes effect only where the factories’ own records agree with it, and routines never write the confirmation state. A routine’s code comes from the confirmed release, pinned by hash, never from a branch its own key can push: P20 showed that a deploy key on a common host can push changed routine code and workflow files, force-push the work branch and delete it. This keeps remote minutes small and predictable, keeps model keys off the git host, and keeps untrusted agents off a runner that holds repo write access.

**Levers for routine minutes.**

- **Per-job rounding.** Many hosts round each job up to a whole minute. A 10-second check every 15 minutes bills 96 minutes a day, about 2,900 a month, for 16 minutes of real work. Fold small checks into one job, and lengthen cadence.
- **Skip when inputs are unchanged.** Each routine hashes its inputs (work-state head, advisory feed etag, lockfiles) and exits in its first step when nothing changed.
- **Scheduled runs, and events where they fit.** Git hosts' workflow services provide scheduled runs, and they are the default trigger for routines whose work appears with time: claim expiry, budget roll-ups, advisory feed checks, tier-threshold checks. Where a git event creates the work (a push to the work state, a new intake file), trigger on that event and keep a slower scheduled run as a safety net. A scheduled run is billed even when it finds nothing, so cadence is the main lever.
- **Smallest runner, hard timeout, cancel superseded runs.** Every job declares a timeout; a newer run of the same routine cancels the older one.
- **No recursion.** Routines that commit notes must not trigger themselves or each other through that commit. The runaway detector watches run counts per routine (see Budgets).

**Levers for gate minutes, wherever gates run.** Affected-test selection from the dependency graph; content-addressed build and test caches shared across attempts; gates ordered cheapest and most-likely-to-fail first; a candidate reaches the expensive gates only after the cheap ones pass; a merge queue that batches compatible changes into one run when the change rate is high. Rehearsing an operations kit is gate compute too, and runs at release and not per change (time is guess G67).

**Prices move, so the meter cannot assume them.** In 2026 one large host cut its runner prices by up to 39%, announced a per-minute charge for self-hosted runners, and then [postponed that charge](https://github.com/resources/insights/2026-pricing-changes-for-github-actions) with no new date. Self-hosted runners are not automatically free, and the price table must be able to price them.

## Sandbox compute

At L1 sandbox cost is capacity, not money: the operator's machine fits a limited number of concurrent cells (the lower of the policy’s limit and the sandbox runtime’s), and every idle cell takes a slot from useful work. At L2 and L3 the same waste turns into a per-second bill. One set of rules covers both.

- **One task per cell, destroyed at the end.** No long-lived cells; this is a security rule that also caps cost.
- **Three clocks per cell.** A hard wall-clock limit per role (guess: builder agents 30 to 45 minutes), an idle limit (no tool call or model call for a few minutes), and a model-wait limit for calls stuck on a provider.
- **Isolation by risk class.** Low-risk tasks with untainted inputs use lighter isolation; tasks that touch tainted content or run untrusted code get the heavier kind. The heavier kind costs start-up time and memory, so it is spent where it buys safety.
- **Warm images, not warm cells.** Pre-built images per product with dependencies already installed, fed from the vetted package mirror. Cells start from an image; they are never reused between tasks.
- **Concurrency is scheduled, not discovered.** The scheduler knows each operator's cell slots and the model quota headroom, and stops dispatching when either is full. Overcommitting a laptop slows every cell and inflates wall-clock kills.
- **At L2 and L3:** scale to zero, per-second billing, interruptible capacity for evals and adversary agent runs that can restart, and a concurrency cap per product so one large intent cannot starve the rest.

**Remote content** has the same pattern. The quarantine pipeline is expensive per item (fetch, scan, filter, validate), so its output is cached and shared across tasks and agents, keyed by content hash and policy version. At L1 each operator has a local cache. Vetted content is not shared between operators in the first version, because a shared cache is also a shared injection path; P13 measures sharing.

## Platform and vendor feature tiers

Factory features are often bought as platform features, and platforms price them by seat tier, by volume or by organisational unit. So every factory capability records the platform features it depends on and what they cost now and at the next step, and a design or tool decision shows that cost before it is taken. This is the fifth money meter, **platform subscriptions**.

| Pricing shape | Typical examples | What drives cost | Where the factory makes it worse |
| --- | --- | --- | --- |
| Seat × feature tier | Git host plans, issue trackers, chat | Number of accounts times the tier the most demanding feature needs | One feature (merge rules, required approvals by people, audit log, single sign-on) moves every seat to a higher tier |
| Telemetry volume | Observability and log platforms | Ingested and indexed volume, custom metric count, retention | Agents and runaway loops produce telemetry fast; a task id as a metric label multiplies the metric count |
| Organisational units | Teams, projects or workspaces in a tracker; private registries | The structure the factory imposes, such as one team per product | Factory topology pushes into a tier with more teams |
| Accounts for agents | Platforms that bill bot or service accounts as seats | One identity per agent role, which security wants | Least privilege multiplies paid seats |
| Usage add-ons | Storage, large-file bandwidth, scanning add-ons | Usage | Covered by the other meters where they overlap |

**Feature dependency record.** Each factory capability lists its platform feature dependencies: the feature, the minimum tier, the quantity that drives price (seats, GB, teams), and the cost at today's size and at the next step. These records live next to the decision records from the evaluation procedure, so re-evaluating a tool also re-prices the features that depend on it.

**Rules.**

- **Know the step before you take it.** When a platform feature is the only reason for a tier jump, compare it with providing the capability in Z1. Example: merge enforcement through signed merge commits and push restrictions (see the merge gate in CI/CD minutes) instead of a premium merge-rules tier. Factory-owned code is not free either: it must be tested and maintained, so the comparison includes that.
- **Integration identities before seats.** Where a platform offers app or integration identities billed by usage or not at all, agents' identities use those rather than user seats. Whether a platform offers this is an evaluation criterion.
- **Shape telemetry before it leaves.** The telemetry broker in Z1 filters, samples and aggregates before export. Metrics carry low-cardinality labels (role class, tier, product); task and attempt ids go in logs and traces only. Agent session logs belong in the evidence ledger, not in a volume-priced platform. The ledger stays on the machine that wrote it. Only a short evidence record of each merge goes to git, which keeps the storage billed by the git host small.
- **Watch the thresholds.** A scheduled routine compares the drivers (account count, ingested volume, team count) with tier thresholds from the price table and opens a work item before one is crossed. Changing a platform tier is platform setup, which is a Red Zone, so a human confirms it; the cost model gives that confirmation its price.
- **Price the git host’s protections for the work state.** The routine code needs a place that the routine’s credential cannot write (a separate repository, or a branch the host protects). A host that also refuses force-pushes and deletions on the work state adds a second layer behind the factories’ own checks. On a common host with a write deploy key and default settings, P20’s routine key was refused none of these. P9 found that hosts differ: some include this protection for private repositories in the free plan, others sell it per user. A separate repository for routine code needs no paid feature. Branches need fewer repositories but may need a paid plan, so each factory chooses. Workflows stay off wherever agent proposals land. Prices and plans are in the [P9 results](../evidence/platform-costs.md).

Platform subscription cost is mostly read from vendor usage pages and invoices (trust grade C), with grade B where a usage API exists. The telemetry broker's own volume count is grade A and serves as the leading indicator.

## Budgets, enforcement and runaway detection

Budgets nest, are reserved before work starts, and are enforced at four points in the control plane. Runaway detection kills work on lack of progress, well before the budget is gone.

**Budget hierarchy.** Each level is a ceiling for the sum of its children. Humans set the top two levels as policy in Z0; an operator signs each intent’s ceiling with its spec; the scheduler derives the rest from the measured cost of similar past tasks, clamped by per-role limits. An agent’s own estimate is never used as money.

1. Factory period budget, per meter (for example per month)
   1. Product or repository budget
      1. Intent budget (a ceiling the operator signs at intake, next to a forecast for the spec’s size and risk)
         1. Task budget (from the plan, clamped by role limits)
            1. Attempt budget (one cell, one try)
               1. Call budget (max output tokens set from what is left)
   2. Routine budget (remote CI minutes per routine per period)
   3. Eval and adversary agent budget (per period, so they never compete with delivery)

**Intake budget.** The spec chat, its checks and drafts written by agents are paid from their own period budget, because no intent budget exists until a spec is signed. A small spec costs about $0.80 (guess G103; $0.29 was [measured](../evidence/measurements.md#spec-intake) with the chat on T2), more than the $0.11 of a small merged change, so the amount of intake [follows size and risk](04-intake-and-planning.md#how-much-intake-a-spec-gets).

**A new product with no history** is funded in steps. The first step is an amount the operator is ready to lose. It pays for a thin version that works end to end in about 10 tasks (guess), and those tasks supply the prices for the next forecast. Each milestone repeats this. An operator can sign once for “continue while the forecast for the whole product stays under this amount”. Before any prices exist, the factory shows the ceiling and says it has no forecast. [Chapter 4](04-intake-and-planning.md) has the details.

**Reservation.** Before an attempt starts, the scheduler places a hold on the parent budgets for the attempt's ceiling. Spend draws down the hold; the unused part is released when the cell ends. Two parallel attempts can therefore never spend the same headroom, which a check-after-the-fact meter allows. At L1 with several operators, holds live in the shared work state next to task claims, so they need the same commit-based locking.

**Enforcement points.**

| Enforcement point | Soft limit (warn at 80%, guess) | Hard limit (100%) |
| --- | --- | --- |
| Model gateway | Injects a budget note into the next turn so the agent can wrap up | Refuses the call; the cell ends with a handoff note |
| Workspace provisioner | Warns the agent of the time left | Kills the cell at wall-clock, idle or model-wait limits |
| Gate runner | Skips optional gates and records the skip | Rejects the candidate with reason "budget" |
| Resource broker | Serves cache only | Refuses new fetches |
| Provider and host side | Spend alerts | Spend caps, per key where the provider offers it, and git host spending limits: the last line if Z1 itself fails |

**What a provider can cap differs.** Some cap spending per key, others only per project or per account. Where keys or projects can be capped, use one per operator and role class, so the cap can stop one runaway class without stopping the factory. Otherwise put the factory in a project of its own, apart from everything else you use the provider for, with one cap. Then only the gateway can stop a single class. A cap at one provider says nothing about the others, so each paid provider gets one.

### A worked example

This is a month for a factory with one operator, one product and remote models. The amounts are limits and not a forecast.

| Budget | A month | Where it comes from |
| --- | --- | --- |
| Building, reviews included | $70 | About 70 changes at $1 each (guess G110) |
| Intake | $15 | About 15 small specs at $0.80 to $1.00 (guess G103) |
| Tests of the factory | $45 | Two comparisons of golden tasks on the mid tier ($26), a weekly drift check ($7), one full calibration of the reviewer agent ($8), and a little room |
| Operation and incidents | $10 | An amount to lose. Nothing is measured |
| Reserve | $10 | Released by an operator only |
| **The factory stops at** | **$150** | Held by the gateway |
| **The provider stops at** | **$200** | Held by the provider, in case the gateway fails |

| Smaller limit | Amount | Why |
| --- | --- | --- |
| The first spec of a product | $25 | An amount the operator is ready to lose |
| Each later spec | $10, until history gives a forecast | The operator signs it with the spec |
| One try, before there is history | $2 | Afterwards 6 times the median of comparable tries (G53) |
| One day | $20, then the pause is set | Stands in for “three times the usual spend” until there is a usual spend |

**Why $1 when a small change cost $0.11.** That price is from changes of a few files, in small Python and TypeScript codebases, without a review. A review adds about $0.10. The rest is room for a larger codebase, and nobody has measured how much is needed. Replace it with your own median after the first ten changes.

**With local tiers,** the lines for building and intake shrink and gain a second limit in hours. Keep the money that calibration and the remote tiers need.

**Budget extension requests.** At the soft limit an agent may ask once per attempt for a small extension, up to 15% of that attempt's token or time budget (the exact figure is a guess to tune, G7). The request is a structured proposal: an evidence type from a fixed list and references Z1 can check, such as a running test process or the ids of tests that started passing. Free text is recorded but never used for the decision. Z1 grants it only when all of these hold:

1. The evidence checks out against Z1's own records. "Tests are running" is confirmed by the workspace provisioner, and the expected remaining time comes from the gate runner's history for that suite, not from the agent.
2. No runaway signal is active, and the progress trend is positive (more tests passing, diff converging).
3. The parent budgets have headroom, and the hold is extended before the agent continues.
4. No extension was granted earlier in the same attempt.

Every request, its evidence and the outcome go to the evidence ledger. Two rates per harness are watched: how often extensions are granted, and how often an extended attempt still fails. A high first rate means budgets are set too low; a high second rate means extensions are buying waste.

**When a period budget runs out.** The scheduler first switches to a suitable alternative: a model that has passed the evals for that role class and is paid from a budget that still has headroom, such as another provider, a flat-rate plan with quota left, or a lower tier where the role's floor allows. If none exists, it narrows work to high-priority intents. If the budget is still exhausted, dispatch for that scope pauses; running attempts finish within their holds, and work resumes automatically when the budget resets. Humans are notified at each step, and raising a budget stays their decision.

**Runaway signals.** All are computed in Z1 from broker records, never from agent self-report.

| Scale | Signal | Action |
| --- | --- | --- |
| Call | Output hits max tokens repeatedly; the same tool call with the same arguments k times in a row | Refuse the repeat; nudge, then end the attempt |
| Attempt | N turns with no new passing test and no diff change; the diff returns to an earlier state (oscillation); token rate above the role's p99 | End the attempt early, record the failure signature |
| Task | The same failure signature on two attempts; the escalation ladder exhausted | Back to the planner agent to split or clarify; no further retries |
| Intent | Spend so far plus the forecast for the remaining tasks passes the signed ceiling. With no history yet, the ceiling alone | Pause the intent; replan with the cost data. If it still does not fit, the operator raises the ceiling or drops clauses |
| Factory | Spend rate per hour above three times the trailing baseline; acceptance rate collapses | Circuit breaker: stop dispatching new attempts, let running ones finish, notify |
| Routines | Run count per routine above its expected rate; a routine triggered by its own commit | Disable the routine through the pause file; notify |

For a product the factory operates there is one more stop: when the product has used up its error budget (the failures its service target allows), the scheduler starts no new features for it, only fixes. The rule is in the [operations kit](09-operations-kit.md).

All thresholds are guesses, to be tuned by replaying recorded sessions with induced loops (prototype P5). The intent rule is unproven too. In P2’s replay over eight specs it stopped five of them when the ceiling equalled the forecast. At 1.5 and 2 times the forecast it stopped one spec in time to save money, and fired on another only after its last cent was spent. A test of this rule must report the money still unspent when it fires. The target is a low false-kill rate on good sessions, because killing a session that was about to pass is also waste.

**Who is told.** Task-level and intent-level events stay inside the factory: the planner agent gets the data and replans. For budgets, humans are notified only for policy events: a period budget near its limit, a spec that still passes its signed ceiling after replanning, the circuit breaker tripping, or a disabled routine. Operators are also asked to approve each spec before work starts and to answer gaps in a spec. While a gap waits, its task holds no budget and no cell. This keeps humans out of routine cycles, while budgets stay a human decision.

**Global stop.** A pause file in the work state that every operator's scheduler and every routine checks before dispatching. Setting it is a single commit any operator or the circuit breaker can make; clearing it takes one operator’s signature over that specific pause, not a confirmation request with a diff, since clearing changes no setup. A second signature would leave the factory stuck whenever other operators are away. Agents and routines cannot clear it. The signing prompt shows who or what set the pause and why, so nobody clears it blindly (not tested). If the pause was caused by a bad setup, fixing the setup still goes through a full confirmation.

## Cost across maturity levels

The meters, budgets and detectors are the same at every level; what changes is which meters carry a bill and which resource runs out first. At L1 the binding constraints are model quota and the operator's machine; at L3 every meter is a bill.

| Meter | L1 (operators' machines) | L2 (mixed) | L3 (fully remote) |
| --- | --- | --- | --- |
| Model tokens | Per-token API or flat-rate plans; quota windows limit throughput | Same, plus batch and flex discounts for remote background work | API keys per role class; flat-rate personal plans usually do not fit unattended remote use (check terms) |
| CI and gate compute | Remote routines only; merges are enforced by the git remote at no CI cost | Protected gates move to remote runners; caches must move with them | All gates remote; cache hit rate becomes the main lever |
| Sandbox runtime | Machine slots; cost is the operator's time and hardware | Burst to remote cells when local slots are full | Per-second billing; scale to zero and interruptible capacity |
| Remote content | Per-operator cache, duplicated across operators | Shared vetted cache | Shared cache and package mirror |
| Context window | Same budgets everywhere | Same | Same |

**Multi-operator effects at L1.** Each operator runs the whole factory, so three effects follow. Claims prevent duplicate work, but a stale claim wastes a full attempt elsewhere, so claim expiry has a cost dimension. Provider prompt caches are usually scoped to one account or key, so operators on separate accounts do not share cache hits; scheduling by harness helps each operator separately. Budgets are shared through the work state, so holds need the same commit-based locking as claims.

**Moving between levels** changes price-table entries and where enforcement runs, not the model. A factory should be able to show, from L1 data, what the same month would have cost at L2 or L3 by re-pricing the ledger. That makes the move a costed decision.

## Cost criteria for evaluating tools, platforms and vendors

These criteria plug into the evaluation procedure in [chapter 11](11-evaluation-procedure.md) (capability contract, conformance kit, benchmark on the golden task set, total cost and exit). A candidate that cannot be metered at grade A or B fails the cost contract, however cheap it looks.

| Area | Criterion | How to check |
| --- | --- | --- |
| Coding agents | Model traffic can be routed through the factory's model gateway (configurable endpoint and credentials) | Conformance kit: run a task with the gateway as the only reachable endpoint |
| Coding agents | Reports per-call usage (input, cached, output tokens) in a machine-readable log | Parse the log; compare with gateway or vendor totals within 2% |
| Coding agents | Respects externally set limits: max turns, max output tokens, wall clock | Hostile stub tasks that try to run long |
| Model providers | Pricing per token, per seat, batch and flex; cache read price, write premium and TTL; whether discounts stack | Price table entry, checked against the vendor's own pages |
| Model providers | Spend caps and alerts, and whether they work per key, project or account; usage API for reconciliation | Create a key under a low cap; exceed it in a test |
| Local model servers | Token counts per call, a limit on calls at once, access by token, no traffic of its own, tools and administration that can be switched off | Compare with a recount of a sample; load test beside running cells; scan from a cell |
| Model providers | Rate-limit windows and quota visibility for flat-rate plans | Read quota headers or usage endpoint during a load test |
| Git host workflow service | Per-job rounding, minimum billed unit, runner sizes, free tier, self-hosted fees, cache storage price, concurrency limits | Run the routine set in a scratch repo for a week; compare billed and real minutes |
| Git host workflow service | Hard spending limit and budget alerts | Set a low limit in a scratch account |
| Sandbox runtime | Cold start time, per-cell memory overhead, cells per typical operator machine | Benchmark on the reference operator machine |
| Sandbox runtime (L2, L3) | Per-second billing, scale to zero, interruptible capacity | Price table and a burst test |
| All | Exit cost: usage data export, open formats, contract-only coupling | Export a month of usage and re-price it in the ledger |
| Platforms priced by seat, tier, volume or unit | Tier each needed feature requires; whether agent identities can be integration identities rather than seats; price steps by accounts, volume and teams | Price the feature dependency records at 3, 10 and 30 accounts (P9) |

**Decision rule.** Compare candidates on cost per accepted change by meter, with error bars from repeated runs, at the acceptance rate the factory needs. A cheaper candidate with a lower acceptance rate is only better if the formula in the tiering section says so for that task class.

## The register of guesses and measurements

The blueprint keeps every number it depends on in one register, split over two files. A number is a [guess](../guesses.md) until a prototype measures it, and then it moves to the [measurements](../evidence/measurements.md) with the choices it was measured under.

- **An entry** holds a quantity the design depends on, the value in use, its status and what would measure it. Its id is never reused.
- **A measurement** holds the value with its spread, sample size and the conditions it holds for: model and version, coding agent and version, harness, task set, machine class, isolation, git host and plan type.
- **A measurement replaces a guess only where the conditions match.** A factory built with other choices runs the prototype again and adds its own measurement, instead of overwriting the entry.

The [prototype catalogue](../evidence/README.md#prototype-catalogue) lists every prototype, run or not.

## Sources

- *Building the Agentic Software Factory* (Merced and Stemmildt, 2026), Ch. 11, sections *Runaway loop detection* and *Cost management*
- [Pricing changes for hosted runners](https://github.com/resources/insights/2026-pricing-changes-for-github-actions), an example of a vendor price change
- [How to cut your LLM API bill in 2026: prompt caching, batch and flex tiers compared](https://www.developersdigest.tech/blog/how-to-cut-llm-api-bill-2026), Developers Digest
