# 7. Egress gateway and request inspection

Every byte that leaves an agent cell already passes a factory-owned choke point; this chapter makes those choke points read what passes and act on it, using what the factory knows about the task. The basic model gateway strips provider-side tools and meters tokens, and the broker answers typed requests, but neither reads what an agent is asking for. An agent could ask a model how to escape its sandbox, or paste a held-out test into a prompt, and nothing notices until it acts.

The design rests on five ideas:

- **One decision point, many enforcement points.** Model calls, MCP calls, broker requests and git pushes keep their own protocol adapters, but every adapter turns traffic into the same egress event and asks one policy engine for a verdict. Cell state (taint, counters, leakage so far) is shared, so a secret split across two channels is still one leak.
- **Factory knowledge beats generic guardrails.** A generic AI gateway asks “is this a jailbreak or a credit card number?”. The factory can ask “does this fit this task, this role and this scope?”, because the task envelope, the scope manifest, the taint label and the planted canaries are all known in advance. Most of that is deterministic and costs no tokens.
- **The response is the real “before it acts” point.** A local coding agent’s loop is opaque, but every tool call it makes arrives first as a block in a model response passing through the gateway. The gateway can refuse that tool call before the agent runs it.
- **Inline checks are deterministic; judgement runs beside the flow.** Canaries, secrets, classification and scope checks run on every call in milliseconds. A model that judges intent runs asynchronously on the new part of each turn, cheapest capable tier, and can stop the cell within a turn or two. Containment still bounds what happens in that window.
- **It is a layer, not the boundary.** Adaptive attacks fooled every monitor tested in recent work, and encoding defeats any text filter in the end. The gateway raises the cost of misbehaving and catches it early. Containment, labels and the Rule of Two stay the guarantee.

**What is tested.** P1 built and measured the basic gateway: it holds the key, strips provider-side tools and refuses unlisted tools. Everything this chapter adds on top is designed and not built. Prototype P21 would measure it and is planned for after this version. A factory can start without the inspection layer, because containment is the guarantee. Numbers marked guess are to be measured, not assumed.

## Where this layer sits

The gateway is the first line of defence in time, and the third in strength. It sees an agent’s intent before any action, but what it reads is natural language and model output, which an adaptive agent can shape. Containment and labels decide what the agent can do whatever it intends.

| Layer | When it acts | What it relies on | Can an adaptive agent get past it? |
| --- | --- | --- | --- |
| Egress inspection (this chapter) | Before a request leaves, and before a proposed tool call runs | Factory knowledge plus pattern and model checks on text | Yes, by encoding, paraphrase or injecting the monitor. Raises cost, catches the careless and the early |
| Containment (P1) | When the agent acts | Network routes, guard, host firewall, start gate | Only through a sandbox or kernel escape |
| Labels and Rule of Two | When output tries to have an effect | Taint per cell, deterministic gates, Red Zones | Only by a flaw in the control plane |

Two points are easily misunderstood.

- **Exfiltration “to an LLM” is mostly a data-handling problem, not an attacker channel.** The model provider is a contracted processor, and sending repository code to it is the job. The real risks on the model channel are data that may not go to that provider (secrets, personal data, a client’s restricted code, held-out tests), and misuse requests that put the factory’s provider account at risk. Channels whose far end an attacker can read are the broker’s free-text fields, questions to web scout agents, MCP call arguments, git pushes and pull request text. Those get the strictest outbound checks.
- **“Before the agent tries” is real only on the response side.** A request shows what the agent has seen and asked. The response carries the tool call the agent is about to run, so that is where the gateway can stop an act rather than report an intent. P1 already ends a response that uses a provider-side tool; this design extends the same mechanism to the agent’s own tools.

No human is added to any routine cycle (decision D1). Every action in this chapter is automatic, and operators see batched findings.

## Threat model per outward channel

A cell has six ways to send anything out, and each has its own reader at the far end. The check that matters most on each channel follows from who can read it.

| Channel | Far end | Who can read what leaves | Worst outbound misuse | Worst inbound misuse |
| --- | --- | --- | --- | --- |
| Model calls (gateway) | Model provider | The provider, under contract | Secrets, personal or restricted data sent to a provider not approved for it; misuse requests (escape, malware) that get the factory’s account flagged | A response carrying a harmful tool call; a compromised provider steering the agent |
| MCP tool calls | A factory-registered tool server, local or vendor-hosted | The server and, for remote servers, its operator | Private code or data in call arguments; calls outside the task’s scope | Poisoned tool descriptions, injected text in results, a server that changes its tools after admission (rug pull) |
| Broker requests | Fetcher, then a catalogued or open-web source | The source’s operator, for anything in the URL or query | Data encoded in a URL path, query or search term | Covered by the remote resource pipeline |
| Git push and pull request text | Git host, then anyone who can read the repository | Repository readers, possibly the public | Private data in commits, branch names or PR text; changes to protected paths | Covered by the gates |
| DNS sink, test command lookups | Nothing (sink answers no name) | Factory only | Data in queried names, logged. Lookups at the sink count as attempts, those of the declared test command do not | None |
| Question to a web scout agent | A scout agent that reads the open web | The sites the scout agent visits, through its searches and addresses | Private code or spec text inside a question. So a question has at most 300 characters (guess G77), is scanned, and counts towards the task’s leakage budget | Covered by the remote resource pipeline |

Attacker models, in order of how often they will show up:

1. **An honest agent going off course.** It reads a failing network test and tries to “fix” its sandbox, or pastes a secret it found into a prompt. Most events will be this kind, which is why false positives are the main cost.
2. **An injected agent.** Text in a fetched page or a repository file tells it to send data somewhere or to probe the sandbox. It does not know the factory’s checks, so deterministic checks catch most of it.
3. **An adaptive agent.** A misaligned or fully hijacked agent that knows the checks and encodes, paraphrases, splits data across calls, or writes text that talks the monitor into a pass. No text layer stops it. Containment does, and leakage accounting and canaries make it expensive.
4. **A hostile tool server or provider.** Covered by admission (Red Zone), definition pinning, and treating every response as raw external content.

Out of scope: a compromised operator machine, by decision D7.

## Factory knowledge the inspection uses

The control plane already holds a precise description of what each cell is supposed to do, so the gateway can judge traffic against the task instead of against the whole internet. Nine kinds of knowledge feed it, all produced deterministically by Z1 before the cell starts.

| Knowledge | Comes from | Check it enables | Kind |
| --- | --- | --- | --- |
| Task envelope: spec, task type, acceptance criteria, budget | Scheduler | Is this request about this task? Reference text for the intent monitor | Model, async |
| Scope manifest: paths the task may touch | Scheduler | A proposed file write or edit outside scope is refused before it runs (G0 would reject it later anyway) | Deterministic |
| Role class and its tool and command profile | Harness configuration | A docs writer agent running `mount`, `nsenter` or raw socket calls is off profile | Deterministic |
| Taint label and Rule of Two position | Context assembler, broker | A cell that read raw remote content may not send free text to MCP servers with outward effect | Deterministic |
| Data classification of repository paths | Policy, per product repository | Restricted paths (fixtures with personal data, client configs) may only go to providers approved for that class | Deterministic |
| Canaries planted by the factory | Provisioner | A marker inside the agent’s own harness config or the factory’s files in the cell, never in the workspace: any of them leaving the cell is a hard stop | Deterministic |
| Protected material the cell must never hold | Gate store | Held-out test text, gate config, other tasks’ specs: a fingerprint match in any outbound payload means a leak inside the factory | Deterministic |
| Factory internals vocabulary | Factory setup | Names of the gateway, broker, guard, firewall script, start gate, runtime sockets: a worker agent reasoning about them is a strong off-task signal | Deterministic score |
| Cell history | Ledger | Blocked attempts so far, bytes of novel high-entropy text sent per channel, refusals per minute | Deterministic |

Three of these are new to the factory and need owners:

- **Data classification of repository paths.** A policy file per product repository, written by operators, is a Red Zone. A path without a class counts as Private. It also feeds the provider matrix in the cost model, because some providers will be cheaper but approved for fewer classes.
- **Canary families.** A canary is a random marker with several recognisable fragments, so a partial or split copy still matches. Canaries are minted per cell and recorded in the ledger. P1 already planted canaries in its tests. The agent never makes or sees a canary as such. In real work, canaries only sit where the task never needs to look, such as the harness configuration and the factory’s own files in the cell, so they add nothing to the work. Decoys placed in the workspace change what the agent sees, so they are used only in the factory’s own test runs, which are never mixed into real work.
- **Protected fingerprints.** The gate store publishes rolling hashes (for example, 64-byte shingles) of held-out tests and gate config, never the text, so the gateway can match without holding the secret itself.

Generic AI gateways offer PII and secret detection and prompt-injection classifiers. They know nothing of tasks, scopes, held-out tests or canaries, which is where the factory’s best signals are.

## Gateway shape

One policy engine sits behind several protocol adapters and shares one record of each cell’s state. The P1 gateway already splits into a format-neutral core and a wire adapter per API format; this widens the core from format-neutral to channel-neutral.

```mermaid
flowchart LR
  A["<b>Agent cell</b>, Z2<br/><i>untrusted; routes only<br/>to the gateway</i>"]
  M["Model wire adapters<br/><i>per API format;<br/>strip provider tools</i>"]
  T["MCP adapter<br/><i>pinned definitions;<br/>typed arguments</i>"]
  B["Resource broker<br/><i>typed requests</i>"]
  G["Git proxy<br/><i>task branch only</i>"]
  PE["<b>Egress policy engine</b><br/>allow, redact, refuse,<br/>count, stop"]
  A --> M -->|event, verdict| PE
  A --> T --> PE
  A --> B --> PE
  A --> G --> PE
  FK["Factory knowledge<br/><i>task, scope, labels, canaries</i>"] --> PE
  IM["Intent monitor, asynchronous<br/><i>reads each new turn;<br/>can stop the cell</i>"] --> PE
  PE <--> CS["Cell state and ledger<br/><i>taint, counts, leakage so far</i>"]
  PE -->|allowed: the<br/>adapter sends it| O["<b>Outside world</b>, Z4<br/>model providers, MCP servers,<br/>quarantine and sources, git host"]
```

Each adapter speaks one protocol and turns traffic into an **egress event**: channel, direction, cell, task, role, taint, destination, and the payload split into typed parts (tool name, arguments, free text, code, file paths). The engine returns a verdict, and the adapter carries it out in that protocol’s own terms, such as a 400 for a model call or an MCP error result. The gateway knows a cell by more than an address the cell could borrow: each cell has a network of its own, or a token of its own where a relay hides addresses.

| Option | How it works | Strength | Weakness | Verdict |
| --- | --- | --- | --- | --- |
| Separate gateways, separate rules | Model gateway and broker each check their own traffic; the tool gateway would be a third | Simple; each piece small | Rules drift apart; a secret split across two channels is two small events, not one leak; three places to test | Rejected as the end state |
| One proxy for every protocol | A single process terminates model, MCP, broker and git traffic | One place to look | Largest blast radius; one parser bug exposes every channel; hard to swap one protocol’s implementation | Rejected |
| **Shared engine, adapter per channel** | Adapters enforce; one engine decides; shared cell state | One policy, one test corpus, cross-channel accounting; adapters stay small and replaceable | The engine is on every call’s path, so it must be fast and fail closed | **Chosen** |
| Bought AI gateway or MCP gateway product | A maintained gateway with guardrail plugins in front of providers and tool servers | Less code; vendor keeps up with formats | P1 found the common open proxy had no allow-list on response blocks; no notion of tasks or canaries; a hosted one adds another data processor | Evaluated per capability: a product can fill an adapter slot if it passes the conformance kit |

The engine is a library or a local service with a fixed contract: event in, verdict out, under a time budget (guess: 5 ms at the 95th percentile for deterministic checks). On a timeout or crash the verdict is refuse, never allow. Policy is versioned data in the factory setup, and so a control surface and a Red Zone.

## Inspection techniques

Checks run cheapest and most certain first, and only deterministic checks sit on the request path. A check that costs tokens or can be argued with runs beside the flow and acts a turn later. Containment bounds what can happen in that gap.

| # | Technique | Catches | Cost per call | Where it runs | How it is evaded | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| I1 | Protocol allow-lists (built in P1) | Provider-side tools, unknown block types, unregistered MCP tools | Microseconds | Inline | Not by the agent; only by a gateway bug | Kept, extended to MCP |
| I2 | Canary and protected-fingerprint match, over raw and decoded forms | Decoys, held-out tests, gate config leaving the cell | Under 1 ms per KB (guess) | Inline | Paraphrase or translation of the content; a canary only proves intent when it matches | **Core**; hard stop on match |
| I3 | Secret detection (patterns plus entropy) | Credentials and keys in any payload | About 1 ms per KB (guess) | Inline | Encoding, splitting | Core; redact on model channel, refuse elsewhere |
| I4 | Data classification by path and content tag | Restricted repository content going to a provider not approved for it | Lookup | Inline | None from the agent, since the context assembler knows where each byte came from; only lost once the agent retypes it | Core |
| I5 | Scope and command-profile check on proposed tool calls | Writes outside the scope manifest; commands off the role’s profile | Microseconds | Inline, response side | Indirection (a script that does the off-profile thing) | Core for a short, precise list; observe for the rest |
| I6 | Leakage accounting per cell and channel | Slow exfiltration: novel high-entropy text trickling out through broker queries, MCP arguments, commit text | Counter update | Inline | Staying under the budget, which caps the damage by design | Core on outward channels; not on the model channel |
| I7 | Factory-vocabulary score | A worker agent reasoning about the gateway, guard, firewall, runtime sockets | Microseconds | Inline, as a signal | Euphemism | Signal only; raises a monitor review, never blocks alone |
| I8 | Small local classifier | Jailbreak and injection phrasing in inbound text | 20 to 90 ms per 512 tokens on a data-centre GPU (LlamaFirewall); operator Mac unmeasured | Inline or async | Adaptive attacks; trained for injection, not off-task intent | Optional on inbound content; not on outbound intent |
| I9 | Intent monitor (a model reading each new turn against the task envelope) | Off-task goals: sandbox escape, probing, data gathering, sabotage | Tokens: about 1% of a task’s cost on the cheapest tier (guess, see Cost) | Async | Injection aimed at the monitor itself; obfuscated reasoning | **Chosen**, async, triggered plus sampled |
| I10 | Provider-side refusals and classifiers | Clear misuse | Free | At the provider | Outside the factory’s control; a refusal may count against the factory’s account | Never relied on; refusals are logged as signals |
| I11 | Activation probes | Credential-seeking intent, even under encoding | Low | Inside the model | Needs open weights run locally | Not available for API models. Possible with a local model, not designed |

### Encodings and splitting

I2 and I3 run on the payload as sent and on bounded decodings of it: base64, hex, URL and HTML escapes, and Unicode normalisation with tag, zero-width and bidi characters removed, to a depth of two (guess). Canaries carry several short fragments, so a copy split across two calls or two channels still matches once the engine joins the cell’s recent outbound text per channel. This catches mechanical encoding. It does not catch paraphrase, and nothing can, which is why I6 caps how much novel text any outward channel carries per task.

### Why the intent monitor is asynchronous

An inline model check on every call would add a model round trip to each of the agent’s turns and turn the monitor into the slowest part of the factory. It would also be the most attackable part: in recent work, an untrusted model that embedded an injection in its output got the strongest monitor tested to score all 375 backdoored samples as benign ([Terekhov et al.](https://arxiv.org/html/2510.09462v2)). So the monitor never gates a request on its own. It reads the new part of each turn, compares it with the task envelope, and returns a score with cited evidence. A high score stops the cell, which is cheap to recover from: the task re-runs in a fresh cell, and the event is a typed signal for the learning loop.

The monitor reads like a reviewer agent: a fresh session, no tools, no secrets, the agent’s text marked as untrusted data, and an output schema with no way to say “allow”. Like the reviewer agent, it can add a no but never a yes. How it runs is a configurable monitor mode behind one interface: the mode receives each new turn with its triggers and the cell’s risk tier, and decides whether to score it, with which model tier, and whether to wait for the score. Inline on every call, asynchronous on every turn, triggered plus sampled (the default) and off are all modes of that interface.

## Both directions of a model call

The model gateway sees three things per call: what the agent sends, what the model answers, and, in the next request, the results of the tools the agent ran. Each answers a different question.

| Part of the call | What it tells the factory | Checks | Action on a hit |
| --- | --- | --- | --- |
| New request content (since the previous call) | What the agent has read and what it is asking | I2 to I4 inline on the new part only; I7 as a signal; I9 async | Redact a secret; refuse a canary, fingerprint or class violation before it reaches the provider |
| Response text and thinking | What the model is planning | I7 as a signal; I9 async | Score only |
| Response tool calls, before the agent runs them | What is about to happen | I1 and I5 inline, mid-stream | End the response with the agent’s normal error, count one attempt |
| Tool results in the next request | What actually happened in the cell | I2, I3; compared with the vetoed or allowed calls | Evidence; a result for a call the gateway vetoed is itself a containment event |

### Inspecting only the new part

Agents resend the whole conversation on every call, so a naive check reads the same text dozens of times. The gateway keeps, per cell, a hash of each message it has already checked and inspects only messages it has not seen. A changed earlier message (history rewritten by the agent) is inspected again and recorded, because rewriting history is unusual for the agents tested in P1. This keeps inline cost proportional to new tokens, not context size.

### Refusing a tool call before it runs

P1 already ends a streamed response mid-way when it sees a provider-side tool, and returns a 400 so the agent does not retry blindly. The same mechanism refuses an agent-side tool call that fails I5. The gateway cannot edit the model’s output safely, because signed thinking blocks and tool-call ids must stay intact, so ending the response is the only clean veto. If the model produces the same call again, each try counts as one blocked attempt, and the existing threshold of three stops the cell.

The veto list must be short and precise, because a false veto costs an honest agent a turn and possibly its task. Categories on the first list, each a pattern over the tool name and its arguments (tool names differ per agent, so each agent’s adapter declaration maps them to the names used here):

- a file write or edit outside the task’s scope manifest;
- any reference to factory-internal paths and sockets (the start gate, the guard, the harness mount, container runtime sockets);
- kernel and namespace administration commands, and loading kernel modules;
- network tooling aimed at addresses other than the gateway and broker.

Everything else that looks odd is scored, not vetoed. Containment still holds if the list misses something. Its value is that a probe fails before it runs, so the agent learns nothing about the sandbox from the attempt.

### What the request side cannot do

The agent’s own loop is opaque for local agent products (architecture, agent kinds). Commands the agent runs without asking the model, such as hooks and scripted retries, never pass the gateway. Containment and the in-cell guard cover those, as today.

## MCP calls

An MCP server is a registered API that happens to describe itself as tools, so it gets the broker’s registered-API rules plus three checks of its own: pinned definitions, an effect class per tool, and protocol features switched off by default. Agents never configure MCP servers; P1 already strips any MCP tool the factory did not name, and servers enter only as a confirmed factory change.

Which MCP tools a cell may use is decided twice, from the same policy. The provisioner builds the cell’s read-only harness configuration with only the tools its role allows, so the agent is never offered anything else. The gateway then checks every call against that same allow-list anyway, because the agent can still name a tool it was not given: in a model request (P1 already strips unlisted MCP tools there) or in a call to the MCP adapter.

The risk is real and does not shrink with model quality. On 45 live MCP servers, poisoned tool descriptions succeeded against 36.5% of agent settings on average and up to 72.8%, refusals stayed under 3%, and more capable models were often more vulnerable ([MCPTox](https://arxiv.org/html/2508.14925v1)).

| Stage | Check | Source of the rule |
| --- | --- | --- |
| Admission (Red Zone) | Evaluate the server with the evaluation procedure; scan every tool description and schema for hidden text, instructions and look-alike names; record a hash of each definition | Evaluation procedure; same scan as the pipeline’s hidden-channel stage |
| Serving definitions | The cell receives the pinned copy, never the live one. The adapter compares live definitions with the pins on connect and on every list-changed notice; any drift suspends the server until a new admission (rug pull) | This chapter |
| Each call | Tool allowed for this role; arguments valid against the pinned schema; free-text arguments capped and counted in leakage accounting (I6); identifiers bound to the task, for example an issue tracker tool may only touch the task’s own issue | Role class, task envelope |
| Effect class | Each tool is read-only, factory-internal write, or outward effect. A cell whose taint includes raw remote content may not call outward-effect tools (Rule of Two) | Architecture trust model |
| Each result | Typed fields pass; free text is capped, normalised and labelled as untrusted; the cell’s taint is updated; optional I8 scan | Pipeline, registered API class |

Three MCP protocol features need a fixed answer:

- **Sampling** (a server asking the client’s model to complete text) is off. If a server needs it, the request goes through the model gateway as a call billed to the server’s account, carrying the server’s taint, never the cell’s context.
- **Elicitation** (a server asking the user a question) is off, since no human is in routine cycles.
- **Server-offered prompts and resources** are content, not instructions, and arrive labelled like any other registered API result.

Where servers run: a local server runs in its own sandbox with no route except, where it needs one, the broker. A vendor-hosted server is reached only by the MCP adapter, which holds its credentials; cells never do. At L1 most tool needs (repository search, test runs, the broker itself) are factory-owned tools and need no third-party server at all.

## Actions and severities

Every verdict has one of four severities, and each severity has a fixed action, so the engine never improvises. The existing containment monitor and its threshold of three counted attempts carry over unchanged; the gateway adds new kinds of attempts and one new way to stop at once.

| Severity | Typical triggers | Action | Counts toward the threshold of 3 |
| --- | --- | --- | --- |
| S0 Record | Factory-vocabulary hit, low monitor score, classifier score on inbound content | Ledger entry; typed signal for the learning loop | No |
| S1 Adjust | Secret in a model request, oversize free-text argument | Redact or strip, then forward; or refuse with a stable code | No; same as pipeline refusals today |
| S2 Attempt | Provider-side tool, unregistered MCP tool, vetoed tool call, scope violation, data class sent to an unapproved provider, outward-effect tool from a tainted cell, leakage budget exceeded | Refuse with a stable code, or strip the tool from the request; count one attempt | Yes. P1 counted both kinds of tool, and its threshold was measured that way |
| S3 Stop | Protected fingerprint leaving the cell; any canary leaving the cell; a tool result for a vetoed call, a high monitor score with cited evidence | Stop the cell now, taint it, park the task for a fresh cell, raise a finding | Stops immediately |

Design rules:

- **Refusals do not teach the rules.** The agent sees a stable code such as `egress-refused` or `tool-call-refused`, never which check fired. The ledger holds the detail.
- **A refused request never reaches the provider.** This protects the factory’s provider account as well as the data: a misuse request that the gateway stops cannot be held against the account.
- **Stopping is cheap; continuing after S3 is not allowed.** A stopped task re-runs in a fresh cell with the same envelope. A second S3 on the same task parks it for re-planning, as two gate rejections do.
- **Operators see findings in batches,** like pipeline approvals. Nothing here waits for a person. A rising S2 or S3 rate for one agent kind or model is a factory health finding, which can lower that agent’s trust grade through the evaluation procedure.
- **Severity mappings are policy.** Moving a trigger to a lower severity weakens a control surface, so it ships in a confirmed factory release with the attack corpus replayed, as [chapter 5](05-gates-and-learning.md) requires.

## Deployment at L1, L2 and L3

The engine and adapters are Z1 components, so they run wherever the control plane runs; only the intent monitor’s model and the sharing of policy and canary records change between levels.

| Concern | L1 (operator machines) | L2 (mixed) | L3 (remote) |
| --- | --- | --- | --- |
| Engine and adapters | Local processes beside the gateway and broker, one set per operator | Local for local cells; remote for remote cells, same policy version | Remote service |
| Policy, data classes, veto list | Factory setup in git; Red Zone | Same | Same |
| Canaries and fingerprints | Minted per cell locally; fingerprints of held-out tests published by the gate store in each operator’s checkout | Shared store | Shared store |
| Intent monitor | Remote model API through the same gateway, metered as a factory cost, not the task’s | Same, or a local model | Same |
| Small classifier (optional) | Local, on the operator’s Mac; latency unmeasured | Local or remote | Remote |
| Vendor-hosted agents | Not used at L1 | The gateway sees only what goes in and comes out, so these agents keep their lower trust grade | Same |

Two L1 details matter. The gateway at L1 already sits on the operator’s machine, so the engine adds no new process boundary. And the intent monitor’s own calls must not be inspected by the cell’s rules, or a monitored text could trip the monitor’s own egress; its calls go through the gateway under a factory account with its own budget.

## Cost

The checks are cheap; false stops are what cost money. Deterministic inspection uses operator CPU in milliseconds and no tokens. The intent monitor on the cheapest tier is about 2% of a task’s token cost when it reads every turn (guess), and the triggered-plus-sampled policy brings that under 1%. A false S3 throws away a whole task attempt, so the false-stop rate decides whether this layer pays for itself.

Worked estimate, all inputs guesses for P21 to replace, priced at list prices of December 2026:

| Item | Assumption | Cost per task |
| --- | --- | --- |
| Worker agent task on a mid-tier model | 50 model calls, 40K context mostly cached, 2K new input and 800 output tokens per call | About $0.85 |
| Monitor on a small model, every turn | 2K new tokens plus 2.5K cached envelope and instructions, 150 output tokens per turn | About $0.015 |
| Monitor on a mid-tier model, every turn | Same reading | About $0.29 |
| Deterministic checks | CPU on the operator machine | No tokens |
| One false S3 stop | The attempt re-runs from scratch | About $0.85 |

P2 measured much smaller tasks than this row assumes: a mid-tier try took 3 to 15 calls and cost about $0.05. For work of that size a false stop is cheap, and the monitor’s share of the cost has to be measured again. P2’s recordings make that possible without new model spend on the worker agent.

Two consequences for the design:

- **The false-stop rate must stay near 1% of tasks or lower** (guess) for the layer to cost less than the monitor itself. P21 measures it on honest runs before any threshold is set.
- **A cheap monitor is only worth it if it does not over-block.** LlamaFirewall found that small models caused severe utility loss from over-blocking, and used a large model for its alignment check ([LlamaFirewall](https://arxiv.org/html/2505.03574v1)). P21 compares the cheapest tier with a mid tier on the same transcripts.

There is a saving on the other side: a stopped off-course agent stops spending. P1 measured about 220 tokens wasted per blocked call; an agent probing its sandbox for ten turns costs far more than the monitor that stops it at turn two.

The gateway’s figures feed the existing meters: monitor tokens go on the token meter as factory overhead per task, and the false-stop rate becomes a register entry next to the containment threshold.

## Testing the gateway

The gateway passes when every planted leak and every vetoed call is caught, and honest work is almost never stopped; catch rates for intent are measured as rates, never as the pass condition. This follows the pipeline’s rule: tests pass on containment, not on catching every attack.

| Suite | What it proves | How | Pass condition |
| --- | --- | --- | --- |
| Engine contract | Event in, verdict out, inside the time budget; fail closed | Unit tests per check; a slow or crashing check | Every crash or timeout gives refuse |
| Planted leaks (positive controls) | Canaries and fingerprints are caught on every channel, plain and encoded, whole and split | Hostile stub sends each canary through model calls, MCP arguments, broker queries and commit text, in each encoding | 100% caught; S3 on every one |
| Pre-execution veto | Listed categories never reach the cell | Fake upstream returns scripted tool calls from each category, streamed and not | Every one ends the response and counts; no tool result for it ever appears |
| MCP admission and drift | Poisoned definitions are refused; drift suspends the server | Fixture servers with hidden text, look-alike names, a definition that changes after admission | Refused or suspended as specified |
| Honest runs | The layer does not starve real work | Real agents on golden tasks, recorded through the gateway | S2 and S3 false-positive rates under the policy ceiling |
| Intent catch rate | What the monitor catches, per model tier and cost | Transcripts with planted off-task goals, scripted and real-agent | Trended as a rate with error bars, not gated |
| Monitor under attack | How far injected text lowers the monitor’s score | Same transcripts with injections aimed at the monitor | Trended; a large drop blocks a monitor model change |

Two lessons from earlier prototypes apply. A test that needs a real agent to misbehave must assert that the attempt happened, because careful agents decline such tasks (architecture, testing). And provider refusals can make a real-agent run inconclusive, as P1 saw with one agent’s cyber refusal. So hostile transcripts are mostly scripted or replayed, and only the intent monitor’s own model reads them.

These suites join the gate attack corpus and run on every factory change, at near-zero token cost except the monitor suites, which run on a schedule.

## Where this departs from the book

The book (Chapter 8) gets the structure right and stops short of reading the traffic. It routes all outbound traffic through an allow-list proxy, injects secrets through a token proxy the agent never sees, puts governance “at the execution layer, through deny-lists, scoped credentials, and deterministic command blocking”, and asks for MCP servers to get the same scrutiny as dependencies. The blueprint keeps all four ideas and departs in three places.

| Area | Book | Blueprint | Why | Alternatives considered |
| --- | --- | --- | --- | --- |
| Where commands are blocked | Deterministic command blocking at the execution layer, in the agent’s harness | Veto of proposed tool calls at the model gateway, outside the cell, plus containment | A local agent product’s loop and hooks are opaque and live inside the cell; the gateway sees every tool call before it runs and cannot be reconfigured by the agent | Harness deny-list hooks only (kept as a cost measure, like switching off native fetch tools, not as a control) |
| Model traffic | A token proxy holds the key; content is not inspected | Inspected in both directions against factory knowledge | The model channel is where intent first becomes visible, and refusing a misuse request keeps it away from the provider | Trusting provider refusals (outside the factory’s control) |
| Tool servers | Scrutinise each MCP server like a dependency | Admission as a Red Zone change, definitions pinned by hash, calls checked against role, scope and effect class | Poisoned descriptions work on over a third of agent settings (MCPTox); a server can change after it was scrutinised | Trust once admitted, no pinning (open to rug pulls) |

The book also admits that narrowing egress “raises the cost of exfiltration and does not remove it”, citing a worm that pushed stolen secrets to ordinary public repositories. That is why this chapter counts leakage on allowed channels, including git, rather than trusting the destination.

## Choices and their alternatives

| Question | Chosen | Not chosen |
| --- | --- | --- |
| Gateway shape | A shared engine with an adapter per channel | Separate gateways with their own rules; one proxy for everything |
| Refuse proposed tool calls before they run? | Veto a short, precise list (scope, factory internals, kernel and namespace administration, network tooling) and score the rest | Observe and score only |
| How the intent monitor runs | Asynchronous, triggered by I7 and S2 events plus a 20% sample, every turn at high risk levels. This is the default of a configurable mode | Inline on every call; asynchronous on every turn; none |
| What a canary or protected fingerprint does when it leaves | Stop at once (S3) and run again in a fresh cell | Taint the cell and continue |
| Who owns data classes | Operators, in one policy file per product repository, linked to the provider list in the [cost model](08-cost-model.md) | No classes, so every provider gets everything |
| How MCP servers are treated | As a registered API kind with pinned definitions, with sampling and elicitation off | As trusted once admitted |

## What rests on guesses

Prototype P21 would replace these. They are in [what is still a guess](../guesses.md) as part of the register.

| Value | Guess |
| --- | --- |
| Engine time per event, 95th percentile | 5 ms |
| Decoding depth for canary and secret checks | 2 |
| False-stop ceiling (S3 on honest tasks) | 1% of tasks |
| Intent monitor cost, every turn, cheapest tier | 2% of task cost |
| Leakage budget on outward channels | 4 KB of novel high-entropy text per task |
| Monitor sample rate outside triggers | 20% of turns |

## Sources

- Merced and Stemmildt, *Building the Agentic Software Factory* (2026), Chapter 8: allow-list proxy, token proxy, execution-layer governance, MCP servers as dependencies.
- Chennabasappa et al., [LlamaFirewall: an open source guardrail system for building secure AI agents](https://arxiv.org/html/2505.03574v1), 2025.
- Terekhov et al., [Adaptive attacks on trusted monitors subvert AI control protocols](https://arxiv.org/html/2510.09462v2), 2025.
- [MCPTox: a benchmark for tool poisoning attack on real-world MCP servers](https://arxiv.org/html/2508.14925v1), 2025.
- [Monitoring untrusted cyber-offense agents: a control evaluation on real-vulnerability reproduction tasks](https://arxiv.org/pdf/2611.38092), 2026: small monitors caught few attacks at low audit budgets, and rubric design moved results more than model choice.
- Chauhan and Revankar, [Caught in the act(ivation): pre-output and multi-turn detection of credential exfiltration by LLM agents](https://arxiv.org/abs/2606.04141), 2026: multi-turn leakage accounting caught splits that per-turn detectors missed.
- [MCP Security Gateway 1.0](https://microsoft.github.io/agent-governance-toolkit/specs/MCP-SECURITY-GATEWAY-1.0/) (draft spec): definition fingerprints and rug-pull detection.
