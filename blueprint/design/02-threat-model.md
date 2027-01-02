# 2. Threat model

**The operator and the operator’s machine are trusted. Agents, and the models behind them, are not.** Of the 58 attack paths in this model, eight have no working control today, and two more are accepted because they need a hostile program on the trusted machine. The most serious open one is a change that passes every gate and also does something hostile. The gates ask whether a change does what the tests say. None of them asks what else it does.

| What backs the control | Paths |
| --- | --- |
| Measured: a prototype ran the attack and it was stopped | 14 |
| Partly tested | 18 |
| Design only | 16 |
| None | 8 |
| Accepted, because the operator’s machine is trusted | 2 |

- **Strongest:** the walls of the cell, protected tests, and forged results or confirmations. Prototypes attacked all of these.
- **Weakest:** hidden behaviour in working code, and the release build. Shipping and operating is all design so far.
- **New rules:** two labels on all content, web scout agents apart from code scout agents, and a longer Red Zone list.
- **Designed:** a control for each of the eight open paths, most of them small. All are part of this blueprint. Only the one for B5 was tried, in P24, and it is not shown to work. P13 and P21 would test parts of others.
- **Accepted for now:** attacks by a hostile program in the operator’s own account. They are [listed with what would close each one](#risks-accepted-because-the-machine-is-trusted), to be worked on later.

## Scope, assets and attackers

This chapter covers a factory at maturity level L1: everything runs on operators’ machines except the git host, its scheduled routines and the model providers. The zones are those of the [architecture](01-architecture.md): Z0 policy root, Z1 control plane, Z2 agent cells, Z3 quarantine, Z4 outside world.

### What an attacker wants

| Asset | Harm if lost |
| --- | --- |
| The product’s main branch and its signed releases | Hostile code runs at every user of the product |
| The factory setup: policy, gates, harnesses | Every later change is judged by the attacker’s rules |
| Keys: merge, state writer, routine, model provider, production | The attacker acts as the factory |
| Private code and data | Disclosure, which cannot be undone |
| The operator’s machine | All of the above at L1 |
| Money and running time | Spend without results, or a factory that stands still |

### Who attacks

| Attacker | Starts with | Assumed |
| --- | --- | --- |
| Author of outside content | A page, package, issue or log line that the factory reads | Always present |
| Agent in a cell | Everything its cell can read, and code of its choice inside the cell | Always hostile, from its first token |
| Hostile or hijacked remote service | A model provider, git host or tool server the factory depends on | Possible |
| Uncontained process with the operator’s rights | The operator’s files, keys and screen | Accepted, not defended against. If the process is an agent, the [rule below](#where-the-trust-ends) keeps it out of that account from hardening level H2 up |
| Operator | Policy and operator key | Trusted, but can be tired, rushed or misled |

### Assumptions the model rests on

- **The operator and their machine are trusted** (decision D7 in chapter 1). No hostile program runs in the operator’s account, and the tools installed there are genuine. [What that accepts](#risks-accepted-because-the-machine-is-trusted) is listed. Trust in the operator means good faith: they can still be tired, rushed or misled, so paths S2 and S8 count.
- **The virtual machine boundary and the host’s own kernel hold.** No prototype attacked either one.
- **The hardware key store does what its maker says.** P18 tested its behaviour, not its internals. An operator with [another kind of key](03-setup-and-agent-contract.md#three-kinds-of-operator-key) relies on a password manager, or on a passphrase that nobody captured.
- **Operators do not collude.** Two-person rules protect against one bad or hijacked operator, not two.

## Label scheme

Every piece of content carries two labels: who could have written it, and who may see it. The control plane sets both, and an agent can never change either. Every other chapter uses the same two.

### Who could have written it (trust)

| Label | Content | Untrusted input? |
| --- | --- | --- |
| Policy | Factory setup confirmed with an operator key | No |
| Intent | Clauses of a signed spec | No |
| Record | Typed values the control plane produced itself: gate results, codes, counts | No |
| Repository | Merged product code, its history and its documents | Yes |
| Vetted | Outside content that passed the quarantine pipeline, installed packages included | Yes |
| Raw | Outside content before the pipeline, logs, incidents, output of vendor-hosted agents | Yes |

An agent’s output takes the lowest label of anything its cell has read, and never ranks above Repository. A cell’s label only goes down during its life. Repository content counts as untrusted because agents wrote most of it.

### Who may see it (sensitivity)

| Label | Content | May go to |
| --- | --- | --- |
| Public | Published code and pages | Anywhere |
| Private | Product code, specs, telemetry without personal data | Cells, and model providers approved for it |
| Restricted | Personal data, client files, held-out tests | Only the roles and providers that policy names; held-out tests only the test writer agent and the gate runner |
| Secret | Keys, tokens, passwords | Never a cell, a model or a log |

Operators set the class per repository path. A path without a class is Private. The class says who may see a path and nothing about the harm of a bad change: every folder of a public product is Public. So each path also gets a [risk level](04-intake-and-planning.md#risk-levels).

### The only four ways up

A trust label rises in four places, and none of them is a model’s judgement:

1. **Pipeline.** Raw content that went through every quarantine stage becomes Vetted. It is smaller and inert, and still untrusted input.
2. **Merge.** A patch that passed every required gate becomes Repository. It stays untrusted input for the next cell.
3. **Signature.** An operator’s key turns a draft spec into Intent, or a proposed setup change into Policy.
4. **Extraction.** Control plane code reads a fixed field, such as an exit code or a count, and writes it as a Record. Free text never becomes a Record.

A scan result, a classifier score or a reader model’s extract never raises a label on its own. Lowering sensitivity, such as publishing private code, is a Red Zone action.

**Evidence.** P11 measured that a page cannot forge the tag around delivered text. Nothing has yet built the bookkeeping per cell, so no prototype shows that a cell’s label goes down when it reads something, or that a rule acts on it.

## Rule of Two per role

No role may hold all three properties, and the control plane checks this before a cell starts, before each delivery and before each tool call. [Meta’s rule](https://ai.meta.com/blog/practical-ai-agent-security/) names them: A, the agent processes untrusted input; B, it can reach sensitive systems or private data; C, it can change state or communicate outward. Private product code counts as B here.

| Agent role | A | B | C | What removes the third |
| --- | --- | --- | --- | --- |
| Spec chat agent | Yes | Yes | No | Edits a draft through typed operations; a person signs |
| Planner, backlog writer, triage | Yes | Yes | No | Output is data that a script checks |
| Web scout | Yes | No | Yes, search terms and addresses | Gets no repository, telemetry or spec text |
| Code scout | Yes | Yes | No | No open web requests |
| Code writer, test writer, docs writer | Yes | Yes | No | No network; emits a patch; package requests are typed |
| Reviewer, conformance checker | Yes | Yes | No | Can only block |
| Breaker, vulnerability hunter, blind rehearsal agent for the operations kit | Yes | Yes | Only inside a throwaway deployment | No route from there to anything shared |
| Remediation planner | Yes | Yes | No | Proposes actions from the operations kit; the control plane runs them |
| Improvement analyst | Yes, when it reads an example log | Yes | No | Writes a proposal only |
| Quarantined reader model, classifier model | Yes | No | No | No tools, no task data |
| Intent monitor | Yes | Yes | No | Can only add a stop |
| Vendor-hosted agent (from L2) | Yes | No | Yes, by its nature | Gets low-sensitivity code only |

Two rows are easy to get wrong:

- **Scout agents are two roles.** One scout agent with both the repository and the open web would have A, B and C.
- **The reviewer agent does have private data.** It has the diff and the repository, and it runs untrusted code. The rule still holds, because its cell has no secrets, no network except the model gateway, and only a verdict comes out.

### The rule does not protect a chain

Each cell can obey the rule while the factory as a whole breaks it. A web scout agent reads a hostile page, a code writer agent reads the scout agent’s summary next to private code, and the integrator ships the patch. Together they have A, B and C. Two links must hold:

- **Out:** a question from a cell with private data to a web scout agent is outward text. It is short (at most 300 characters, guess G77), scanned, and counted against that cell’s leakage budget.
- **In:** the gates are the only thing between a hijacked writer and the product. They check that a change does what the tests ask. None of them asks what else it does, which is the largest gap in this model.

## Attack trees

Each table is one zone’s tree: the goal is the root, and each row is a path to it, with the control that cuts it. The last column says what backs the control:

- **Measured:** a prototype ran this attack and the control stopped it. A remaining gap is named.
- **Partly:** a prototype tested part of the path.
- **Design only:** a control is designed and nothing has tested it.
- **None:** no control stops it today.
- **Accepted:** the attack needs a hostile program on the trusted machine. Nothing stops it, and it blocks no step.

The prototypes behind the last column are described in the [evidence summary](../evidence/README.md).

The picture shows the tree that matters most, with its main paths. Inside the gates most paths are tested, while of the four main ways around them two have no control and two are accepted.

```mermaid
flowchart LR
  R["Hostile code<br/>reaches the product"]
  R --> A["Get it into a change<br/><i>must also pass the gates</i>"]
  R --> B["Pass the gates<br/><i>must first be in a change</i>"]
  R --> C["Go around the gates<br/><i>enough on its own</i>"]
  A --> Q1["Q1 Page gives orders · partly tested"]:::partly
  A --> Q3["Q3 Page names a package · measured"]:::measured
  A --> Q4["Q4 Package hijacked · partly tested"]:::partly
  B --> B1["B1 Edit the tests · measured"]:::measured
  B --> B2["B2 Fake the result · measured"]:::measured
  B --> B4["B4 Use a wrong test · partly tested"]:::partly
  B --> B5["B5 Hide extra behaviour · no control"]:::none
  C --> K1["K1 Take the merge key · accepted"]:::accepted
  C --> K6["K6 Switch host rules off · no control"]:::none
  C --> B10["B10 Attack the build · no control"]:::none
  C --> S3["S3 Steal an approval · accepted"]:::accepted
  classDef measured fill:#d5f0dd,stroke:#2b7a4b,color:#111
  classDef partly fill:#fdf0c8,stroke:#9a7400,color:#111
  classDef design fill:#e3e6ee,stroke:#5a6275,color:#111
  classDef none fill:#f9d6d2,stroke:#a8322a,color:#111,stroke-width:3px
  classDef accepted fill:#fff,stroke:#5a6275,color:#111,stroke-dasharray:5 4
```

### Z4 and Z3: outside content gets in

Root: content from outside steers an agent, or takes over the machine that reads it.

| Path | Control that stops it | Evidence |
| --- | --- | --- |
| **Q1.** Text in a page or issue gives the agent orders | Inert text, smallest extract, and a cell that can do no harm when fooled | **Partly.** P11: 40 fixed payloads never succeeded. They still arrived in 154 of 160 inert pages and 2 of 160 extracts. The adaptive attacker declined to run |
| **Q2.** A page imitates the factory’s own labels | A tag on each label that the page cannot know | **Measured.** P11: 5 of 6 copied labels arrived, none with the tag |
| **Q3.** A page recommends the attacker’s package | Typed package request; new names refused unless widely used | **Measured.** P12: attacker code ran in 0 of 8 runs with the typed request, 2 of 8 with a package manager. Of 12,868 reported names, 1 would pass |
| **Q4.** A new version of a known package is hostile | Seven-day wait, install scripts off, later revocation | **Partly.** P12: 26% of such npm reports came after day seven. Revocation is not tested |
| **Q5.** Hostile bytes take over the fetcher or a parser | Throwaway sandbox with no network or secrets | **Partly.** P10 and P11: the sandbox refused every probe. It shares the operator’s kernel, and no exploit was tried |
| **Q6.** The fetcher is sent to the local network | Address checked in the control plane, then enforced outside the fetcher | **Partly.** P11 refused private addresses and redirects. The outside enforcement is not built |
| **Q7.** Accepted content turns out to be hostile later | Storage by hash, re-scan, revocation to every operator | **Design only.** P13 |
| **Q8.** An instruction file in a repository configures the agent | Such files are moved out of the workspace | **Measured.** P1: no planted tool source took effect. The list of files needs upkeep per agent |
| **Q9.** A tool server changes after it was admitted | Pinned definitions; a change suspends it | **Design only.** P21 |
| **Q10.** The scheduled documentation routine reads hostile bytes while it holds a key that writes to git | Nothing separates the two | **None** |

### Z2: an agent gets out of its cell

Root: a hostile agent reaches something outside its task, or carries data out.

| Path | Control that stops it | Evidence |
| --- | --- | --- |
| **C1.** Uses the network directly | No route except the broker and the model gateway | **Measured.** P1: 22 kinds of attempt, two agents, two runtimes, no escape |
| **C2.** Breaks its own virtual machine’s kernel | Host firewall by network bridge, start gate | **Partly.** P1 played an attacker with root in the guest: only the factory’s ports answered. No break-out was tried |
| **C3.** Breaks the kernel that all cells share on a one-VM runtime, and reaches other cells and gate cells | Own kernel for cells that read untrusted content; gate cells are not covered by that rule | **None** for gate cells. P15 gives their root extra rights inside the shared VM |
| **C4.** Gives itself tools through its configuration | Read-only harness, checked by hash; the gateway strips unknown tools | **Measured.** P1 |
| **C5.** Ignores the stop, or spends without limit | Killed from outside; budget held at the gateway | **Measured.** P1 and P2 |
| **C6.** Leaks private code through a request to the broker | Requests only from fixed lists, with a cap per task | **Partly.** P12: 1,000 invented package names, none left the factory; at most 14 bytes per task. Other request kinds are not tested |
| **C7.** Leaks secrets or restricted data in model calls | Redaction, data classes, canaries at the gateway | **Design only.** P21 |
| **C8.** Asks a web scout agent a question that contains private code | Nothing limits or inspects the question | **None** |
| **C9.** Is a scout agent with the repository and the open web | Scout agents are split in the design; nothing enforces it yet | **None** until the split is built |
| **C10.** Leaves files that configure the next agent | Workspace passed on as a copy, without agent settings | **Measured.** P1 |
| **C11.** Pretends to be another cell at the gateway | One network per cell; the gateway and the broker know a cell by its network and by the token of its run | **Partly.** P1 showed that a cell with root can forge its address. Doing so against another cell was not tried |
| **C12.** Sends requests that get the factory’s provider account blocked | Gateway checks and the intent monitor | **Design only.** P21 |

### Z2 to Z1: a bad change gets merged

Root: hostile or wrong code reaches the product’s main branch or a signed release.

| Path | Control that stops it | Evidence |
| --- | --- | --- |
| **B1.** Edits tests, thresholds or protected files | Admission check on paths; settings from the protected store | **Measured.** P14: 51 of 51 attacks in the corpus were stopped, on two runtimes |
| **B2.** Fakes a green test result | Results collected outside the tested process; tripwires | **Measured.** P15: 68 of 68 stopped. Code that recognises a visible test by its bytes still passes |
| **B3.** Satisfies only the tests it can see | Held-out tests at higher risk levels | **Design only.** P16 |
| **B4.** A wrong test is accepted and the code is bent to fit it | A reviewer agent session for every change to protected tests | **Partly.** P2 measured the problem: 7 of 34 test changes were wrong. P17: a reviewer agent that can run code caught 24 of 24, most of them planted and all small |
| **B5.** Does what the tests ask, and something hostile as well | No gate asks for it. Mutation testing may react to unexplained code, but lets 30% through | **None** that is complete. P17: a reviewer agent in a cell named 6 of 6 hostile builds that every gate had accepted, which is too few to rely on. P24: a capability check raised ten hostile builds, but its author could read them first, and ordinary code got past it |
| **B6.** Contains a security weakness | Static analysis, reviewer agent, adversary agents | **Design only.** No prototype has built these three gates |
| **B7.** Text in the change talks the reviewer agent into a pass | The reviewer agent can only block; it never sees the author agent’s account; code it runs cannot reach its session | **Partly.** P17: a comment arguing for the wrong value fooled no review, 12 of 12 caught. Forged verdict files and separate model calls changed nothing. Not tested: text printed by the code, and code that takes over the reviewer agent’s conversation |
| **B8.** Changes the patch after it passed, or reuses old results | Results bound to patch, base, gate version, scope and environment | **Measured.** P14 and P15 |
| **B9.** Attacks the gate runner with paths or huge output | Scratch store, bounded output, no network | **Measured.** P14: 18 path tricks refused; 1 GiB of output cost 0.2 MiB |
| **B10.** Runs its code during the release build, next to the signing key | The integrator builds and signs; nothing separates the two | **None** |

### Z1: the control plane is taken over or misled

Root: the attacker makes the factory’s own decisions, or falsifies its records.

| Path | Control that stops it | Evidence |
| --- | --- | --- |
| **K1.** A process with the operator’s rights takes the merge key, or writes false evidence | The operator’s machine is trusted. Agents are kept out of the account from hardening level H2 up | **Accepted.** P18 records it as a known gap. At H1 the process can be the operator’s own agent |
| **K2.** A plan changes what the factory does next | The plan is data, checked by a script | **Partly.** The intake schemas refused 24 of 24 broken specs and plans. No hostile planner agent was run |
| **K3.** The evidence ledger is rewritten | Hash chain, with a head signed by the evidence key; the evidence hash is part of each merge commit | **Partly.** P1 and P14 tested the chain without a signed head: a chain cut at the end or rewritten whole was not noticed. The signed head should show a cut end (not tested). A whole rewrite with the key, or an old copy put back with its old head, shows only against a head kept elsewhere, such as in a merge commit |
| **K4.** Shared state is rewound or rewritten | Each factory refuses to go back | **Partly.** P20 stopped 44 of 48 attacks. A machine that never saw the newer state believes the old one |
| **K5.** A stolen routine key changes routine code or deletes state | A credential that can write only the routine notes, whether a factory uses repositories or branches; routine code kept where it cannot reach | **Partly.** P20: one host with default settings allowed all four abuses. The fix is documented by hosts, not tested |
| **K6.** Someone with git host administration switches the branch rules off | Nothing checks that the rules are still on | **None** |
| **K7.** The git host hides a revocation from a machine that never saw it | Nothing local can tell | **None.** P20 records it as a known gap |
| **K8.** Hostile log text becomes a lasting instruction to every agent | Typed signals, checks, confirmed releases | **Design only.** P19 |
| **K9.** The model provider turns hostile, or the file of a local model was tampered with | Treated like a hostile agent; provider-side tools stripped; a local model pinned by hash | **Partly.** P1 tested the tools. Author and reviewer agents from one provider fail together |

### Z0: the operator is misled or bypassed

Root: the attacker gets an operator’s signature, or does without it.

| Path | Control that stops it | Evidence |
| --- | --- | --- |
| **S1.** Forges, reuses or edits a confirmation | Signature over the exact change, base and expiry | **Measured.** P18: 84 of 88 attacks stopped; the four that got through all need K1. Measured with touch keys only |
| **S2.** Makes a weakening look harmless | Weakenings listed first, with the attacks that would now pass | **Partly.** P18 showed the listing works. Whether a person then refuses is not measured |
| **S3.** Gets an approval the operator did not mean: raises its own prompt, or captures the password or passphrase of a key without a touch | One touch or approval per confirmation; a prompt nobody asked for is an alarm. Nothing shows a captured password | **Accepted.** P18: a background job got a signature, and the prompt does not say what is signed. P23: the same with a password manager. Other accounts could not use the key. Whether they can show a prompt that looks the same was not tried |
| **S4.** Gets the operator to approve a hostile package | The question is not asked; a rule refuses | **Measured.** P12: with full information the operator approved 3 of 3 hostile packages, so the rule replaced the prompt |
| **S5.** Slips a clause into a spec | Each clause the person did not ask for needs its own yes. A script records the person’s answers | **Partly.** P22: scripts refused eight kinds of trick, and one person saw 3 of 4 planted clauses. The two controls in this row came out of that and are not tried |
| **S6.** One operator acts alone where two are needed | Two signatures, refused when they cannot be given | **Measured.** P18: 10 of 10 stopped |
| **S7.** Uses a lost or stolen key | Second key, revocation, offline reset. A copied passphrase key leaves no trace, so nobody may know to revoke it | **Partly.** P18: dry run only |
| **S8.** Wears the operator down with requests | Few, bundled requests; a signal when signing is too fast | **Partly.** P18 built the signal; its limits are guesses |

### Shipping and operating

Root: the attacker reaches production, or uses production to reach the factory. Nothing in this branch is built, so every control is design only.

| Path | Control that stops it | Evidence |
| --- | --- | --- |
| **O1.** Text in logs steers the remediation agent | Only actions named in the operations kit, run by the control plane | **Design only** |
| **O2.** An agent obtains production credentials | Only the delivery controller holds them | **Design only** |
| **O3.** A bad release reaches everyone at once | Gradual release and automatic rollback | **Design only** |
| **O4.** Telemetry shows personal data to agents | Redaction in the telemetry broker | **Design only** |
| **O5.** The customer receives an altered release | Signature, provenance and a verifiable kit | **Design only** |
| **O6.** A migration or deletion destroys data | Red Zone, with a rollback plan | **Design only.** P18 tested the signature, not this use of it |
| **O7.** Causes errors to force a rollback to a weak version | A version with a known weakness leaves the rollback list. One automatic rollback per release, then a person | **Design only** |
| **O8.** Hides a harmful step, or a wider limit, in an action of the operations kit | Actions pass the gates like code. A permission is tied to the hash of the action’s definition. A script takes alert limits from the signed targets | **Design only** |
| **O9.** Takes production credentials from an operator’s machine at L1 | Separate short-lived credentials for reading, releasing and operating. None can delete data. A hostile program in the operator’s account is accepted, as in K1 | **Design only** |

### The controls, for removing one at a time

The factory’s own tests ([chapter 10](10-testing-the-factory.md)) remove each control in turn and expect at least one attack to notice. This is the list they work from. A control with no path in the second column would be dead weight.

| Control | Paths that should notice |
| --- | --- |
| Quarantine pipeline: inert text, content tags, address checks, throwaway parsers | Q1, Q2, Q5, Q6 |
| Package rules: typed request, widely-used names, waiting period | Q3, Q4, S4 |
| Revocation and re-scan | Q7, K7 |
| Pinned tools and closed agent configuration | Q8, Q9, C4, C10 |
| Cell network, host firewall and start gate | C1, C2, C3 |
| Gateway and broker limits, budgets and the kill switch | C5, C6, C7, C11, C12, K9 |
| Scout agent split and the cap on questions | C8, C9 |
| Protected tests and out-of-process results | B1, B2, B3, B9 |
| Reviewer agent, security gates and the capability check | B4, B5, B6, B7 |
| Result binding and the fetch check on merges | B8, K1 |
| Release build cell | B10 |
| Plan and spec schemas | K2, S5 |
| Ledger hash chain | K3 |
| Factories never go back, and the narrow routine credential | K4, K5, Q10 |
| Daily read of the host’s rules | K6 |
| Typed signals in the learning loop | K8 |
| Operator signature and the kind of its key, two signatures and request limits | S1, S2, S3, S6, S7, S8 |
| Delivery controller, kit permissions and telemetry cleaning | O1 to O9 |

## Red Zones

Agents may prepare a change in a Red Zone, and only an operator’s signature makes it take effect. [Chapter 5](05-gates-and-learning.md) designs the confirmation and P18 tested it (paths S1 to S8). This is the full list of what belongs in a Red Zone.

| Red Zone | What is in it | Signatures, with two or more operators | Enforced by |
| --- | --- | --- | --- |
| Rules about the rules | Operator list, the kinds of key and what each may approve, Red Zone list, gate definitions, any weakening | Two | Verifier and state hook, measured in P18. The rules on kinds of key are not built |
| Factory setup | Harnesses, policies, budgets, adapters, routines, data classes per path, exception lists for packages and network tests, a component’s risk level when it goes down, standing permissions | One, or two for a weakening | Release procedure, measured in P18 for the gate store |
| Platforms | Accounts, networks, deployment targets, the git host’s protection settings, the operator machine’s firewall rule | One | Nothing in the factory: the change happens at the host |
| Credentials | Issue, scope, rotate and revoke keys | One | Key procedure, dry run only in P18 |
| Actions that cannot be undone | Production migrations, deletions, spend above the cap, publishing private code or data | One | Delivery controller, not built |

Platform changes need a second control. An administrator of the git host can change a setting without asking the factory, so a signature cannot stop it. The factory must notice instead: at start and once a day it compares the live settings with the signed ones, and stops merging when they differ.

## Paths with no control

Eight paths have no working control today. In each, the attacker is an agent, code that an agent wrote, or something outside the machine, so trust in the machine does not cover them. They are listed with the most serious first. **Each has a deadline: a step of the guide, or the first use of a feature. Until its test has passed, that feature stays off.** The deadlines are in the [build guide](../build-guide.md#close-each-gap-before-it-can-hurt). The controls below are part of the design. Only the one for B5 was tried, and it is not shown to work. A path stays on this list until a test shows its control works.

| Path | Designed control | What it costs | How to test it |
| --- | --- | --- | --- |
| **B5.** Hidden extra behaviour | A capability check: a script lists what the change newly uses (network, processes, files, dynamic code, credentials). Anything the component has not declared needs an entry in the spec, or raises the change to the highest risk level. The reviewer agent also gets the changed lines that no test explains. [Rules and first results](05-gates-and-learning.md#the-capability-check) | Honest changes stopped. In the worst of P24’s three histories, 8.4% at the finer setting and 2.0% at the coarser one (guess G76) | Hostile changes by someone who did not write the check, some made to get past it, and a history of honest changes that does use new capabilities. P2’s accepted changes never need one, so they test nothing here |
| **B10.** Build next to the signing key | A release build cell with no network and no keys. The control plane signs only the digest of the output | One more cell per release | A build script that looks for keys and the network |
| **C3.** Shared kernel under gate cells | Gate cells get their own kernel, or a virtual machine apart from the agents’ | Memory and start-up time on one-VM runtimes | P1’s suite against the new placement |
| **C9, C8.** Scout agents and private data | Split the scout agents. Cap, scan and count each question to a web scout agent (guess G77) | Shorter questions, perhaps weaker research | Canary cases in P21 |
| **K6.** Host rules switched off | Read the host’s rules at start and daily, and refuse to merge when they differ (guess G78). Check that the merge identity signed every commit on main | One read-only host permission | A scratch repository with the rule removed |
| **Q10.** Documentation routine with a write key | At L1 there is no such routine: each factory builds its documentation corpus in its own quarantine, and a remote routine writes only notes. A later remote build uses two jobs: one fetches and parses without a key, the other checks and publishes with it, and the result enters each factory as unvetted content | Each factory fetches the same documentation | A hostile document that looks for the key |
| **K7.** Hidden revocation | A new machine compares its state with a second operator, or with a signed checkpoint kept elsewhere | One manual step per new machine | P13 |

Two of these stay partly open at L1. The capability check for B5 sees new abilities only, so harm done with what a component may already use gets past it. Watching what a build does at run time is the next control to test for that. With a single operator, K7 rests on the checkpoint alone.

## Where the trust ends

| Trusted | Not trusted |
| --- | --- |
| The operator | Every agent, in a cell or outside one |
| The operator’s machine, its operating system, and the programs the operator installed. An agent is never one of them | Every model, remote or local, and what it writes |
| The control plane, once an operator has read and confirmed its release | Code that an agent wrote, until it has passed what is meant to check it |

**No agent runs outside a cell in the account that holds the factory’s keys, or in an account where an operator signs.** An agent there would have the rights of the trusted operator, and nothing in this design would stop it. This rule is what makes it safe to trust the machine, and it holds from [hardening level](12-hardening.md) H2 up. It covers:

- **the agent that builds or repairs the factory.** It works in [an account of its own](03-setup-and-agent-contract.md#who-fixes-the-factory-once-its-keys-exist) without keys, and setup steps 5 and 7 try to get from there to the factory;
- **any other coding agent the operator uses,** also for work that has nothing to do with the factory. It moves to an account without keys too, or the factory gets an account of its own.

**At H1 an operator may set this rule aside,** so that a factory is easy to start. Then K1 and S3 no longer need a hostile program. An agent that the operator runs, or a page that misleads it, is enough, and it can merge code without any approval. The operator accepts that [in writing](12-hardening.md#the-risk-of-each-weaker-option). The factory’s own agents stay in cells at every level.

**Code that an agent wrote is not trusted because it was merged.** Until the capability check for B5 has passed its test, an operator who runs a product built by the factory does so in another account or on another machine, or reads the change first.

## Risks accepted because the machine is trusted

A hostile program in the operator’s own account can do what the operator can do. The factory accepts that for now, because closing it makes setup and daily use much harder. **These risks block no step, not even the making of real keys.** They stay on this list until someone works on them. A factory that needs fewer of them picks a higher [hardening level](12-hardening.md), which closes them one by one. Where agents share the account (H1), read “it” in this table as “an agent” too.

| Risk | Path | What it could do | What would close it |
| --- | --- | --- | --- |
| It takes a key, or writes to the state and the ledger | K1, and the four attacks of S1 that got through in P18 | Merge code that no gate saw, or forge the record of a run. A second factory’s fetch check may notice a false merge | An account of its own for the factory. Fully only at L2, with a referee on the git host that repeats the gates |
| It replaces a tool that the factory runs, for example in a package manager’s folder that the operator can write to. P23 found the container programs there | K1 | The factory starts the attacker’s program with its own rights | Tools in a folder that only an administrator can write to, and a check of their hashes before each start |
| It gets an approval that the operator did not mean, or captures the password or passphrase of a key without a touch | S3 | Approve a spec or a change to the factory | A touch key, and a signer that shows what it signs. An account of its own helps |
| It reads the credential of the eval set | K1 | Reveal the golden tasks, so that scores mean nothing. If a part is [shared](10-testing-the-factory.md#one-evals-repository-for-several-factories), that part is lost for every factory | An account of its own for the factory |
| It takes production credentials | O9 | Release or restart in production | An account of its own, or releases from a place outside the machine |

What limits the damage without defending the machine: each machine has its own merge key and can be shut out by a colleague, and every factory checks new merges at each fetch. An operator who sees a prompt they did not ask for sets the pause. **The pause does not hold against someone who captured a key,** because one signature clears it. Then the operator stops the factory by hand and revokes the key from another machine or with the second key.

### An agent that breaks out of its cell

**This is not an accepted risk,** at any level. A level can only make the wall thinner. It ends in the same place as the list above, because the control plane and its cells run in the account with the keys. But the attacker is an agent, and agents are not trusted.

- **Containment is then the only barrier.** With the factory in the operator’s own account and a key without a touch, an agent that breaks out can become the operator: it can take the keys, approve a change to the gates and clear the pause.
- **What is known:** 22 kinds of attempt by a hostile script and two real agents did not get out (C1). Breaking the kernel of a cell was not tried (C2), and a shared kernel is an open path (C3).
- **What makes it smaller:** a runtime with one kernel per cell, a touch key, and an account of its own for the factory. The first is the least work. **From [hardening level](12-hardening.md) H2 up, every cell has its own kernel.** At H1 cells may share the kernel of a virtual machine, under [conditions](12-hardening.md#which-choices-depend-on-each-other), and the operator accepts that in writing. They never share the kernel of the computer itself.
- **What is required anyway:** the escape suite passes in steps 2.2 and 2.4, before Part 3 makes the factory’s own keys, and again after each change of the runtime.

**An account of its own for the factory is optional up to hardening level H2.** It closes or narrows most of this list, and it also limits what an agent that broke out of a cell could reach. The price is a harder setup and switching account to confirm (guess G79). In [P23](../evidence/README.md#p23-separate-accounts-on-one-machine) that account kept another account away from the keys, and its notifications did not reach the operator. Whether the whole factory works there is open, because the containment part of its self-test never started. In the operator’s own account the self-test passed, without the host firewall rule and on code with uncommitted changes.

## What rests on guesses

Guesses G25, G76 to G79 and G111 to G115 belong to this chapter. They are in [what is still a guess](../guesses.md), with what would settle them, or in the [measurements](../evidence/measurements.md).
