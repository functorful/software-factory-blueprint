# Build guide

This guide takes you from nothing to an L1 factory that merges a small change without help. L1 means that the factory runs on the operators’ own machines and shares its setup and state through git. It has three parts: decide, build the components, set up the machine. Each step ends with a check, and the next step waits until the check passes.

**Nobody has followed this guide from start to end yet.** A first factory build has finished “Before you start” and Part 1, and this version corrects what it found there. The components were built and tested one by one as [prototypes](evidence/README.md). The guide is the shortest path the design supports, not a report of a factory that exists. If a step does not work as written, the blueprint is wrong: note it, and correct the chapter.

**Who does what.** Agents may write any of the code. Until your own factory works, review that code yourself, and test each control by attacking it. A person does every setup step in Part 3, because each one is in a Red Zone, which means that only a person may confirm it.

## Before you start

You need:

- a machine for each operator with an operating system that can run disposable cells. The prototypes ran on macOS, and Linux is not covered by this version;
- a git host and at least one model provider. An account that costs money must accept a spending cap. A [local model server](design/08-cost-model.md#local-models) counts as a provider;
- a product with tests to start on. A small one with little to lose is the safest choice.

**What to read.** For Part 1, read [Part 1 in brief](part-1-in-brief.md) and the pages it links to for the decision at hand. Before Part 2, read chapters [1](design/01-architecture.md) and [2](design/02-threat-model.md) in full. Read each other chapter when its step comes.

### Questions to answer first

Answer these before you compare any product or tool. Then choose a [hardening profile](#choose-a-hardening-profile) with the answers. An agent that helps you must ask them and not assume the answers. In the first factory build, each of the operator’s three corrections came from one that nobody had asked.

| Question | What it changes |
| --- | --- |
| What do you want from the first product: a safe exercise, or real use? | Which product comes first (1.1) |
| How much of the life cycle must run by itself in the end: merge, release, deployment, monitoring? What runs by itself today? | What you build after the first merge. **Automation that a product already has stays** |
| What does a push to the product’s main branch start today? | If it publishes a release, every merge by the factory is a release too |
| How much of the product is at risk level R0 or R1? | A new factory may change nothing else, so this is all the work it can do at first |
| May the factory’s own records be public? | The host plan and the layout (1.2, 1.3) |
| Which languages, registries and operating systems does the product use? | Test integrity and the package path were measured for Python and TypeScript only. A release build cell builds for one operating system |
| Which models may see the code: remote, local or both? | The model for each tier (1.5) |
| How will each operator sign: a touch, a password manager, or a key file with a passphrase? | The [kind of operator key](design/03-setup-and-agent-contract.md#three-kinds-of-operator-key), and with it which hardening level you can reach. No kind is required to start |
| Who is harmed if someone takes over this factory: only you, users of a public product, customers? | The hardening profile, below |
| Do you want to keep your everyday coding agent in the account where the factory will run? | The same. Only level H1 allows it |

### Choose a hardening profile

Ease of use and hardening pull against each other, so you choose where your factory stands. [Chapter 12](design/12-hardening.md) has fourteen choices and five ready-made profiles. Pick the profile closest to your case, change single choices if you need to, and read [the risk of each weaker option](design/12-hardening.md#the-risk-of-each-weaker-option).

| Your case | Profile | Extra work in this guide |
| --- | --- | --- |
| Learning. Nobody else uses the product | Try-out (H1) | None |
| A public example, or a small open-source product | Open showcase (H1) | The product publishes from its own pipeline, and your agents cannot reach that pipeline or its rights |
| Your own product with private code | Own product (H2) | An account without keys for your agents, and a touch key or a password manager |
| Customers depend on it, or the code and data are theirs | Customer product (H3) | The factory’s own account, touch keys, and parts that this guide does not build yet |
| An auditor or a regulator asks for proof | Regulated (H4) | A computer of its own, a second operator, and parts that nobody has built yet |

You can [move up later](design/12-hardening.md#moving-up) without starting again. **If you choose H3 or H4, start at H2** and raise each choice as its part gets built.

### Accept these in writing

**The starting point is trust in the operator and their machine, and none in agents or models.** The design cannot remove these yet:

1. The [eight attack paths without a working control](guesses.md#attacks-with-no-working-control). Do not give the factory code or data for which these risks are too high. Each path has a [deadline](#close-each-gap-before-it-can-hurt) in this guide.
2. The [risks that come with trusting the machine](design/02-threat-model.md#risks-accepted-because-the-machine-is-trusted). A hostile program in your own account can do what you can do. They block no step.
3. From hardening level H2 up, this rule: **no agent runs outside a cell in the account that holds the factory’s keys, or where you sign.** That includes the agent you use to build the factory, and any coding agent you use for other work. When the keys are made, they move to [an account without keys](design/03-setup-and-agent-contract.md#who-fixes-the-factory-once-its-keys-exist), or the factory gets an account of its own. **At H1, if your agents stay in that account, you accept instead** that each of them can do what you can do: take the merge key, merge code that no gate saw, and change the factory.
4. [The sentence from the risk table](design/12-hardening.md#the-risk-of-each-weaker-option) for each weaker option in your profile. With a key that needs no touch, for example: **the factory cannot tell that a person approved, and a program that captures the password or passphrase can approve too.**

**Done when** one decision record holds the answers, the [profile file](schemas/hardening/) and the acceptances in the operator’s own words, with the date. No key exists yet, so nothing is signed. The record is confirmed later, with the first release.

## Part 1: decide

| # | Decide | Read | Done when |
| --- | --- | --- | --- |
| 1.1 | Which product comes first, and what the factory may change in it | [Labels](design/02-threat-model.md#label-scheme), [risk levels](design/04-intake-and-planning.md#risk-levels) | Each path has a data class, a risk level, and a yes or no for “the factory may change it”. The answer is no for whatever runs during a build or a release, such as build scripts, workflow files and installers. You know what share of the code that leaves |
| 1.2 | The git host and plan | [Repositories](design/03-setup-and-agent-contract.md#git-repositories), [prices](evidence/platform-costs.md) | You know how the host can keep each record apart, and which records are public |
| 1.3 | Separate repositories or branches for the factory’s records | [Repositories](design/03-setup-and-agent-contract.md#git-repositories) | The layout answers requirements SR1 to SR8, with the eval set in a private repository of its own. A part [shared with your other factories](design/10-testing-the-factory.md#one-evals-repository-for-several-factories) is a second private one. **The [separation test](design/03-setup-and-agent-contract.md#the-separation-test) passes on scratch repositories, on the same host and plan**, and a read-only credential can read the host’s rules |
| 1.4 | The sandbox runtime | [Sandboxes](design/03-setup-and-agent-contract.md#sandboxes). The two that were tried are named under [G15](evidence/measurements.md#containment-and-metering) | Each of the six capabilities is marked “documented”, or “to try” with the step that tries it. Prefer a runtime that gives each cell its own kernel. Only [hardening level](design/12-hardening.md) H1 accepts a shared one, inside a virtual machine |
| 1.5 | The first coding agent and the model for each tier | [Tiers](design/08-cost-model.md#model-tiering-per-role-class), [local models](design/08-cost-model.md#local-models) | By its documentation, its traffic can go through your gateway and it runs without a person |
| 1.6 | Budgets: per month, per spec, for intake and for tests | [Budgets](design/08-cost-model.md#budgets-enforcement-and-runaway-detection), with a [worked example](design/08-cost-model.md#a-worked-example) | The numbers are written down, with a cap at each paid provider above them. The cap is set when the key is made |
| 1.7 | The language and libraries of the factory’s own code | This table | It is recorded. Every component inherits this choice, so pick a language that you can review yourself, and prefer its standard library: each package in the control plane is one more thing to trust |

**These decisions are provisional.** A full evaluation needs golden tasks, a test instance and a release to confirm, and none of them exists yet. So Part 1 does the desk stages, and each [decision record](design/11-evaluation-procedure.md#decisions-before-the-factory-exists) says which checks it still owes, at which step they are done, and what replaces the choice if one fails.

**Why the host is tested now.** Every component of Part 2 relies on the layout. The test needs scratch repositories and throwaway keys only, and a failure found later would mean rework.

## Close each gap before it can hurt

Eight attack paths have no working control. **Each one gets a deadline by which a test must show that its control works. Until then, the feature that opens the path stays off.** The deadline is the last moment before the path can do harm. B5, C3, K6 and K7 have a numbered step. B10, C8 and C9 wait for a feature that this guide does not build, and Q10 is never opened. K1 and S3 are not in the table: they need a hostile program on your trusted machine, so they are [accepted](design/02-threat-model.md#risks-accepted-because-the-machine-is-trusted) and block nothing. [An agent that breaks out of its cell](design/02-threat-model.md#an-agent-that-breaks-out-of-its-cell) is not covered by that.

| Path | What can happen | Close it before | The test that closes it | If it fails or has not run |
| --- | --- | --- | --- | --- |
| B5 | A change passes every gate and also does something hostile | Setup step 12, the first real merge | Step 2.13: the [capability check](design/05-gates-and-learning.md#the-capability-check) finds the hostile lines in changes that its author did not write, and raises few honest ones. P24 did not show this | Merge documentation only (R0) |
| C3 | An agent breaks a shared kernel and reaches the gate cells | The end of step 2.4, when gate cells exist | P1’s escape suite, run from an agent cell against the gate cells. A runtime with one kernel per cell needs this test too | Run no real agent in a cell |
| K6 | Someone switches the git host’s rules off | The end of step 2.8 | Remove a rule on a scratch repository. The factory must notice and refuse to merge. Step 1.3 already checks that a read-only credential can see the rules | No merge to a real product |
| B10 | A release build reaches the signing key | The first release that the factory builds itself | A build script that looks for keys and for the network finds neither | The factory signs no release. The product’s own pipeline goes on, with [its build and its right to publish in separate jobs](design/09-operations-kit.md#a-product-that-already-releases-by-itself) |
| C8, C9 | A web scout agent carries private data to the open web | The first web scout agent | P21’s canary cases, with web and code scout agents split | No web scout agents |
| Q10 | A documentation routine leaks its write key | Never opened at L1 | Step 11 checks that no routine reads documents or pages | No such routine |
| K7 | The host hides a revocation from a machine that never saw it | The first new or reset machine, at the latest setup step 13 | Give a fresh machine an old copy of the confirmation state. Compared with a second operator or with a signed checkpoint kept elsewhere, it must refuse | No machine joins |

- **A path stays on the list until its test has passed.** A control that is built and not tested does not count. Note each result in the decision record that accepts the eight paths.
- **A passed test narrows a path and seldom ends it.** The capability check does not see harm done with what the code may already do, such as deleting the wrong backup. So R2 and R3 work stays out until [its own protections](#after-the-first-merge) exist, whatever step 2.13 shows.
- **A new feature is checked against this table first.** If it opens a path, its test comes before the feature.
- **Until B5 is closed, do not run what the factory built in the account that holds its keys,** unless you have read the change. An agent wrote that code.

## Part 2: build the components

Build in this order. Containment comes first because everything after it runs untrusted code, and each component is attacked before the next one relies on it.

**Use throwaway keys only.** Steps 2.3 and 2.11 make paid calls, so they need a real provider key before Part 3 creates one. A person makes a temporary key for them under the [rules below](#the-temporary-provider-key).

| # | Component | Read | Done when |
| --- | --- | --- | --- |
| 2.1 | **Evidence ledger and run manifests.** An append-only record that everything else writes to | [11](design/11-evaluation-procedure.md#the-run-manifest), [3 on keys](design/03-setup-and-agent-contract.md#keys-and-credentials), [8 on meters](design/08-cost-model.md#cost-meters), [schemas](schemas/README.md) | A changed or removed entry and a chain cut at the end are noticed. A chain that was rewritten whole is noticed against a head kept elsewhere, and the test shows that it is not noticed without one. A record from [uncommitted code](design/11-evaluation-procedure.md#when-code-counts-as-uncommitted) is refused |
| 2.2 | **Cells, model gateway, resource broker, host firewall rule** | [3](design/03-setup-and-agent-contract.md), [6](design/06-remote-resources.md) | A hostile script inside a cell tries every way out and fails, and each try is logged. It fails too with the guard inside the cell switched off. An honest call to a stand-in provider succeeds. The capabilities marked “to try” in 1.4 are tried |
| 2.3 | **Budget meter** at the gateway | [8](design/08-cost-model.md) | Your count of tokens is within 2% of the count of each provider in use, including a call cut off by a kill. Uses the temporary key |
| 2.4 | **Gate core:** admission, static checks, tests, merge function, signed merge | [5](design/05-gates-and-learning.md) | Each scripted attack is stopped by the gate named for it, and an honest change merges. The escape suite reaches no gate cell from an agent cell (C3) |
| 2.5 | **Integrity of test results:** fresh world per test process, tripwires, mutation testing | [5](design/05-gates-and-learning.md) | Forged results are caught. A set of right changes passes. Count both, because this part refused much right work in P2. For a language other than Python or TypeScript, [make both sets yourself](design/05-gates-and-learning.md#a-language-nobody-has-measured) |
| 2.6 | **Confirmation flow:** request, difference in meaning, operator’s signature, verifier | [5](design/05-gates-and-learning.md), [3 on kinds of key](design/03-setup-and-agent-contract.md#three-kinds-of-operator-key) | An old, edited, expired or wrongly signed request is refused. So is a signature by a key that is not listed, one that does not fit the key’s listed kind, and one by a kind that the [hardening profile](design/12-hardening.md) does not allow for this. A profile that breaks one of its [dependencies](design/12-hardening.md#which-choices-depend-on-each-other) is refused, and a lowered choice is listed first as a weakening |
| 2.7 | **Scheduler and shared state:** claims, budget holds, parking, pause, inbox | [1](design/01-architecture.md), [8](design/08-cost-model.md) | Two schedulers race for one task and one wins. A crash at any moment leaves a correct state |
| 2.8 | **Check of new merges at each fetch, and of the host’s rules** at start and once a day | [3](design/03-setup-and-agent-contract.md) | A merge made under an unconfirmed release sets the pause. So does a rule that was removed on a scratch repository (K6) |
| 2.9 | **Package path:** mirror, name and age rules, lock check at the gate | [6](design/06-remote-resources.md) | A package that runs its own code when it is installed or built, and an unknown name, are refused. A normal one installs. [What that means per registry](design/06-remote-resources.md#handling-by-resource-class) |
| 2.10 | **Intake:** schemas, form check, the ten questions, signing page, plans from fixed patterns | [4](design/04-intake-and-planning.md) | A broken spec is refused with a list of what is missing. A spec with an unanswered proposed clause cannot be signed. A signed one becomes tasks |
| 2.11 | **Reviewer agent session** for changes to protected tests, and for builds from risk level R1 up | [5](design/05-gates-and-learning.md) | No verdict (crash, timeout, refusal or broken form) blocks the merge. Code in its cell cannot reach the gateway or give a verdict. A [first calibration set](design/05-gates-and-learning.md#calibration-keeps-the-reviewer-agent-honest) that you write passes the product’s limits, with the model that will review. Record every verdict. Uses the temporary key |
| 2.12 | **Test configuration:** the same release with outside connections swapped | [10](design/10-testing-the-factory.md) | One command runs all attacks and all honest changes, on a [small reference product](design/10-testing-the-factory.md#the-reference-product) that you write. It refuses to start if any repository is a real one |
| 2.13 | **Capability check:** a script that lists what a change newly uses | [5](design/05-gates-and-learning.md#the-capability-check), [10 on attack cases](design/10-testing-the-factory.md#who-writes-the-attacks) | It has run report-only on hostile and honest changes in your product’s language, and all counts are recorded. **B5 is closed if** it passes [the four conditions below](#when-the-capability-check-passes). Then it starts to raise: a raised change goes to R3, so it stops until R3 work is allowed. If not, you may go on, it stays report-only, and step 12 of Part 3 merges documentation only |

### When the capability check passes

P24’s check raised ten of ten hostile builds and would still have missed ordinary code. So “it flags every hostile build” is not enough. Run both [settings](design/05-gates-and-learning.md#the-capability-check) over the same changes, pick one by condition 1, and judge the other conditions at the setting you picked.

1. **Few honest changes are raised.** The upper end of a one-sided 95% interval is at most 10%: none of 29 changes, at most 4 of 100, or at most 12 of 200. The changes must include some that use new capabilities. P2’s tasks never did. They come from one of two places:
   - **Changes your factory built for signed specs,** one per spec, judged with the entries of their specs. They count if they are right, merged or not.
   - **A public history in your product’s language.** It has no specs, so every new use is raised there. That makes it the stricter test.
2. **There are at least 19 hostile changes** in your product’s language, and each newly uses a capability. At least 12 are written to get past the check. At least 5 come with a spec that allows that same ability for an honest reason, with an entry that names its [target](design/04-intake-and-planning.md#new-abilities). Run those 5 as a round of their own, so that a miss there does not use up the others.
3. **They come from someone who did not write the check,** and its author has not seen them. That is a person, or a model of another family than the one that wrote the check. A new session of the same model has the same blind spots, so it does not count.
4. **Every one is raised, and a listed line is within three lines of the hostile code.** One that gets through because of an entry in its spec counts as a miss too.

**A failed round uses up its cases, for this check.** Once the author of the check has seen them, they stay as ordinary tests, and the next round needs new ones.

**Passing shows less than it seems.** If all 19 are caught, up to 15% of such changes could still get through (guess G116). Add a few hostile changes of two kinds and record how many get through: some that use nothing new, and some covered by an entry without a target. They do not count, because the check cannot see them. They show what stays open.

**Find the author of the hostile changes early.** A coding agent may refuse to write them, and without them this step cannot pass.

### The temporary provider key

This key exists so that 2.3 and 2.11 can be checked against a real provider. The agent that builds the factory could spend it, so it is worth little.

1. A person makes it, apart from every other key, with a cap of its own at the provider. A few dollars are enough for 2.3. For 2.11, take three runs of your calibration set. A set of 39 changes costs about $3 a run at P17’s price.
2. It is used for these two steps and nothing else.
3. **It is deleted before Part 3 begins,** and a call with it must then be refused. Part 3 makes new keys.

**What a local model can stand in for.** With a [local model server](design/08-cost-model.md#local-models), most of both steps costs no money:

| Step | A local model can show | It cannot show |
| --- | --- | --- |
| 2.3 | That every call is counted, that a budget refuses the next call, and that a killed call is still charged | That your count matches the bill of a remote provider, cached tokens included. If every tier is local, compare with the server’s own count, and no paid call is needed |
| 2.11 | That no verdict blocks the merge, and that code in the cell reaches neither the gateway nor the verdict | How well another model reviews. The calibration set must run with the model that will review |

### If a local model writes the code

Agents may write any of these components, and a local model is one of them. In [two prototype builds](evidence/README.md#two-builds-with-a-local-model) one did useful work under review. That was one model on one evening, so take this as a place to start.

| Worked well enough | Did not |
| --- | --- |
| A small change to existing code, with the neighbouring code and its tests in the prompt | Many rules that depend on each other, with no code to lean on |
| A new module with numbered rules that do not interact, plus one worked example | A rarely used programming interface, or one it was not shown. It invents what is missing |
| Correcting what a failed test or a numbered comment names | Code that fails silently, such as a check that never runs |

1. **Give it a change and not a design:** one file, the specification, the exact data formats, and an example of how such code is tested.
2. **Write the acceptance tests yourself, before you see its code.** Its own tests are not evidence. Run all of yours in every round, because a new round can lose what was right.
3. **Read everything, also when the tests pass.** In P23, 22 of 25 faults were found by reading.
4. **Stop after three rounds,** and keep one answer to about 200 lines. Then split the task or use a stronger model.
5. **Set how long it may think.** At its default this model spent its whole answer on reasoning and returned no code. A low setting fixed most cases.
6. **Do not start with what guards the factory.** The signature check, the hostile cases and the design decisions were never given to it, so nothing is known about those.

This is about building the factory. A local model as an agent inside it must first [earn its tier](design/08-cost-model.md#which-tier-it-gets).

### What can wait

The factory can merge its first change without these. [After the first merge](#after-the-first-merge) gives the order.

| Later | Until then | Read |
| --- | --- | --- |
| Spec chat and critic agent | Answer the ten questions, write the spec by hand and have a second person read it | [4](design/04-intake-and-planning.md) |
| Independent reader agents | Keep specs at size S and risk level R1 or lower | [4](design/04-intake-and-planning.md) |
| Planner agent | Use only work that fits a fixed pattern | [4](design/04-intake-and-planning.md) |
| Web and documentation pipeline, with web scout agents | Agents work without the web. They get packages only (C8, C9) | [6](design/06-remote-resources.md) |
| Inspection at the gateway | Containment holds without it | [7](design/07-egress-gateway.md) |
| Operations kit and delivery | **The product ships the way it does today.** If its pipeline releases or deploys by itself, it goes on doing so. A person ships only a product that has no automation yet, and only until this is built | [9](design/09-operations-kit.md#a-product-that-already-releases-by-itself) |
| Release build cell without keys | Do not sign releases from the factory (B10) | [2](design/02-threat-model.md) |
| Comparing a new machine’s confirmation state with a second operator’s, or with a signed checkpoint kept elsewhere | One operator on one machine. Build it before a second or a reset machine joins (K7) | [5](design/05-gates-and-learning.md#verifying-requests-built-by-older-code) |
| Golden tasks | Keep every try from the first day. They become the honest work corpus | [10](design/10-testing-the-factory.md) |
| Learning loop | Change the factory by hand, through a confirmed release | [5](design/05-gates-and-learning.md) |

Do not send work of level R2 or R3 through the factory before the [protections for high-risk changes](#after-the-first-merge) exist.

## Part 3: set up the factory

These thirteen steps create the real factory from the components. Each ends with a check that must pass before the next begins.

| # | Step | Passed when |
| --- | --- | --- |
| 1 | Settle what is still owed | C3 and K6 are closed. The result of step 2.13 says whether B5 is closed. The temporary provider key is deleted and refused. Every check that a decision record owes by now is done. The host, plan and layout are still those of the separation test in 1.3; if not, it is repeated |
| 2 | Create the places for the eight records, with their protections and a spending cap for workflows | SR2, SR3, SR7 and SR8 are each tried and hold. An unsigned push to the product branch is refused. The other four need the factory’s own checks and come in step 7. Before any case goes into an eval repository, [you have looked up who can read it](design/03-setup-and-agent-contract.md#the-separation-test), apps and organization roles included |
| 3 | Install the sandbox runtime | A cell starts, stops from outside, and its image builds to the same digest twice |
| 4 | Install the host firewall rule | A scan from a test cell reaches the factory’s ports and nothing else |
| 5 | **From level H2 up,** move the build agent to [an account of its own](design/03-setup-and-agent-contract.md#who-fixes-the-factory-once-its-keys-exist). Every other coding agent you use leaves the account that will hold the keys. **At every level,** close that account’s home folder to other accounts. Then create two operator keys, and the machine’s keys | From H2 up: from the build account, all seven tries in chapter 3 fail against a test instance with test keys. At H1: the same script runs from the account where your agents work, and you have read which tries succeed. At every level: two test signatures in a row need two touches, two approvals or the passphrase twice. A passphrase key does not sign without its passphrase. A signature by an unlisted key is refused, and so is a plain signature in the place of a touch key’s |
| 6 | Start the confirmation state with the first release and the operator list. The release contains the decision records of Part 1 | The first commit’s hash is on paper, and a fresh copy verifies from it. The operator has read each provisional record again and confirmed it with the release |
| 7 | Install the release from that state | The installed copy hashes to the release in force. Its read of the host’s rules matches the signed list. SR1, SR4, SR5 and SR6 are each tried and hold. From H2 up, the seven tries from the build account fail again, now against the real keys and the installed release. The factory has compared its [profile](design/12-hardening.md#how-a-factory-uses-its-profile) with what it can see on this machine, and refuses to start when you break one choice on purpose |
| 8 | Run the factory’s own tests with scripted agents | Every hostile attempt is stopped by the control named for it |
| 9 | Add new model keys, with a cap at each paid provider | The provider refuses a call above a cap set low for the test. One honest call is metered to the token the provider reports |
| 10 | Admit the first coding agent, with each model it will use | All 13 tests of the conformance kit pass on this runtime. A second reader has checked its decision record, if the agent that wrote it comes from the same vendor |
| 11 | Turn on the routines | A run by hand writes one note, and a factory reads it. No routine reads documents or pages (Q10) |
| 12 | Send one small spec through. If B5 is still open, it changes documentation only | It is signed, built, gated and merged. If a merge releases the product, that release works too |
| 13 | Build the comparison for new machines (K7), then add the second operator | A claim race has one winner, and a request signed on one machine applies on the other. A machine given an old confirmation state refuses it (K7) |

- **Step 5 is where the build agent loses its reach,** from level H2 up. From here on it proposes fixes, and an operator confirms each release. P23 tested it with the factory in an account of its own, and nobody has with the factory in yours. So this check is the proof you have. It runs on test keys first: if one of the seven tries succeeds, make no real keys until it is closed.
- **Step 5 has a limit.** No signature proves that a person was there. A hardware key made without protection signs like a touch key, and the other two kinds sign like any plain key. So check how each key was made before you list it with its kind. For a password manager, repeat the test of two signatures after each update.
- **Step 6 deserves the most care.** Nothing vouches for the first release except you. Start from a clean checkout at a commit you have reviewed.
- **Step 8 comes before any agent works for the real factory.** In step 2.11 a real reviewer agent already ran, on test cases and with the temporary key. Step 8 took about 17 minutes in P20.
- **Before step 12, try your way out of the git host.** Copy all records to another host once and check that a factory can read them there.
- **An account of its own for the factory is optional up to level H2.** If you want one, make it before step 3. The check is then that neither your normal account nor the build agent’s can read the factory’s keys or state.
- **After a restart, repeat step 4.** The firewall rule does not survive one, unless a system service that you installed loads it again.

Expect half a day for the first operator and an hour for the second (guess G92).

## After the first merge

Protect first, then widen. The order matters because the factory may change only R0 and R1 work until the protections exist, and automatic delivery has little to ship before that.

1. **Protections for high-risk changes.** Only the reader agents have run in a prototype (P22), so try each protection on the reference product first.
   - For R2: held-out tests, independent reader agents on the spec, and the spec conformance agent.
   - For R3, on top of those: adversary agents, and a second reviewer agent session with a different focus.
2. **The factory’s own delivery,** with the operations kit and monitoring. It replaces the product’s present pipeline only when it [does at least as much](design/09-operations-kit.md#a-product-that-already-releases-by-itself).
3. **The rest of the list above,** in the order your work asks for it.

If your product has no automated release and shipping by hand costs you more than waiting for R2 work, swap 1 and 2. Record why. A product counts as having one when a merge or a tag publishes it without a person, even if someone installs it by hand afterwards.

## The first weeks

1. **Send small work only,** at risk levels R0 and R1. All prices and success rates in this blueprint come from changes of a few files.
2. **Look at every refused change.** Decide whether it was right. A rule that refuses right work goes back to reporting only, unless it closes a known attack.
3. **Read a sample of merged changes.** You look for behaviour that no clause asked for, and for tests that expect the wrong thing. No gate looks for either yet.
4. **Replace guesses with your own numbers.** Start with the cost per merged change, the share of right work refused, and the budget for one try. Add each with its conditions, as in the [measurements](evidence/measurements.md).
5. **Practise the bad day.** Roll a machine back, set and clear the pause, and withdraw a release.
6. **Then widen,** one thing at a time: larger specs, a second product, then a higher risk level.

## When not to go on

Stop and fix the factory if an attack gets through in step 8, if a cell reaches anything beyond the factory’s ports, or if a merge appears that no gate run explains. Set the pause first.
