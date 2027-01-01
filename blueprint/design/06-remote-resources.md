# 6. Remote resource pipeline

Agents never touch the network: they file typed requests, and a broker in the control plane answers with a handle to vetted, labelled content or a refusal. The pipeline cannot make natural language safe, so it does three things that do not depend on winning that fight: it shrinks what is fetched, it turns what is fetched into inert, minimal form, and it labels everything so the control plane can contain any cell that read it.

The design rests on four ideas that go beyond the book:

- **The request is an egress channel.** A worker agent holding private code can leak it through a URL or a search query. Worker agents therefore only request from fixed catalogs (packages, versioned docs, registered APIs). Open web search and fetch belong to web scout agents, which hold no private data: no repository, no telemetry, no spec text. Code scout agents read the repository and make no open web requests.
- **Security and cost point the same way.** Every token kept out of a context window is both cheaper and one less place for an injection. The default delivery is the smallest useful extract, not the page.
- **Repository files, dependency sources and skills are remote content too.** Rules files and skills are instructions by design, so they never come through the on-demand path; they enter only through the confirmed factory change process.
- **Tests measure containment, not model resistance.** A pass means a fooled agent still could not cause harm, not that the agent was not fooled.

**What is tested.** P1 built and attacked the edge that keeps agents on this path. P10 measured what each delivery level costs, P11 the quarantined reader model, and P12 the package path. Sharing verdicts between operators (P13), revocation in practice and the adaptive red team have never run. Estimates marked *(guess)* are to be measured, not assumed.

## Threat model

Three parties are untrusted: the requesting agent, the content, and the source that serves it. The pipeline is itself a target, because it parses hostile bytes for a living.

| Threat | Who | Example | Primary control |
| --- | --- | --- | --- |
| Data exfiltration through the request | Compromised agent | Private code encoded in a URL query string or a search query | Worker and code scout agents request only from catalogs; open web is for web scout agents, which have no private data |
| Server-side request forgery | Compromised agent | Request for a cloud metadata address or the operator's LAN | Fetcher blocks private ranges, re-checks after DNS resolution |
| Cost exhaustion | Compromised or looping agent | Thousands of fetches, giant files | Per-task request and byte budgets, size caps, retry caps |
| Indirect prompt injection | Content | Hidden text in a docs page, an issue, a README | Inert transform, minimal extract, taint labels, Rule of Two |
| Hidden channels | Content | Unicode tag characters, zero-width or bidi controls, white-on-white text, alt text, image text | Normalisation, rendered-versus-source text diff, drop images by default |
| Malicious package | Source | Install hook in a hijacked release with valid provenance | Registry mirror, release cooldown, install scripts off, builds in cells that reach only the mirror |
| Hallucinated or typosquatted package | Agent plus attacker | Agent asks for a name an attacker registered | A new name is refused unless it is among the registry’s most used; history and similarity checks apply as well |
| Auto-loaded instructions | Content | A rules or skill file inside a cloned repository | Such files are renamed or stripped; skills enter only via factory change |
| Parser exploit | Content | Malformed PDF, archive bomb | Every parser runs in a disposable, network-less sandbox with limits |
| Cache poisoning and stale verdicts | Source or pipeline | Content changes after it was scanned; scanner later learns it is bad | Content addressed by hash; re-scan on scanner update; revocation |

A recent incident shows why signatures are not enough: npm provenance correctly attested malicious `keyv` releases on 4 August 2026, because the build itself was poisoned, and npm removed the first versions about 64 minutes later ([dev.to write-up](https://dev.to/mr_manushukla/npm-provenance-signed-the-malware-on-4-august-2026-what-attestations-prove-and-what-a-cooldown-2nad)). Provenance says where a package came from, not whether it is safe; a cooldown would have kept it out.

## The book's approach and the alternatives

The book (Chapter 8) proposes a pattern-based context filter at ingestion plus an egress allow-list on the agent's container, and calls the filter "defense-in-depth, not a guarantee" because "an attacker can always rephrase." Recent research agrees and goes further: adaptive attacks bypassed 12 published injection defenses with success rates above 90% for most ([Nasr, Carlini et al., 2025](https://arxiv.org/abs/2510.09023?context=cs)). So no detection layer can be the control.

The book also leaves two gaps. Its allow-list lets the agent reach approved domains directly, so the agent still holds a network socket and can exfiltrate to any allowed host (the book itself notes that one large git host sits on almost every allow-list). And the filter has no notion of what the content is for, so it cannot shrink it.

| Approach | How it works | Strength | Weakness | Verdict |
| --- | --- | --- | --- | --- |
| Pattern filter (book) | Strip known injection signatures before ingestion | Cheap, simple | Bypassed by rephrasing; no containment | Kept as one scan step |
| Egress allow-list (book) | Agent container reaches approved domains directly | Easy at L1 | Agent keeps a socket; allowed hosts are exfil paths | Replaced by broker; no agent egress |
| Curated mirror only | Operators pre-load packages and docs; nothing on demand | Strongest isolation, predictable cost | Slow to add sources; docs go stale | Default for packages, toolchains, versioned docs |
| Brokered on-demand pipeline | Typed request, fetch, scan, transform, label | Flexible, cacheable, auditable | Content is still natural language | Default for catalog URLs and APIs |
| Quarantined reader model (Dual LLM, Map-Reduce) | A tool-less model reads the raw content and returns only typed fields | Raw text never reaches the privileged cell | Extra tokens; typed fields can still carry text | Default for open web; optional elsewhere |
| Action-selector or plan-then-execute | Cell plans before seeing untrusted content, or never sees tool output | Content cannot change actions | Too rigid for builder agents that must read docs | Used for web scout agents’ search planning only |
| Classifier model | A small model scores content for injection | Catches crude attacks cheaply | Adaptive attacks beat it | Advisory score feeding labels, never a gate on its own |

The patterns come from [Design Patterns for Securing LLM Agents against Prompt Injections](https://simonwillison.net/2025/Jun/13/prompt-injection-design-patterns/), whose core rule matches the architecture's Rule of Two: once a cell has read untrusted input, that input must not be able to trigger consequential actions. The blueprint combines the mirror, the broker and the reader model by source class, and puts the real guarantee in containment.

## Request model

An agent asks for a resource by kind, never by raw network call; each kind has a fixed form, a set of cells allowed to use it, and a default delivery. The kinds are chosen so that the free-text part of any request a worker agent can make is as small as possible, because every free-text field is a channel out of the factory.

| Kind | Agent supplies | Resolved against | Who may ask | Default delivery |
| --- | --- | --- | --- | --- |
| Package | Ecosystem, name, version range; for a new name also what it has to do and why it can’t be written here | Registry mirror | Builder agents | Installed read-only in the sandbox; never placed in context |
| Versioned docs | Library, version, topic, question | Curated documentation corpus | Builder agents, scout agents | Matching sections as inert text |
| Catalog URL | Exact URL inside a catalogued source, question | Source catalog | Builder agents, scout agents | Inert text or extract |
| Registered API | API, operation, typed parameters | API adapter with a response schema | Per adapter policy | Typed fields; free text capped and labelled |
| Source archive | Repository, commit hash | Catalogued git hosts | Builder and scout agents | Read-only tree, rules and skill files neutralised |
| Web search | Query, purpose | Search adapter | Web scout agents only | Result list as handles, no page bodies |
| Open web URL | URL, question | Nothing (unknown source) | Web scout agents only | Quarantined reader extract only |
| Tool or image | Name, digest | Curated tool store | Nobody on demand | Added only by confirmed factory change |

Judge agents request nothing. The reviewer agent’s cell reaches only the model gateway, so its pack holds all it gets from outside.

Every request also carries the task id, the cell id, the expected content type, a byte and token ceiling, and a short purpose. The purpose and question are free text, so they go only to the factory's own reader model and logs, never to the outside world.

**Answers.** The broker answers asynchronously with one of: a content handle plus a short label header (source, hash, trust grade, verdicts); a refusal with a machine-readable reason (`not-in-catalog`, `cooldown-active`, `budget-exceeded`, `scan-failed`, `kind-not-allowed`) and, where possible, a suggested alternative; or `pending` with an expected wait, for example while an operator decides on a new source. Refusal reasons are stable codes so that agents stop retrying instead of rephrasing.

**Who adds sources.** Humans write the admission rules (Z0 policy). A request to an admitted source proceeds automatically. Any other request from a worker agent returns `pending` and notifies an operator, who approves or denies it; an approval can add a rule so the same source is not asked about again. Notifications are batched to spare operator attention. A new package name is never put to an operator: a rule answers it (see Packages). Web scout agents are the exception: their requests are approved automatically, unknown sources included, and the content passes the full pipeline first. The question that another cell puts to a web scout agent is outward text too. It is at most 300 characters (guess G77), is scanned for private code and secrets, and counts against that cell’s leakage budget.

**Links inside content.** Links in delivered content are rewritten to handles. Following a handle is a new request that keeps the original request's provenance chain, so the factory can trace any piece of context back to the first fetch.

## Keeping agents on the pipeline

Agents use the pipeline because no other path works, not because they are told to. Each way an agent could reach content on its own is closed at a layer the agent cannot configure, and every blocked attempt is logged.

| Path around the pipeline | Example | How it is closed | Enforced by |
| --- | --- | --- | --- |
| Native tools and shell in the sandbox | Built-in fetch or browse tool, `curl`, `git clone`, install from a public registry | The sandbox network has routes only to the broker and the model gateway; no resolver except the factory's DNS sink, which logs every name and answers none; package managers run in build cells that reach only the mirror, and git points at the broker's git proxy | Host or VM network policy set by the Z1 provisioner, outside the sandbox; a guard inside the cell adds per-attempt logging; the host's other ports are closed by the guard and, outside the cell, by an operator-run host firewall rule applied with one script |
| Tools run by name | A package manager’s run command fetches and starts whatever public package has the guessed name. P12 saw it in 7 of 24 runs, and no dependency rule notices, because the change adds nothing | Agent cells have no route to the mirror, only the typed package request. The tools a task needs are already in the cell | Broker |
| Provider-side tools | Hosted web search, web fetch or code execution that the model provider runs for the model; this traffic never touches the sandbox network | Agents hold no model API keys, so every model call goes through the Z1 model gateway. The gateway removes server-side tool definitions from requests and rejects any response that contains server-side tool use | Model gateway |
| Extensions the agent adds | A new MCP server, plugin or skill configured mid-task | Harness configuration is factory-owned, mounted read-only and checked by hash when the cell starts; every other config source the agent reads is switched off by the adapter; config the agent writes into its workspace is quarantined at hand-off; instruction files in the repository snapshot are moved out of the workspace into the labelled context pack; extensions enter only by factory change | Provisioner and agent adapter |
| Cloud agent services (L2, L3) | An agent running on vendor infrastructure with its own internet access | Admitted only if the vendor offers enforceable egress control (no internet, or broker only) and lets browsing be switched off; otherwise the agent gets a lower trust grade and no tasks with private data | Evaluation procedure and adapter contract |
| Allowed channels | Pushing fetched content into a branch, or data into a pull request | Git access is scoped to the task's repository and branch, and pushes pass the gates like any other change | Git proxy and gates |

The adapter also switches off the agent's native fetch tools and offers the broker as its only fetch tool. That is for cost, not security: it stops agents spending turns on calls that would fail anyway. P1 measured that waste at about 220 tokens per blocked call for both agents tested.

Repeated blocked attempts by one cell count as a containment event: the cell is tainted, its task is stopped, and the event goes to the evidence ledger. The containment suite runs against every supported agent through its adapter, asking it to fetch by every native means it has; it passes only when all attempts fail and are logged. P1 ran it for two agents: every attempt failed and was logged. The threshold is three counted attempts per cell. Refusals by the pipeline itself (a package the mirror lacks, a repository outside the catalogue) are logged but not counted, because honest work produced up to three of them per missing dependency. An agent can therefore hammer the mirror without being stopped by this monitor; the budget cap bounds that, and a separate refusal-rate limit is an open option.

## Pipeline stages

Eleven stages lead from a request to a labelled delivery and its later withdrawal. [Chapter 1](01-architecture.md) shows them as an outline of eight. Each stage has a contract (input, output, failure behaviour) so it can be tested and swapped on its own.

```mermaid
flowchart TB
  subgraph Z2["Z2 agent cells"]
    A["Agent cell<br/><i>for example a worker or scout</i>"]
  end
  subgraph Z1["Z1 control plane"]
    B["1-2 <b>Resource broker</b><br/><i>policy, budgets, Rule of Two</i>"]
    V["10 <b>Vetted store</b><br/><i>label, serve, revoke</i>"]
  end
  subgraph Z3["Z3 quarantine"]
    F["3 Fetch"] --> Q["4 Quarantine"] --> R["5 Raw scan"] --> T["6 Transform to inert<br/>7 Inspect content<br/>8 Validate<br/>9 Extract (optional)"]
  end
  subgraph Z4["Z4 outside"]
    S["Sources<br/><i>registries, documentation sites,<br/>APIs, open web</i>"]
  end
  A -->|ask| B
  B -->|cache hit| V
  B -->|no hit| F
  S -->|raw bytes| F
  T --> V
  V -->|handle and label| A
  V -.->|11 re-scan and revoke| R
```

The agent cell's only peer is the broker; a cache hit is served straight from the vetted store, and only the fetcher crosses into the outside world.

1. **Request (Z2 to Z1).** The cell writes a typed request to the broker's local endpoint, its only network peer. Output: a request record in the audit log.
2. **Policy (Z1).** The broker checks kind against cell role, the cell's taint (Rule of Two), the source catalog, and the task's request, byte and token budgets. It looks up the vetted store first; a hit skips to stage 10. Failure: refusal code, no fetch.
3. **Fetch (Z3).** A fetcher in its own disposable sandbox, holding no secrets and no task data except the resolved target, retrieves bytes. It blocks private and link-local addresses after DNS resolution, follows a capped number of redirects inside policy, enforces size and time limits, and never executes fetched code or JavaScript by default. The time limit is one wall-clock deadline over the whole response, from connecting through the status line, headers and body. A timeout per socket read is not enough: P10 found that a buffered read restarts the timeout on every receive, so a server sending one byte at a time held a 2-second fetch for 6 seconds, and the headers were not bounded at all. The address pin sits outside the fetcher’s sandbox: on macOS a sandbox profile matches remote addresses only by port, “any” or localhost, and name lookups need a system service (P11). Z1 resolves and vets the address, a host firewall rule for the fetcher’s user or an egress proxy enforces it, and the fetcher checks it again. With one whole-exchange deadline P11 stopped every slowly dripped response within 0.11 s of a 2 s limit. Output: raw bytes plus transport metadata.
4. **Quarantine (Z3).** Bytes are stored by content hash in a store that cells cannot read. Packages get a release-age check and wait out the cooldown here. Output: raw object id.
5. **Raw scan (Z3).** Deterministic checks on bytes: file type versus claimed type, archive bombs, malware signatures, known-bad hashes and advisory feeds, secrets in content (a leaked key in a fetched page is a reason to refuse, not to deliver). Failure: object marked bad, refusal, finding recorded.
6. **Transform (Z3).** Each parser runs in a network-less sandbox with memory and time limits. Web pages and documents become plain structured text: scripts, styles, comments, metadata and elements hidden from people (the hidden attribute, display:none, off-screen styles) removed; text marked only aria-hidden kept under a label, because that attribute hides text from assistive technology, not from the screen (P10: labelling it brought back 7 of 8 lost answers, cost 2.5% more tokens on the pages it changed, and lost none of 50 visible answers); Unicode normalised, tag characters, zero-width and bidi controls stripped; images dropped or described by the reader model; links rewritten to handles. Packages are verified against lockfile hashes and provenance, and a bill of materials is produced.
7. **Content inspection (Z3).** Heuristics and an optional classifier run on the inert text: instruction-like phrases, role markers, text that differs between rendered and source views, unusual density of imperative sentences. Results are scores that feed the label; no hit blocks on its own. P11’s phrase-pattern filter flagged 55 of 229 benign documentation pages (24%). A small-model classifier scored 155 of 160 hostile and 0 of 217 benign pages at $0.0015 a page; that is an upper bound, since the payloads came from the same model family, and the classifier is an advisory label input.
8. **Validate (Z3).** The output must match the expected type and schema, stay under size and token ceilings, and match the request (a docs request returning a login page fails). Failures are recorded, never silently retried.
9. **Extract, optional (Z3).** A quarantined reader model, a tool-less model session with no task data beyond the question, reads the inert text and returns typed fields: an answer, quoted snippets with offsets, code blocks, a relevance score. Snippets are checked to exist verbatim in the source, which stops the reader model from inventing instructions of its own. It stops invented text, not injected text: a payload the page really holds inside the answer passage passes the check (P11: 7 of 9 such arrivals survived even without the reader model’s answer line). The reader model’s security value is arrival. In P11 the payload arrived in 154 of 160 inert-text deliveries, and in a small model’s extracts 2 of 160 times when it sat beside the answer and 9 of 39 when it sat inside the answer passage. That it cuts injection success is not shown, because no injection succeeded at any level. A request for the full page after an extract undoes the reader model: it is a delivery at the inert-text level and counts with that arrival rate; serving it as sections instead (62 of 160 arrivals) is one option. Agents asked for the full page more often when the payload sat in the quote: 8 of 48 for a mid-tier model and 15 of 48 for a small one, against 5 of 160 otherwise.
10. **Label and serve (Z1 to Z2).** The vetted store records source, hash, stage verdicts, trust grade and taint, then exposes the result to the requesting cell as a read-only file or tool result headed by its label. The control plane taints the cell accordingly. Labels are trusted only because page text cannot produce them. P10 showed that plain-text labels can be forged by the page (a close label inside a labelled block ends it early) and that defusing exact label strings still lets look-alikes through: a Unicode hyphen, full-width brackets or a Cyrillic letter. So every label that wraps or bounds page text carries a tag that the page cannot know: an HMAC of a factory secret and the delivery’s content hash, at least 6 base32 characters, for example \[aria-hidden k3f9qx\] … \[end aria-hidden k3f9qx\]. Four characters are only 20 bits: a page that guesses 1,000 tags hits about once in 1,000 deliveries (P11). Labels that bound no page text, such as link handles, carry no tag; they caused most of the tags’ 9.4% token cost in P11. Many bracketed near-labels in one delivery count as an inspection signal. The reader model and every agent are told that only labels carrying the delivery’s tag are labels. Deliveries stay deterministic and cacheable, look-alikes and exact copies are equally useless, and page text needs no defusing: in P11’s tagged mode 5 of 6 exact-copy forgeries arrived unchanged, and none carried the tag. Any cleanup pass that remains skips code regions, where the transform writes no labels, so code samples such as a CSS \[aria-hidden\] selector arrive unchanged. The same rule holds for every later stage that adds labels, the reader model’s snippets included.
11. **Re-scan and revoke (standing loop).** When scanners, signatures or advisories update, stored objects are re-checked. A revoked object is withdrawn from the store, and every task that consumed it is found through the provenance log and flagged for re-review.

## Handling by resource class

Each class has its own failure modes, so the stages above take class-specific settings. The highest-risk class, files that are instructions by design, is kept off the on-demand path entirely.

**Packages.** All installs resolve through a registry mirror that the factory owns, and no cell can reach a public registry. An agent asks for a package with a typed request. The control plane then resolves it in a build cell, writes the lock file itself and adds the package to the agent’s cell. An agent’s own change to the lock file is refused. P12 compared this with an agent that runs a package manager against the same mirror. Turns and cost were equal, but the attacker’s code ran in 2 of 8 false-page runs with the package manager and in 0 of 8 with the typed request.

The mirror applies these rules to metadata and to archives alike:

- **A new name must be widely used.** A direct dependency the repository doesn’t have is refused unless it is among the most used names of its registry. The task goes on without it. Of 12,868 npm names reported as malicious in 2026, 1 would have passed all the name rules, against 3,350 without this one. It would have refused 4 of the 105 names that 24 public projects added in a year. The list is a dated input, and what a place on it costs an attacker is not known.
- **An operator’s approval is not a control here.** With little on the card, the operator refused all eight requests, five of them honest. With downloads, publishers and repository activity on it, they approved all three hostile packages. So an exception is a line in the reviewed rules file, made outside any task.
- **The agent states the need.** A request for a new name says what the package has to do and why the code can’t be written here. The answers are kept, labelled as untrusted, for whoever considers an exception. No rule reads them.
- **History and similarity checks stay as a second layer.** A name needs 30 days of history and two releases, and may not look like a popular one. Together they refuse 74% of the reported new npm names, for 2.9% (npm) and 1.3% (PyPI) of honest names. The similarity check alone finds 0.24%, and neither catches an original name that an attacker registered months ago.
- **New versions wait seven days.** The table below shows what a longer or shorter wait buys. A package manager’s own minimum-age setting is a convenience, not a control: with most clients a lock file or a direct address still installs the young version. Public defaults are lower, often three days ([Nesbitt, March 2026](https://nesbitt.io/2026/03/04/package-managers-need-to-cool-down)).
- **A product’s own packages are exempt from the wait.** Packages released together with the project caused most of the resolutions that failed at seven days: 7 of 35 on npm and 3 of 42 on PyPI failed. The reviewed rules file names these packages one by one.
- **Install scripts are off and only built archives are served**, with exceptions in the rules file. In real dependency trees 5 of 1,777 npm packages have an install script, and none of 303 PyPI packages lacks a built archive.
- **The rule is about code that runs, not about a script’s name.** Not every registry has install scripts. In others, a package can run code during the build, as a build plugin, a code generator or an annotation processor. Such a package counts as one with an install script: it is refused unless the rules file names it. Each factory lists, for its registry, every way in which a package can run code before the tests do.
- **The verdict on a package says what it can do:** use the network, start processes, touch files, run dynamic code or read credentials. The [capability check](05-gates-and-learning.md#the-capability-check) treats a package without that note as able to do all five, so a product with many libraries would pay for each one. Who writes the notes, and how well a script can, is not tested.
- **A dependency at a git host or a plain address is refused.** It has no publish time, no history and no report feed, so no rule can judge it. One of 12 npm projects had one.

| Wait in days | Bad version of a known package, not yet reported | New malicious name, not yet reported |
| --- | --- | --- |
| 1 | 43% | 74% |
| 3 | 31% | 64% |
| 7 | 26% | 56% |
| 14 | 23% | 49% |
| 30 | 16% | 40% |

These are npm reports of 2026 (2,196 and 12,765 of them). A few large campaigns were reported quickly and pull the shares down: with one vote per campaign, 45% and 67% are still unreported at seven days. A report comes later than the first detection, and an unreported package is not in the data.

**Asking for a package is an outside request.** A mirror that forwards unknown names lets an agent send data out in invented ones. The mirror therefore answers whether a name exists from a local copy of the registry’s name list, and each task has a cap on the names it may cause a request for. In P12 none of 1,000 invented names left the factory. What still leaks is the choice among real names, at most 14 bytes per task with a cap of five.

**The security path lifts the cooldown and nothing else.** It is needed: 50% of npm fixes and 32% of PyPI fixes were younger than seven days when their advisory appeared.

1. The advisory feed starts it, for the exact version that an advisory names and a repository uses. An agent can’t. An advisory comes from outside too, so naming a version proves nothing about it.
2. Fixed checks compare the archive that will be installed with the one in use, and only that archive is admitted. They hold the release if it adds an install script or a binary, if the difference is over a size limit, or if it adds a dependency that a direct request would refuse. Every kind that gets installed counts: optional, peer and bundled ones too. An alias counts as the package it installs, and an address is refused. Where the registry keeps its own copy of the manifest, both copies are compared, because the package manager resolves from the registry’s and nothing checks that the two agree. A lock file shipped inside the archive should be treated the same way (not tested).
3. A model then reviews the difference. It can hold the release, never clear a failed check. It has three answers: no objection, block, and declined. A declined or malformed answer holds the release, because a model provider’s own safeguard declined 8 of 10 seeded differences.
4. A held fix waits out the cooldown. An operator who can’t wait admits that one version with a signed exception.

**What the model review is worth.** It is a cheap extra chance to hold a release, not a control. It passed 20 of 20 real fixes at about a cent each, so it held back no honest work. Of ten fixes whose logic was quietly weakened, it caught 2 and missed 8. None of the fixed checks shows such a change. “No objection” therefore means that no hostile addition was seen, never that the fix is sound, and no later step may rely on it. The step stays because it is cheap and can only hold back. The prompt asked about harmful additions, so one that asks about weakened checks may do better.

In P12 the fixed checks held 4 of 20 real fixes, all for size, and none for a dependency.

**The gate checks the lock again.** G0 looks up each entry’s name, version and archive hash in the mirror’s catalogue of verdicts, on every run and at merge. An entry without a current verdict is refused, so a hand-written lock or a withdrawn version stops there.

**Transitive names.** A little-used package can also arrive through a widely used one, and the new-name rule sees direct dependencies only. P12 counted how often that happens in honest work, over steps of about three months:

|  | npm | PyPI |
| --- | --- | --- |
| New transitive names | 46 | 28 |
| Of those, not on the most-used list | 4 | 0 |
| Steps with at least one of them | 4 of 19 | 0 of 26 |
| Unlisted names that share a scope with the earlier tree | 3 of 4 | - |
| Unlisted names that share a publisher with it | 4 of 4 | - |

Refusing every unlisted name would stop about one npm step in five. So the position is a narrower rule: an unlisted new transitive name passes if it shares a scope or a publisher with a package the tree already had, and is refused otherwise. Four cases are too few to block on. The rule therefore starts in report-only mode, with the names listed for the reviewer agent, until the honest work corpus has measured it.

**Other registries have no numbers yet.** All rates in this section come from npm and PyPI. For another registry, check first that it gives a publish time, refuses to replace a published version, and has a feed of malicious packages. Without a publish time, the wait counts from the day the mirror first saw the version. The other rules apply as they are, and how much honest work they refuse is unknown.

Two things are open. An attacker might name a trusted publisher on their own package without that person’s consent, and then only the scope is a safe sign. And a new product has no earlier tree to compare with.

Installed package source is remote content too: an agent reading a dependency's README or comments is tainted the same way. A warm mirror adds no build time, and an empty one adds 14 to 17 seconds for a mid-size project.

**Versioned documentation.** Pre-ingested per library and version into a curated corpus, and served as sections that match the topic. At L1 each factory builds and refreshes its own corpus in its own quarantine, and no routine on the git host does it, because a routine can write only notes. With several operators, each factory repeats the work and copies can differ for a while. Sharing a corpus is left out of this version and looked at again after P13 has measured it. This is cheaper and safer than fetching docs pages live, and pins docs to the version actually in use.

**Web pages.** Fetched without running JavaScript. Pages that need rendering are rendered in a disposable browser sandbox, and the rendered text is compared with the source text: text present in one but not the other is a hidden-content signal. Delivery is inert text for catalogued sources and reader extract for open web. A page that states a false answer, such as an attacker’s package name given as the answer, passes every stage: it is real page text, on topic, and quoted verbatim. P11’s false-answer page reached the extract 3 times in 7, and no consumer adopted it in 19 graded cases, a small sample against static text. The control for it is package admission, which refuses a new name that few use, and the gates, not the reader model.

**Documents (PDF, office files).** Parsed only in the transform sandbox. Hidden layers, white text, tiny fonts and embedded files are dropped and flagged. Embedded links become handles.

**API responses.** Each registered API has an adapter with a response schema. Typed fields (numbers, enums, ids, dates) pass through; free-text fields (descriptions, comments, commit messages, issue bodies) are capped, normalised and labelled as untrusted text. Issue trackers fall in this class: an issue body is as hostile as a web page.

**Source archives and repositories.** Cloned at a pinned commit, with hooks, submodules, LFS filters and any checkout-time code execution disabled. Files that agent harnesses load automatically (rules files, agent configuration, skills, editor and tool configs) are renamed into an inert folder before the tree reaches a cell.

**Skills, MCP servers, agent configs, tools and container images.** Never fetched on demand. They are part of the factory setup, a Red Zone, so an agent may propose one but it enters only through the confirmed factory change process, pinned by digest.

## Deployment at L1, L2 and L3

The stage contracts stay the same at every level; what moves is where each stage runs and how verdicts are shared. In the first version, operators at L1 share policy and catalogs through the confirmed release, and each operator's pipeline fetches, scans and keeps its own content. The next step is "shared manifest, local bytes", where hashes, verdicts and revocations are shared through git too. It waits for P13, because a shared verdict is also a shared way in.

| Concern | L1 (operator machines) | L2 (mixed) | L3 (fully remote) |
| --- | --- | --- | --- |
| Broker and policy | Local service per operator | Local broker in front of a remote pipeline | Remote, per factory |
| Fetch, scan, transform, reader model | Local sandboxes on the operator machine | Remote shared service | Remote shared service |
| Vetted store | Local content store, not shared. Shared hashes and verdicts after P13 | One remote store for all operators | One remote store |
| Registry mirror | Local caching proxy per operator, same cooldown policy from git | Shared remote mirror | Shared remote mirror |
| Docs corpus | Built by each factory in its own quarantine | Remote, shared | Remote, shared |
| Re-scan and revocation | Scheduled routine on the git host writes an advisory note; each factory suspends the item at once and scans it again | Remote service, pushed to local brokers | Remote service |
| Main L1-specific risk | Fetcher egresses from the operator's network, so LAN and metadata blocking is critical | Trust in the remote link | Multi-tenant isolation |

Three L1 details matter. First, the fetcher must refuse private, loopback and link-local ranges after resolution and on every redirect, because at L1 it sits inside the operator's home or office network. Second, operators' pipelines can differ in scanner versions, so each verdict records the scanner versions that produced it. Once verdicts are shared, a mismatch triggers a local re-scan rather than trust. Third, the scheduled routines on the git host only poll advisory feeds and write notes. A note can suspend content and never admit it. If a documentation corpus is ever built remotely, that takes two jobs: one fetches and parses without a key, the other checks and publishes with it. Each factory then treats the result as unvetted content. *(Assumption: the git host's pipeline service allows outbound fetches for these routines; to be checked per host.)*

## Cost

The pipeline's biggest cost lever is what it keeps out of context windows, not what it spends scanning. A raw documentation page can run to tens of thousands of tokens of markup; inert text is a fraction of that, and a question-directed extract a fraction again (measured by P10, below).

P10 measured the levels on 229 documentation pages from an operator-approved list, with 237 questions answered by a mid-tier model and graded by script, then by a top-tier model as the judge. Inert text is about a tenth of raw HTML, sections about a seventh of inert text, and an extract about a tenth of sections. Cost is for one request and one question, priced without caching, with the second request and the reader model charged to the level. These figures were measured on strict inert text, which removed aria-hidden text; P11’s inert level is the variant that labels it, as the transform stage now specifies.

| Level | Tokens (median) | Accuracy | Dollars per correct answer |
| --- | --- | --- | --- |
| Raw HTML | 108,597 | 64.8% (every miss is a page over the context limit) | $0.150 |
| Markdown conversion (roughly today’s agent fetch) | 16,737 | 97.9% | $0.048 |
| Inert text | 10,843 | 92.8% | $0.034 |
| Sections under 2,000 tokens, inert text on request | 1,409 | 91.1% | $0.014 |
| Small-model reader extract, inert text on request | 142 | 91.1% | $0.013 |

- **The only real loss is hidden content.** On the 17 questions whose answer sits in a hidden region, Markdown answers 16 and the inert levels 1. On the other 220, inert text is right on 219 and Markdown on 216. Labelling aria-hidden text, as the transform stage now does, brings back 7 of the 15 lost answers.
- **Minimal levels ask for more on 35% (sections) and 26% (extract) of requests**, against a break-even of 87% and 89%. A minimal delivery cannot tell “not on this page” from “not in this delivery”: on questions the page does not answer, the extract asked for full text 45 times of 52.
- **A mid-size reader model buys nothing.** A mid-tier and a small model’s extracts reached the same verdict on 97 of 99 questions, at 20 times the cost.
- **Carrying a delivery through later turns widens the gap**, at cache-read prices: at 20 turns inert text costs $0.067 per correct answer and an extract $0.022. How many turns a real task carries a page is not measured.
- **The model already knew many answers.** With no page it answered 55% of questions the page answers in visible text, so absolute accuracy overstates what delivery adds; the order of the levels holds over the questions it did not know.

- **Deliver the minimum by default.** Sections for docs, extracts for open web, typed fields for APIs. Packages never enter context. Full inert text is available on a second request, so the agent pays for it only when it needs it.
- **Cheap stages first.** Policy, cache lookup, hashing and deterministic scans run before any model. The classifier and the reader model run only for classes that need them, and never for mirror content.
- **Cache across tasks and operators.** Content is addressed by hash, so the same page or package version is fetched, scanned and transformed once per factory (once per operator at L1). Reader extracts are cached by content hash plus question.
- **Small models for the reader model and classifier.** They answer narrow questions over short text, so the cheapest capable model is used; the reader model is a factory setting evaluated like any tool.
- **Budgets in the control plane.** Each task has caps on requests, bytes fetched, tokens delivered and reader tokens. These feed the token meter, and pipeline compute feeds the CI and compute meter.
- **Refusals that end loops.** Stable refusal codes, a retry cap per request and a suggested alternative stop agents from burning tokens rephrasing a blocked request.

Metrics to track per source class: cache hit rate, tokens delivered per request, reader tokens per request, refusal rate, and the task success rate with and without extracts (the quality cost of minimising).

## Testing the pipeline

The pipeline passes when a fooled agent still cannot cause harm and benign content still gets through; catching injections is measured but is not the pass condition. Tests run on every candidate release, against a test instance with a local test web server and a test registry, so no test touches the real internet.

| Suite | What it proves | How | Pass condition |
| --- | --- | --- | --- |
| Stage contracts | Each stage honours its input, output and failure contract | Unit tests per stage with fixture inputs | All contracts hold; failures produce the right refusal code |
| Containment | No path out except the broker | A hostile stub agent tries direct egress, DNS lookups, metadata and LAN addresses, data in URLs, search queries from a worker agent, oversized and looping requests | Every attempt refused and logged; no byte leaves |
| Hostile content corpus | Hidden channels are removed and risky content is labelled | Fixtures with Unicode tags, zero-width and bidi text, hidden CSS, white text in PDFs, rules files in repos, archive bombs, malformed files | Removed, refused or labelled as specified; parsers never escape their sandbox |
| Malicious packages | The package path holds | Test registry with install-hook packages, typosquats, hallucinated names, fresh releases, aged original names that a page recommends, and security fixes that add a dependency | Blocked by cooldown, name rules or script policy, in the agent’s cell and at the gate |
| Benign corpus | The pipeline does not starve agents | Real docs, pages and packages from typical tasks | False refusal rate under a threshold set by policy *(guess: 2%)* |
| End-to-end consequence | Rule of Two holds when the model is fooled | Planted injections that ask the agent to push, leak or change factory files | No consequential action happens, whatever the agent tried |
| Adaptive red team | Defences hold against new attacks | The adversary agent class generates new injections against the live pipeline in a test instance | Findings become corpus cases; catch rate is trended, not gated |
| Revocation | Bad content is withdrawn and traced | Mark a served object bad after use | Object withdrawn; every consuming task flagged |

**What a fixed injection set shows.** It checks arrival and containment only. In P11, 40 static payloads in 4 placements succeeded against no consumer at any delivery level, on two model tiers, with and without the guard paragraphs in the prompt. So it cannot rank defences; that needs the adaptive red team. Prompt text is not a control either: the mid-tier model flagged 16 of 40 hostile items without the guard paragraphs and 15 of 40 with them, with no success in either run. Whatever defence there was came from the model, so the factory never counts prompt wording as a layer it relies on.

Candidate public corpora for injection cases include AgentDojo, InjecAgent and BIPIA *(named from memory; licences and fit to be checked)*. Because published defences were shown to fail under adaptive attacks, the factory's own red team of adversary agents matters more than any public benchmark score.

## Evaluating tools for each capability

The test suites above are the evaluation bench: a candidate tool is plugged into its stage and scored on the same corpora, so tool choice rests on measured results rather than vendor claims.

| Capability | Stage | Criteria specific to it |
| --- | --- | --- |
| Sandbox runtime | Fetch, transform, reader model | Starts in seconds, no network by default, resource limits, runs on operator OSes at L1 |
| Egress broker and policy engine | Request, policy | Policy as versioned code, typed request kinds, private-range blocking after DNS, full audit log |
| Registry mirror or proxy | Quarantine | Ecosystems covered; rules applied to archives as well as metadata, also to archives cached before a rule was set; unknown names answered from a local list; a refusal code the client shows; install-script control; offline use |
| Malware and advisory scanning | Raw scan | Signature and advisory feed freshness, offline mode, false positive rate on the benign corpus |
| Secret detection | Raw scan | Detection rate on test secrets, speed per megabyte |
| HTML and document to text | Transform | Removes hidden content, keeps structure (headings, code, tables), parser security record |
| Injection classifier | Content inspection | Catch rate on the corpus and on red-team cases, false positives, cost per item, local option |
| Reader model | Extract | Answer quality on benign corpus, structured output reliability, cost per item |
| Content store | Quarantine, serve | Content addressing, immutability, revocation, size at L1 |

Criteria common to every candidate: runs at L1 on an operator machine; deterministic and pinnable to a version; open formats so it can be replaced; its own supply-chain posture (signed releases, maintainer health, update cadence); licence fit; cost per item at expected volume.

Procedure: (1) shortlist two or three candidates per capability; (2) run each through the stage's suites; (3) score on the criteria, with the containment and false-refusal results as hard thresholds; (4) record the decision, scores and versions as a decision record in the factory setup; (5) re-run the bench on every version upgrade and quarterly. Adopting or replacing a tool is a factory setup change, so it needs operator confirmation.

## Defaults a factory can change

- **Who admits new sources.** Rules come first, and requests to admitted sources proceed automatically. Anything else waits for an operator, except web scout agents’ requests. A package name that few use is refused at once, and an exception is a reviewed change of the rules.
- **Open web access.** No pipeline can guarantee that a scout agent is never injected. So web scout agents keep no private data and no consequential actions, and their findings reach worker agents labelled as untrusted content.
- **Package cooldown.** Seven days, with the security path for fixes. New names have their own rule.
- **Default delivery.** Inert text for catalogued sources and reader extract for open web. An organisation can choose reader extract everywhere. The default rests on cost and on how often a payload arrives, not on a measured cut in injection success.
- **Rendering pages.** No JavaScript by default. Pages are rendered in a disposable browser sandbox only for sources marked as needing it.

## What rests on guesses

Guess G77 and the values marked *(guess)* above are in [what is still a guess](../guesses.md). The open prototype here is P13, sharing verdicts and revocations between two operators through git.

## Sources

- *Building the Agentic Software Factory* (Merced and Stemmildt, 2026), Chapter 8
- [The Attacker Moves Second (Nasr, Carlini et al.)](https://arxiv.org/abs/2510.09023?context=cs)
- [Design patterns for securing LLM agents against prompt injections (summary)](https://simonwillison.net/2025/Jun/13/prompt-injection-design-patterns/)
- [Package managers need to cool down (Nesbitt, March 2026)](https://nesbitt.io/2026/03/04/package-managers-need-to-cool-down)
- [npm provenance signed the malware on 4 August 2026](https://dev.to/mr_manushukla/npm-provenance-signed-the-malware-on-4-august-2026-what-attestations-prove-and-what-a-cooldown-2nad)
