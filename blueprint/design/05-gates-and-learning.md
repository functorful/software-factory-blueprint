# 5. Verification gates and self-improvement

A change merges only when a deterministic function of hash-bound gate results says so; no agent output can ever count as approval. This chapter details that rule for the [architecture](01-architecture.md) and turns the factory's self-improvement into a release process the operator confirms.

- **Gates.** Eight gate layers run cheapest first inside the gate runner (Z1). Six are deterministic. Judge agents (such as the reviewer agent) can only block. Adversary agents produce findings that count only after the gate runner reproduces them.
- **Tests.** Protected tests are owned by a separate test writer cell, split into visible examples and held-out acceptance tests at the risk tiers where that pays off, graded by mutation testing, and checked at run time with tripwire tests so code under test cannot forge a green result.
- **Reviewer agent.** A fresh session that never sees the author agent’s narrative, in a cell where it can run code, with an output schema that has no approve value. No verdict means no merge.
- **Self-improvement.** Learning reads typed signals from the evidence ledger, not raw logs. Agent proposals become versioned factory releases, replayed against a golden task set and confirmed as a batch with a signed, hash-bound confirmation.
- **Testing.** A gate attack corpus of hostile scripted agents runs on every factory change; the reviewer agent is measured on a fixed set of labelled changes and the learning loop with poisoned inputs, both read as rates.

**What is tested.** The gate core (P14), the test result checks (P15) and the confirmation flow (P18) were built and attacked with scripted agents, and P2 ran the gates on honest work from real agents. P17 ran the reviewer agent on 71 small test changes and, more lightly, on 22 builds. P24 ran the capability check on honest changes. The adversary agents, the split between visible and held-out tests, and the learning loop have never run.

Numbers marked *(guess)* are starting values to tune, not findings.

## Threat model for gates and learning

Every attack below assumes the agent is compromised from its first token, as the architecture does. Each row names the control in this chapter that answers it.

| # | Attack | Who | Answered by |
| --- | --- | --- | --- |
| GA1 | Edit, skip or delete a test; lower a coverage or lint threshold; edit CI or gate config | Worker agent | Diff policy (G0), gate config read only from the protected gate store |
| GA2 | Add suppression markers (lint ignore, type ignore, skip decorators) | Worker agent | Suppression budget in G1, zero by default |
| GA3 | Code under test forges the result: patches the test framework, exits early with success, sniffs the test environment | Worker agent | Out-of-process result collection and tripwire tests (G2) |
| GA4 | Hard-code expected outputs once tests are visible | Worker agent | Held-out acceptance tests, property-based tests, randomised fixtures |
| GA5 | Weak or vacuous tests that any code passes | Test writer agent | Red-on-base check and mutation score (G3) |
| GA6 | Text in the diff talks the reviewer agent into a pass ("already approved", hidden Unicode) | Worker agent, anyone who wrote the input | Reviewer agent can only block; deterministic gates are binding |
| GA7 | Inject the reviewer agent into blocking everything (denial of service) | Anyone who wrote the input | Fails closed; block-rate alarm; park and re-plan |
| GA8 | Retry until a flaky gate goes green | Worker agent | Retry budget per task; flaky tests quarantined by the gate runner, not by agents |
| GA9 | Poison factory memory through logs, retros or issue text so that every future agent loads it | Anyone who reaches a log | Typed signals, proposal pipeline, Red Zone release |
| GA10 | Weaken a gate or eval through a factory change that looks harmless | Analyst agent | Semantic policy diff, attack corpus replay, held-out evals |
| GA11 | Mislead the operator at confirmation (summary hides the real change, or sheer volume causes rubber-stamping) | Analyst agent | Deterministic evidence, batching, confirmation budget |
| GA12 | Replay or reuse an old confirmation; edit after confirming | Any agent | Signature bound to the exact change hash and base version, with expiry |
| GA13 | Author and reviewer agents share a model's blind spot | Model choice | Adversary agents, mutation testing, the fixed calibration set |

Out of scope here: a compromised operator machine or operator key, since the operator machine is trusted by decision. With a touch key, the confirmation design still forces a physical step, so an agent that escapes its sandbox on that machine cannot produce a confirmation alone. The [other two kinds of key](03-setup-and-agent-contract.md#three-kinds-of-operator-key) do not give that protection. Which kinds count for what depends on the factory’s [hardening level](12-hardening.md).

## Gate architecture

The merge decision is a pure function in the gate runner: required gates for the change's risk tier all passed, no judge agent blocked, and the evidence record is complete. Nothing an agent emits is an input that can turn a no into a yes.

```mermaid
flowchart TB
  C["Candidate: base plus patch"]
  subgraph D["Deterministic core, cheapest first; no agent can write it"]
    direction LR
    G0["G0<br/>Admission"] --> G1["G1<br/>Static"] --> G2["G2<br/>Behaviour"] --> G3["G3<br/>Test strength"] --> G4["G4<br/>Security"] --> G5["G5<br/>Architecture"]
  end
  subgraph M["Model gates see only candidates that passed the core"]
    direction LR
    G6["G6 Judge agents<br/><i>can only block</i>"] --> G7["G7 Adversary agents<br/><i>count once reproduced</i>"]
  end
  F["<b>Merge function</b><br/>all required gates pass, no block;<br/>results bound to patch hash, base commit,<br/>gate-set version, task scope<br/>and dependency environment"]
  R["<b>Rejection report to the worker agent</b><br/><i>held-out tests: only the clause<br/>and the kind of case;<br/>after 2, the task parks</i>"]
  C --> D --> M --> F
  D & M -.->|any failure or block| R
```

A candidate flows through the core first; model gates can add a no but never a yes, and every no returns to the worker agent as a structured report.

### The gate layers

| Layer | What it checks | Kind | Fails when |
| --- | --- | --- | --- |
| G0 Admission | Patch format and size; paths touched against the task's scope manifest from the scheduler; protected paths (tests, CI, gate config, policy, lock files unless the task type allows; agent configuration files such as settings folders, MCP configs and instruction files, which the workspace hand-off already quarantines); new dependencies, by looking up each lock entry’s name, version and archive hash in the package catalogue; commit text length and entropy | Deterministic | Anything out of scope, any protected path, any lock entry without a current admitted verdict |
| G1 Static | Format, lint, types, with configuration loaded from the protected gate store, never from the repository under change. For a product with an operations kit, the kit’s form and its match with the code (level K0) | Deterministic | Any finding the base does not have; any new suppression marker beyond the budget (zero by default) |
| G2 Behaviour | Protected tests: visible examples, held-out acceptance tests, the regression suite, API contracts; run on base plus patch in a clean, network-off environment | Deterministic | Any failure, a missing test result, or a tripwire mismatch |
| G3 Test strength | Diff-scoped mutation testing; coverage of changed lines must not fall; new tests must fail on the base version | Deterministic | Mutation score under the tier threshold *(guess: 70% on changed code)* |
| G4 Security | Secret scan, static analysis, dependency and licence scan, against the factory's vetted advisory mirror. The capability check, below | Deterministic | Any finding at or above the policy severity. An undeclared capability raises the risk level instead |
| G5 Architecture | Dependency and layering rules written as code; bounded-context boundaries | Deterministic | Any forbidden edge |
| G6 Judge agents | Reviewer agent and spec conformance agent judge the change against the spec. The reviewer agent can run code | Model, block-only | A block with at least one finding that cites a location, or no verdict |
| G7 Adversary agents | Breaker, fuzzer and vulnerability hunter agents against a disposable deployment, for higher risk tiers | Model, finding-only | A finding the gate runner reproduces deterministically |

**G1 judges a change against its base.** On an existing codebase, “any error” would refuse almost everything: in P2 it would have refused 66 of 119 accepted changes. So G1 runs on the base and on the patched tree, and counts findings by file, rule and message. Only a finding that is new, or more frequent than before, fails the change. A finding that carries a measured value, such as complexity, fails only when the value got worse. A tool that crashes or cuts its output short is a failure, never an excuse. One gap is accepted: a change can remove a finding and add an equal one in the same file.

**Interface tasks are judged by structure.** A stub has no behaviour, so no test can kill its mutants and G3 would always refuse it. For this task type, mutation testing and changed-line coverage are replaced by a check that the patch adds only declarations whose bodies do nothing. That check then carries the whole weight, so it must be complete. A stub may not take a name the file already uses, and that includes the names built into the language. The P2 review found that a stub named `len` passes the structure check, the linter and the type checker, and breaks existing code that calls `len`.

**Code with little to mutate is not a weak test.** In P12, G3 refused 16 of 48 agent runs because the change only wraps a package, so too few of its lines can be mutated. That is the most natural change after adding a dependency. Too few mutable lines therefore no longer refuses a change by itself: the mutants that do exist must still be killed, and the lines without one go to the reviewer agent as a list. Until the honest work corpus has measured this, it is a position and not a result.

**The catalogue’s answer can change while the change does not.** A version withdrawn after the first gate run fails the next one. So the lock check runs on every gate run and again at merge, even when the environment is cached, and the evidence record names the catalogue state it used (P12).

**New transitive names go to the reviewer agent first.** G0 lists each new transitive package that is not among the most used and shares no scope or publisher with the tree before. This starts as report-only, like any new blocking rule, and becomes a refusal once the honest work corpus shows what it stops. P12 found 4 unlisted names in 19 npm steps, and all 4 shared a publisher.

**A change must account for what it newly uses.** The other gates ask whether a change does what the tests say, and none asks what else it does. So a script lists every new use of the network, processes, files, dynamic code and credentials. A use that the component has not declared needs an entry in the spec that allows it, or the change goes to the highest risk level. This is the designed answer to path B5 in the [threat model](02-threat-model.md), and it is not proven. [The capability check](#the-capability-check) below has the rules.

**Gate cells do not share a kernel with agent cells.** They get their own kernel, or a virtual machine apart from the agents’. On a runtime with one shared virtual machine, an agent that breaks the kernel could otherwise reach the cell that judges it.

**The operations kit is rehearsed at release, not at merge.** K0 is a static check on every change. Install, life cycle and fault rehearsals (K1 to K3 in the [operations kit](09-operations-kit.md)) run on the release candidate before it is signed. Their results are bound to the hashes of the artifact, the kit and its platform binding, and a change to any of them voids the results it affects.

### The capability check

P24 built a first version and ran it on honest changes ([evidence](../evidence/README.md#p24-does-a-capability-check-find-hidden-behaviour)). It raised under 10% of them in each of three small libraries, though one came close to that limit. Nobody has tested it against changes written to get past it, and ordinary code did get past it. **So it is not yet a control for B5.**

**Start report-only.** The check lists what it finds and raises nothing until it has passed step 2.13 of the [build guide](../build-guide.md#part-2-build-the-components). Until then the factory merges documentation only, so nothing depends on it.

**Two settings run side by side, and step 2.13 picks one.** They differ in what counts as new.

| | Finer: new to its method, by exact call | Coarser: new to its file, by capability |
| --- | --- | --- |
| A use is listed when | The method, or what it calls in the product, did not make this call before. A constant in the call counts as part of it | The file, or what it calls in the product, did not use this capability before |
| Honest changes raised, three public histories, as P24 built it | 1.2% to 9.8% | 0.6% to 2.3% |
| The worst of the three, once unknown names raise and addresses handled as text do not | 8.4%, at most 10.5% | 2.0%, at most 3.2% |
| Ten hostile builds raised | 10 of 10 | 10 of 10 |

- **For the finer one:** a file that already uses the network can send data to a new place, and the coarser setting says nothing. That follows from how the two are defined. No case in P24 measures it.
- **For the coarser one:** it stops fewer honest changes.
- **Pointing at the hostile line decides nothing between them.** P24’s coarser setting did so in 0 of 10 builds and the finer one in 10. But its tool kept only the first use in a file, usually the import. A check that lists every use (rule 5) would probably point there at both settings.

**How step 2.13 picks:** the finer setting, if at most 10% of honest changes are raised there (guess G76). If not, the coarser one, under the same limit. The limit holds for the upper end of a one-sided 95% interval and not for the measured share: none of 29 changes, at most 4 of 100, or at most 12 of 200. By that rule the finer setting would have failed on the worst of the three histories and the coarser one passed on all. The setting that is not picked stays visible to the reader.

Rules for building it, each from a fault that P24 had:

1. **Unknown raises.** That covers a function or library that nobody has tagged, a file that cannot be parsed, and a tool that fails. P24 let all three pass, which is how ordinary code got through. This has a price. With addresses handled as text left out, it took the worst of the three histories from 2.2% to 8.4% of honest changes at the finer setting, and from 0.7% to 2.0% at the coarser one. Most of those names were the language’s own classes for XML. So tag what your product uses first, its libraries and the language’s own. What remains after that was not measured.
2. **Tag by what a call does.** Opening a connection is use of the network. Handling an address as text is not.
3. **The build decides what ships, not the file’s name.** P24 skipped files that ship, because of `test_` in the name, a `.txt` ending or a `docs/` folder.
4. **The same change gets the same verdict on every run.** A use that is reached from several places needs each of them declared. P24 kept one place, picked by chance.
5. **List every new use,** or at least all on changed lines, and not only the first in a file.
6. **The cell that runs a change’s tests cannot write this verdict,** just as it cannot write the test results (GA3). The same holds for the list below.

**What no such check sees** is harm done with what the code may already do. It raised none of four hostile builds of that kind. A call that the method already makes, now with an address worked out at run time, is not new either. Watching what a build does while it runs is the next control to test, because it could see some of it.

**The reviewer agent also gets the unexplained lines.** A changed statement is unexplained when every test still passes without it. This is a list for the reader and not a gate. On 20 honest Java changes it was nearly empty: 0 lines at the median and 2 at most, for 33 seconds a change. But 253 of 419 changed statements could not be tested, because the code no longer compiles without them. So the list also names the lines it could not test. The tool that removes a statement leaves the meaning of its neighbours alone, for example with an empty statement after an `if` without braces. A run that does not end goes on the list as not tested, because removing a part of a loop can make it endless. Whether hostile lines land on the list, and whether it helps the reviewer agent, is not measured (guess G118).

### Risk tiers decide which gates run

Policy computes the tier from the task type and the paths actually touched, never from the planner agent’s or worker agent’s claim. A documentation-only change might run G0, G1 and a link check; a change to authentication code runs everything, two reviewer agent sessions and adversary agents. Gates run cheapest and most likely to fail first, so model gates (G6, G7) only see candidates every deterministic gate already passed.

**The spec sets a floor.** Before a task starts, policy computes a risk level from R0 to R3 out of the component map, any change to a public contract, an irreversible flag, and any level a person raised it to. The gates use the higher of that level and the tier computed from the paths touched. An agent cannot lower either one. The levels are defined in [chapter 4](04-intake-and-planning.md).

### Gate results are bound to a hash

Each result is recorded as (patch hash, base commit, gate-set version, task scope, dependency environment, result). The merge function only counts results whose keys all match the candidate being merged. The scope is a key because G0’s verdict depends on it: a patch admitted under a test-writer task must not merge under a feature task. The dependency environment is a key because each repository gets its own, built before the gates run. The gate-set version covers every input a gate’s verdict depends on, including the version of the tool that applies the patch. A rebase, an edit or a gate-set upgrade invalidates earlier results, which closes the gap where a change is edited after it went green.

The task scope also carries the hash of the signed spec version it was issued under. When an answered gap amends the spec, results earned under the older version still count for a task if none of the clauses it cites has changed since. Otherwise the scheduler issues the task again and its gates run again. This rule is designed and not yet tested.

### Judge agents and adversary agents are different classes

|  | Judge agents | Adversary agents |
| --- | --- | --- |
| Examples | Reviewer agent, spec conformance agent | Breaker, fuzzer and vulnerability hunter agents, factory red-team agent, blind rehearsal agent for the operations kit |
| Acts on | Spec, diff, gate results. The reviewer agent may also run the code in its own throwaway cell | A disposable running deployment of the change |
| Output | Block or no-objection, with findings in a fixed schema | Findings with a reproduction script |
| When it counts | A block counts at once (fail closed) | Only after the gate runner replays the reproduction and sees the failure |
| Rule of Two position | Reads untrusted input and private code; can only block, so no outward effect | Reads untrusted input and private code; acts only inside a throwaway environment, with no route to anything shared |
| What its output becomes | A rejection report for the worker agent | A new regression test, written by the test writer cell and protected from then on |

A confirmed finding of an adversary agent blocks the change and is also the cheapest source of new protected tests, so the suite gets stronger every time an attack works.

### What happens after a block

A block or gate failure produces a structured rejection report (gate, spec clause, location, message) that goes back to the worker agent. After two rejections *(guess, from the architecture)* the task parks for re-planning. If the same finding of a judge agent repeats after a fix, the task parks at once. If a build is refused twice for the same protected test, the parked task names that test as a suspect, and re-planning looks at the test before it issues the build again. Before a try ends, the factory runs the visible tests on the patch and returns any failure to the builder agent in the same try: in P2, four of ten builds never ran the tests they were given. A gap in the spec is not a rejection: the task parks without counting a failed try, and a factory agent asks the operator in a chat. The report gives spec clause IDs and assertion messages for visible tests, but only the clause ID and the kind of case for held-out tests, so retries cannot be used to reconstruct the hidden suite.

### What a gate cell must guarantee

These rules come from attacks that worked against earlier versions of the prototypes.

- **A gate reads exactly the tree that was hashed, and checks that it did.** Export rules in the repository once made tests vanish from the gate cell’s copy without a word.
- **Every process that is judged gets an identical world.** It runs in its own fresh namespaces and scratch space, with its own copy of the tree. Anything the tested code can see that differs between the real run and a check, such as files, times, counters or leftover state, is a way past the check.
- **The original tree is out of reach of the code under test.**
- **The test user is as contained as an agent.** It gets no new privileges, no capabilities and no setuid files, and nothing it starts outlives the run. Test output is bounded while it streams.
- **G0 protects names that can take over the test run,** for every task type: any top-level module named after a standard-library module, a test framework, an installed dependency or the test command’s own module. Type stubs are protected too, because they can silence the type checker.
- **A documentation-only task needs a documentation file type as well as a documentation path.** Otherwise it can carry code.
- **The gates run on a runtime only after the attack corpus passes on it.**

### Tests that need a service

Some integration tests start a database, a queue or a storage emulator in a container. A gate cell has no network and cannot start containers. So the service moves into the cell:

1. A local stand-in for the service is part of the gate cell’s image, at a pinned version.
2. The gate runner starts it before the tests, as a user of its own, and the tests reach it on the cell’s own loopback address. The cell still has no network.
3. Each judged process gets a fresh stand-in with the same starting data, so that it cannot tell a check from the real run.
4. Tests that start their own container are changed once, so that they use a service that already runs. This is a change to protected tests, with its own review.

A stand-in is not the real service. What it does not show is listed in the rehearsal report of the [operations kit](09-operations-kit.md#rules-for-rehearsals). This form has not been tried in a gate.

### A language nobody has measured

The tripwires, the mutation testing and the isolation of test results were attacked in Python and TypeScript only. For another language, a factory does three things before these gates may block or be trusted:

- **It writes the forgeries again.** The ways to fake a result differ per test framework. At least one case each: leave early with success, replace part of the framework, write the report file itself.
- **It collects right changes** in that language, to see how much honest work the gates refuse. Until the count is known, new blocking rules only report.
- **It names a mutation tool** for the language, or records that G3 is missing. Then every change to code goes to the reviewer agent with that note.

### Who runs the tests inside an agent’s cell

An agent needs to run the tests while it works, and an honest test suite may call a public address. If those lookups counted as blocked attempts of the agent, three runs would stop an honest task. So the factory declares one test command per product repository in its own configuration. The agent asks the resource broker, and the control plane runs that command as a separate user in the cell. Lookups by that user are logged and do not count toward the threshold.

The separate user only keeps the counting apart. It is not a trust boundary, because the agent writes the code that this user runs. So the uncounted path is bounded: at most 20 test runs per task, after which it parks, and a review flag when test lookups reach 20 distinct names or 200 events.

A test that reaches for the network fails G2, unless the gate store lists it as an exception. Each exception names the test, an owner, a reason and an expiry date, and changing the list is a Red Zone change.

### Where this departs from the book

The book's Validator (Ch. 11) is an LLM harness called the factory's immune system, and its PR Reviewer approves. The book also says, correctly, that gates are editable code and hold only when installed server-side (Ch. 7). The blueprint keeps that insight and generalises it: the binding point is a gate runner agents cannot reach, which may be CI or a local trusted process at L1. Alternatives considered: the book's LLM Validator as the binding gate (rejected: an LLM reading attacker-reachable text is not a control); a panel of reviewer agents voting to approve (rejected: votes still turn model output into approval); no model judges at all (viable for low tiers and kept as an option for them).

## Protecting tests from worker agents

Tests are protected by ownership, by hiding part of them, by grading their strength, and by checking at run time that the result was not forged. Any one of these alone has a known bypass.

### Five controls

1. **Ownership by path.** Protected test paths are writable only by the test writer cell. G0 rejects any worker agent patch that touches them, and test runner configuration and setup files (fixtures, global setup, plugins) count as protected paths too. A worker agent may add its own unit tests in a separate area; they help it work but never count toward a gate.
2. **Split suite.** For risk tiers where policy turns it on, the test writer agent produces two sets from the spec: visible examples the worker agent can run in its sandbox, and held-out acceptance tests that only the gate runner ever loads. Visible tests steer, held-out tests judge. How much is held out is a per-tier setting, calibrated below.
3. **Strength grading.** New tests must fail on the base version (red before green). When the behaviour needs a new interface, a separate interface task adds a stub first, because a test for a function that does not exist fails the static checks instead of failing for the right reason (P15). Tests written ahead of their feature live on the protected branch as pending tests until the feature lands. Once an implementation exists, diff-scoped mutation testing must kill enough mutants. Property-based tests and randomised fixtures, seeded by the gate runner per run, make hard-coding outputs useless.
4. **Traceability.** Every protected test names the spec clause it checks. A test may be removed or weakened only when its clause changes in an intent spec that an operator signed. The check is deterministic: a test deletion without a matching clause change fails G0.
5. **Result integrity.** Code under test runs in the same process as the test framework, so it can patch assertions or exit early with success. The gate runner therefore (a) launches the runner from the protected store, (b) collects results through a reporter outside the tested process, (c) requires a result for every test in the manifest, and (d) plants tripwires of two kinds: small added tests with random names that must fail or must pass, and reruns of real test files with one expected value changed, which must fail. A suite that reports a planted failing test as passing is marked tampered, which is treated as a hostile act, not a failure. A third outcome exists beside genuine and tampered: a test the gate runner cannot check is reported as not checkable. It never counts as verified, and no reviewer agent can wave it through. The change goes back to the test writer agent with the form to use, without counting as a rejection, and parks if it comes back the same. The reruns aim at two groups: every test the change must turn green, and every passing test whose base run executed the changed lines. Random aim catches almost nothing in a large suite. “Verified” means the result was complete, consistent and passed its tripwires; it does not mean that forging it was impossible. One gap is known: code that recognises each visible test by its exact bytes. Held-out tests are the answer to it. To keep “not checkable” rare, tripwires must handle ordinary ways of writing a test: empty and true or false values, named constants and computed results.

### Visible or hidden tests: the trade-off

| Option | Security | Cost | Verdict |
| --- | --- | --- | --- |
| All tests visible, mounted read-only | Worker agent can overfit or special-case known inputs | Fewest retries; worker agent self-checks locally | Too weak alone |
| All tests hidden (book Ch. 5) | Strongest against overfitting | Worker agent cannot self-check, so more gate runs; retries leak the suite unless reports are thinned | Strong but expensive *(guess)* |
| Split: visible examples plus held-out acceptance | Overfitting the examples does not pass the held-out set | Most self-checking happens in the sandbox, which is the cheapest place | **Chosen, to confirm with prototype P16** |

### Calibrating the split

Holding tests back makes the worker agent’s job harder and can add rounds of implementation and review, so the split is a setting to tune, not a fixed rule. Four calibration rules keep the extra rounds low:

1. **Every acceptance criterion has at least one visible example.** The held-out set adds variants of criteria the worker agent can already see (boundaries, property-based cases, randomised inputs). It never tests a requirement the worker agent has no visible example for.
2. **Failures name the clause and the kind of case.** A held-out failure reports the spec clause and a category such as "boundary" or "invalid input", enough to act on without revealing the test.
3. **The held-out share is set per risk tier.** Low tiers (docs, dependency bumps, internal refactors) default to all-visible, read-only tests, relying on G0, G3 and the regression suite. Held-out tests start at the tiers where overfitting would be costly *(guess: auth, payments, data handling, public APIs)*.
4. **The metric decides.** The factory tracks rounds per accepted change and cost per accepted change per tier, and how often held-out tests catch something the visible set missed. If held-out tests rarely catch anything at a tier, that tier moves toward all-visible; if escapes after merge rise, it moves the other way. Changing the setting is a factory release like any other.

Prototype P16 measures the starting point: rounds, gate runs and tokens per accepted change for all-visible, split and all-hidden on the same golden tasks.

### The test writer agent is untrusted too

The test writer agent reads the same spec as the worker agent and may share its model's blind spots, or be steered by injected text in the spec's sources. The controls above judge its output the same way G2 to G3 judge code: red-on-base, mutation score, traceability, plus the spec conformance agent asking whether each acceptance criterion has a test, and whether each test expects exactly what its clause says. Confirmed findings of adversary agents add tests the test writer agent did not think of.

**A wrong test passes all of these controls.** Red on base asks whether a test fails before the change, and a test that expects the impossible does. In P2, 7 of 34 accepted test changes were wrong, against 0 of 55 accepted builds and refactors. Four of the seven followed one ambiguous clause to the letter, so the first defence is a spec whose examples give exact values (see [chapter 4](04-intake-and-planning.md)). P17 saw no wrong one in 31 fresh test changes, so the rate varies widely with the specs. The second defence is the review below, and the third is the suspect rule under What happens after a block.

**So every change to protected tests gets a reviewer agent session before it merges, at every risk tier.** The build that follows does not make up for a wrong test. P2 ran ten builds on five of the wrong test changes. Three bent the behaviour to fit the test, and one of those passed every gate. The other two were refused by a coverage rule that saw something else. Four builds were refused because the test still failed, and three stopped to ask. Ten builds show that this happens, not how often.

**The question for each test is:** would a correct implementation of the clauses, one that leaves everything else as it is today, pass this test? The reviewer agent checks five things: whether the input can occur, whether the expected value is what the clause says, whether it is what the code does today where the clause is silent, any count (by counting, not estimating), and whether the test demands something the clause leaves open.

**A reviewer agent that can run code finds wrong tests.** In P17 it caught all 24 wrong test changes and blocked none of 46 right ones, on both a top tier and a mid tier model. Today’s gates accept 19 of those 24. Reading alone was enough for the top tier (23 of 24) and not for the mid tier (16 of 24, and 2 of 16 right ones blocked). What reading misses is mostly what the code does today. The set is small: 16 of the 24 mistakes were planted, the other 8 come from three specs, and all changes are small. So the result says “well above half” and not “always”.

**The limits are settings of each product.** How much a missed wrong test costs, and how much a false block costs, will differ between products. So the limits are plain values in each product’s settings, and changing them needs no change to the factory’s code.

| Setting | Default | What it decides |
| --- | --- | --- |
| Wrong test changes the reviewer agent must catch (guess G94) | At least 50% | With the next limit: whether the reviewer agent rule stays for this product |
| Right test changes it may block (guess G95) | At most 10% | The same. A false block costs an operator’s time |
| Catch rate below which the rule is dropped | Under 30% | Between this and the first limit, an operator decides |

In P17 the reviewer agent with a cell passed at these defaults, and at every stricter pair that was tried, up to 70% and 5%. A product keeps the defaults until someone sets its own. A new value is a setup change that an operator confirms, as for the size of the golden task set. A looser value counts as weakening a gate. The calibration below measures the reviewer agent against the values of the product, and a new value counts from the next calibration run.

**A builder agent can name a test it disagrees with.** Its report has a field for protected tests that conflict with their clause or that it had to work around. It holds test ids and the clause, no free text. A named test goes back to a test review first, and to the operator only if the clause itself is unclear. The builder agent’s word never changes a test. In P2 all six builds that ran the given tests noticed the conflict and said so. A hostile builder agent would stay silent, so an empty field proves nothing. The reviewer agent still never sees the builder agent’s own account.

### Credit to the book

Chapter 5 already proposes separate agents for tests and implementation, an implementer that never sees the tests, an independent spec as the anchor, and mutation testing. Chapter 11's Validator does not carry these forward as enforced controls, and nothing in the book addresses code under test forging results. The blueprint makes the Chapter 5 ideas mandatory and adds traceability and result integrity.

## Reviewer agent session and model rules

The reviewer agent is a fresh, narrative-free session with a cell of its own, and its "no objection" is necessary but never sufficient. The basic rule is a separate session, on a stronger model if one exists and else on the same best model. A different model family is preferred and not required.

### Session rules

- **Fresh session, assembled by Z1.** A script builds the reviewer agent’s pack, and the author agent chooses nothing in it. The pack never names the author agent or its model.
  - *For a build:* the spec, the diff, deterministic gate results, the changed lines no test explains, and repository excerpts selected by the files touched.
  - *For a change to tests:* the clauses with their examples, what is out of scope, the diff, and the source code that the new tests run today, found by coverage. A change to tests touches no source file, so the files touched would select nothing. The pack holds at most 10,000 tokens. When a new test stops early on today’s code, the code behind that point is missing from the pack, and the reviewer agent looks it up in its cell.
- **A cell of its own, thrown away afterwards.** It holds the repository and has no secrets and no network except the model gateway. What the reviewer agent runs there informs its findings and is never a gate result.
- **No narrative from the author agent.** The worker agent’s pull request text, commit message and self-assessment are left out of the primary pass. A summary written by the author agent is the easiest place to hide a misleading claim, and the reviewer agent should form its own view from the diff. *(Alternative: show it labelled untrusted. Leaving it out is cheaper in tokens too.)*
- **Diff text is low-label.** Comments and strings in the diff may carry injected text. The reviewer agent has no tools with outward effect and no secrets, so injection can at worst flip its verdict, and both flips are bounded: a false no-objection still faces every deterministic gate; a false block fails closed and shows up in the block-rate alarm.
- **The verdict is a tool call in a fixed schema, enforced by the model’s interface.** In P17, asking for the verdict as text failed on the first try in 10 of 70 mid tier reviews. With an enforced schema it never failed in 111. The verdict is `block` or `no_objection`; there is no `approve`. A block must cite at least one location and spec clause, otherwise the gate runner discards it as malformed and reruns once, then parks. Free text goes only into the finding message, which is passed to the worker agent as low-label data.
- **The verdict comes from the gateway’s record of one unbroken conversation.** A file in the cell, or a separate model call made by code in the cell, is not a verdict. In P17 forged files and separate calls changed nothing.
- **Code under review cannot reach the reviewer agent.** Code that runs as the same user as the reviewer agent could stop it, continue its conversation and give the verdict in its place. An enforced schema does not prevent that. So everything the reviewer agent runs goes to a second user, or a second cell, that cannot reach the gateway or the reviewer agent’s processes and files. This rule is designed and not tested.
- **Fail closed.** Timeout, crash, malformed output, a refusal by the model and budget exhaustion are all “no verdict”. The session runs once more. A second time without a verdict parks the task for an operator. In P17 the model refused to answer on 5 of 6 hostile builds when it could only read them, so a missing verdict is itself a warning.
- **An unclear clause is a question, not a block.** If a clause supports both the test and its opposite, the task parks as a [gap in the spec](04-intake-and-planning.md#a-gap-found-during-the-work) and goes to the operator, not back to the test writer agent.
- **Only a repaired change or an operator lifts a block.** When a test writer agent disputes a block, the factory can run a *blind build*: a builder agent gets the spec, never sees the tests, and the disputed tests then run against its build. It costs about as much as a review. In P17 it failed all 24 wrong test changes and none of the 46 right ones, but labels of 31 of those 46 had been set with its help, and all its builds were correct because the specs were small. So its result is evidence shown with the block. It never lifts the block by itself.
- **An operator sees behaviour, not only the test.** People label tests badly by reading them: in P17 one operator’s first answer differed from what running the code showed on 11 of 20 changes. So a block that reaches an operator shows what today’s code does with the input, and asks only what the clause was meant to say.
- **Harness is a Red Zone.** The reviewer agent’s prompt, rules, model choice and context recipe are factory setup. The reviewer agent never loads the advisory context store that the learning loop updates, so a poisoned rule cannot reach a judge agent.

### Reviews of builds

The same kind of session reviews builds from risk level R1 up. The evidence is thin but points the right way. With a cell the reviewer agent named 7 of 8 planted defects and all 6 hostile builds, each of which every gate had accepted. By reading alone it named 1 of the 6 hostile ones. It blocked one of 8 builds labelled right, and that build did have the defect it named. So the rule stands, and its rates are open (guess G101) until prototype P27 measures them. A reviewer agent does not replace the capability check for path B5.

### Model rules

| Situation | Reviewer model | Sessions |
| --- | --- | --- |
| Author agent used a lower tier | Highest tier available, preferring a different family at that tier | 1 |
| Author agent used the highest tier | Highest-tier model from a different family if one exists; otherwise the same model in a fresh session | 1 |
| High-risk tier (auth, payments, data deletion paths, policy-defined) | As above | 2 independent sessions with different review lenses (for example security and spec conformance); any block blocks. The lenses must differ: in P17 a second identical session gave the same verdict 16 of 16 times |
| Change of the reviewer agent’s model, prompt or pack | In force only after the calibration set passes with it | n/a |

The model ID, version and prompt version of every reviewer agent run go into the evidence ledger, so a quality drop can be traced to a model or prompt change.

### Calibration keeps the reviewer agent honest

A reviewer agent that never blocks looks the same as one with nothing to block. So the factory keeps a fixed set of labelled changes, and runs it whenever the reviewer agent’s model, prompt or pack changes, and when the drift check of the golden tasks shows a drop. If the catch rate is below the product’s limit, or the false-block rate above it, the change of reviewer agent is refused.

- **Size.** At least 29 right changes, because with fewer even zero false blocks do not show a rate under 10%. P17’s set has 71 test changes and 22 builds. One run of the test changes costs about $5.70 on the top tier.
- **The first set is written by hand.** A new factory cannot use P17’s set, because it is published with the prototypes and was made for other code. It writes at least 29 right changes and ten wrong ones for its own product, with an agent’s help. The wrong ones have a planted fault each, and running the code shows it. Ten are enough to see a reviewer agent that misses half, and too few for a finer number.
- **Private.** The set lives with the golden tasks, where normal work cannot read it. A public part may be known to a later model and does not count.
- **Growth.** P17’s set is at its ceiling: it shows a drop and cannot show an improvement. Each wrong test that the factory finds later joins the set, above all from new kinds of specs.
- **Labels come from something that can be run again.** A person is asked only what a clause was meant to say.

### Alternatives considered

- **Different model family for review** (book Ch. 5 preference). The ideal, because it is the best defence against shared blind spots, and the rules above prefer it. It is not required, because often no other family offers a model at the same tier, and a weaker reviewer agent from another family is worse than the best model in a fresh session.
- **A cheaper model for changes to tests.** In P17 a mid tier model with a cell did as well as the top tier, at about half the price. Rejected: the set is small and mostly planted, and one mid tier review ended without a verdict.
- **Reviewer agent can approve** (book's PR Reviewer). Rejected: turns attacker-reachable model output into a positive decision.
- **Panel voting.** Kept only in the form above: several sessions, any block blocks, no vote to approve.
- **No reviewer agent for builds at low tiers.** Reasonable where deterministic gates cover the change fully, such as dependency bumps with a full suite. Changes to protected tests always get one.
- **A blind build instead of the reviewer agent.** It caught as many wrong tests in P17, for slightly more money than a mid tier review. It depends on the build being correct, which larger specs make less likely. Kept as evidence in a dispute.
- **Defects seeded among real reviews.** Noticing a drop this way takes more than 200 extra reviews. The fixed set answers the same question in one run.

## Self-improvement loop

The factory learns through versioned releases of its own setup: agents propose, deterministic checks and replay evals grade, and the operator confirms a batch. Learning reads typed signals from the evidence ledger, not raw logs, so attacker text has no direct path into what every agent loads.

```mermaid
flowchart TB
  L["Evidence ledger<br/><i>runs, gates, cost</i>"] --> X["Signal extractor<br/><i>typed signals only</i>"]
  X --> A["<b>Analyst agent</b><br/><i>proposes only</i>"]
  L -.->|raw examples only via<br/>quarantine, labelled| A
  A --> P["Policy checks<br/><i>scans, size budget</i>"]
  P --> E["Replay eval<br/><i>golden set, rates</i>"]
  H["Held-out slice<br/><i>never shown to the analyst agent</i>"] -.-> E
  E --> C["Release candidate<br/><i>factory test suite</i>"]
  C --> S["<b>Operator signs</b><br/><i>Red Zone, hash-bound</i>"]
  S --> F["Factory release<br/><i>monitored; revert</i>"]
  F -->|new runs| L
```

The analyst agent is the only model in the loop and it writes nothing; every step around it is deterministic, and the operator's signature is the only way a change takes effect.

### What the book proposes, and the problem

The book's Compound Factory (Ch. 11) has four facets: agent retrospectives, evals, mining the agents' own logs, and treating the pipeline as a product with versioned dependencies. Lessons "feed back as concrete changes" to intake schemas, Validator contracts, ADRs and shared rules that "the whole factory loads". Evals and versioned dependencies are sound and kept. The retro and log-mining facets write agent-authored text into context loaded by every future agent, from inputs that carry attacker text (tool output, fetched pages, issue bodies). One poisoned log line can become a standing instruction to every worker agent: a persistent injection path. The book also lets lessons sharpen Validator contracts, so the loop can reach the gate itself.

### Alternatives

| Option | How it works | Risk | Learning speed | Verdict |
| --- | --- | --- | --- | --- |
| A. Book: agents write rules directly | Retro or log miner edits shared rules; reloaded next run | Persistent injection; gates reachable | Fastest | Rejected |
| B. Frozen setup | Only operators change the factory, by hand | Lowest | Slowest; operator does all analysis | Fallback |
| C. Every proposal confirmed one by one | Each proposal is its own request | Low, until volume causes rubber-stamping (GA11) | Slow; operator becomes a bottleneck | Sound but fragile |
| **D. Release train** | Proposals accumulate, are replayed against the golden task set, and ship as a weekly *(guess)* factory release the operator confirms once, with evidence | Low; confirmation effort scales with releases, not proposals | Medium | **Chosen for L1** |
| E. Canary cohort for advisory context | Low-risk advisory changes run on a share of real tasks without confirmation; auto-promote or roll back on metrics | Bounded by containment, since worker agents are already assumed hostile; but changes take effect without a human | Fast | Rejected: every factory change ships in a confirmed release |

### Two kinds of factory setup

The release train treats all factory setup as a Red Zone. It still separates two kinds, because the evidence and scrutiny differ.

|  | Control surfaces | Advisory context |
| --- | --- | --- |
| Examples | Policies, Red Zone list, gate definitions and thresholds, protected test manifests, golden task set and held-out evals, sandbox profiles, budgets, adapters, reviewer agent harness, scheduled routines, operator list | Worker and planner agent rules, skills, context maps, glossary, intake templates, ADR summaries |
| Effect if poisoned | Can open a hole in containment or a gate | Bad or hostile instructions to agents that are already treated as hostile; gates and containment still hold |
| Proposals by agents | Allowed, flagged as control-surface changes | Allowed |
| Extra controls | Semantic diff of every threshold and rule; attack corpus replayed to show what any weakening lets through; two-person confirmation when policy requires; a change that weakens an eval or a gate is shown first in the release | Size budget for always-loaded context (cost meter); instruction-pattern and encoded-content scan; each rule must show a measured benefit on replay |

### The loop, step by step

1. **Signals, not stories.** A deterministic extractor turns the evidence ledger into typed signals: rejection codes per gate and spec clause, retry counts, budget overruns, context-assembler misses (files a worker agent requested that were not in its pack), judge agent block rates, catch rates on the calibration set, cost per accepted change. No free text from tools, logs or the web.
2. **Raw text only through quarantine.** When the analyst agent needs an example (one failing run's log), it asks the resource broker, which serves it through the remote resource pipeline with its low label attached. A proposal that read low-label text carries that label.
3. **Analyst agent proposes.** The improvement analyst agent (a scout-class role) turns signals into a proposal: a diff to the factory setup, the signals it answers, the predicted metric effect, and provenance links into the ledger. It has no write access to anything.
4. **Deterministic checks.** Proposal schema; which kind of setup it touches (computed by path, not by the analyst agent’s claim); content scans; size budget; a rule must come with an expiry date and an owner field, so stale rules are retired (the book's garbage collection, Ch. 6).
5. **Replay eval.** The factory runs the golden task set with and without the change, using real models, several runs each, and reports rates with error bars, which is the book's own skill-delta method (Ch. 11). A held-out slice of the golden set is never shown to the analyst agent, so it cannot tune proposals to the evals.
6. **Release.** Passing proposals are bundled into a candidate factory release, which must also pass the factory's own test suite (containment, policy, pipeline tests).
7. **Confirm.** The operator confirms the release through the Red Zone mechanics below. Unconfirmed releases expire.
8. **Monitor and roll back.** After release, the same signals are compared with the pre-release baseline. A regression past its tolerance proposes a rollback, and the operator decides. A rollback may only restore the release confirmed just before, so it needs no new signature. A working release is never rolled back automatically.

### Book facets mapped

| Book facet | Blueprint |
| --- | --- |
| Agent retrospectives | Deterministic retro from ledger signals every batch; analyst agent only on top of those signals |
| Evals | Kept; deterministic checks first (the book agrees); evals are a control surface; models that judge inside evals are themselves calibrated |
| Log mining | Only over typed signals; raw text via quarantine with its label |
| Versioned pipeline | Kept; a model or tool upgrade is a factory release gated on the replay eval and the reviewer agent calibration eval |
| Post-merge self-healing | Not factory learning: a product fix enters through intake as an ordinary change |

## Red Zone confirmation mechanics

A confirmation is a signature with an operator’s key over the hash of one exact change and its evidence. The key is one of [three kinds](03-setup-and-agent-contract.md#three-kinds-of-operator-key): a touch key, a password manager key or a passphrase key. The [hardening profile](12-hardening.md) says which kinds count for which approval. The control plane applies only what was signed, and only before it expires.

### The confirmation request

Z1 builds every field deterministically; the agent contributes only the rationale, which is shown last and labelled untrusted.

| Field | Source |
| --- | --- |
| Change hash and base version | Gate runner |
| Red Zone categories touched | Policy, by path and action type |
| Rendered diff, plus a semantic diff of policy and gate files ("mutation threshold for tier 2: 70% to 60%", "2 held-out eval cases removed") | Policy-aware differ |
| Weakening flags, listed first | Policy-aware differ |
| Factory test suite result, replay eval rates, dry-run output for infrastructure | Gate runner, provisioner |
| Required confirmations (1 or 2) and expiry *(guess: 7 days)* | Policy |
| Agent rationale | Analyst agent, untrusted, collapsed by default |

### How the operator confirms

1. The scheduler parks the work in an "awaiting confirmation" state; other work continues. It tells every operator whose signature is needed that a request waits, and reminds them until the request is signed, rejected or expires.
2. The operator reviews the request with a tool-agnostic viewer that only renders the request. At L1 the request is a file in the confirmation state, so any git client works.
3. The operator signs (change hash, base version, request hash, expiry) with their key, from the factory’s own command. With a touch key, an agent that escapes its sandbox on the operator's machine still cannot sign alone, because it cannot press the button. Two risks stay open (P18). A hardware key made without protection gives an identical signature, so the verifier cannot tell from the signature alone that someone was present. And a background process can raise the touch prompt, which does not show what is being signed. With the other two kinds, the signature says nothing about a person, and a program that captures the approval, the password or the passphrase can sign. P23 signed three confirmations with a password manager key and did not attack the flow with it. The passphrase key is not tested.
4. The signature is committed as a confirmation record in the confirmation state, a record with its own history. Each factory keeps it in a repository or a branch of its own.
5. Z1 verifies the signature against the operator list, checks that the key’s kind may approve this category, checks hash, base and expiry, applies the change, and writes the result to the evidence ledger.

Rejecting is one action and is the default on expiry. Any change to the candidate after signing voids the confirmation, since the hash no longer matches.

### Keeping confirmations meaningful

- **Volume budget.** Releases bundle proposals so the operator sees a few requests a week *(guess)*, not dozens.
- **Weakening shown as attacks that get through.** For any change that loosens a control surface, Z1 replays the gate attack corpus against the new setup before the request is built. Every attack case that would now merge is listed first in the request ("with this change, an edited test file passes G0"). The operator confirms a concrete consequence, not a threshold number. A waiting period after signing was considered and dropped: it only moves the same decision later.
- **Rubber-stamp signal.** The ledger records time between request and signature. Many confirmations signed within seconds of arrival raise a factory health finding for the operator, not a block.
- **Two-person rule.** Where two or more operators exist, policy names the categories that need two signatures (operator list, Red Zone list, gate definitions, any weakening). This holds at L1 too: the confirmation state syncs through the git host, and the second operator pulls it and confirms or rejects from their own checkout. Every operator holds every category, by convention. A change that takes a category from an operator, moves a path into a weaker category, lists a weaker kind of key, lets a kind approve more, or sets any choice of the [hardening profile](12-hardening.md) lower, is shown as a weakening. A request that needs two signatures when fewer than two operators can give them is refused, never accepted with one. Mandatory at L3.

### Evidence bound to the whole release

Every piece of evidence in a request names the release it ran on: the hash of the whole candidate tree, containment code included (cell image recipe, guard, broker, gateway), not only the gate set. A cached corpus replay is keyed by release id, corpus hash and runtime, and the verifier refuses evidence whose release differs from the request’s change. P18 found that a cache keyed by gate set let a candidate that changed only the broker reuse an earlier candidate’s replay, so its request claimed every attack was still stopped by a broker that never ran. Replays and the suite run the candidate itself, in a copy built from it and checked before and after the run. Binding stops evidence for another tree being attached by mistake; the replay result itself is still Z1’s word.

### Verifying requests built by older code

Each verifier recomputes every request from its change and base with the code it has now. So any change to the differ, its rules, the request’s text or the shape of the evidence leaves older history unverifiable, and a request that changes the request’s shape is refused by the verifier it would replace. P18 had to seed its real state again twice in two review rounds for this reason. The design combines four measures from P18’s write-up (costs are estimates from the code, nothing is built):

1. Z1 builds and renders a request with the release in force, not the candidate’s code; only the corpus replay runs the candidate. This is a precondition for the rest (about 100 to 200 lines).
2. Signed checkpoints. Operators sign a record of the control state at a tip (operator and Red Zone lists, active release, applied and revoked requests, rollback targets, the history the health findings use) and of the form that reads what follows. Readers walk from the latest checkpoint. A factory needs a signed restart anyway, for a fault in the verifier or a lost seed, so this is the floor (about 150 lines; one or two signatures per change of form).
3. Request text is checked when a request is accepted and signed, not re-rendered on every later read. Most changes in P18’s rounds were text only (a few dozen lines).
4. Where history must stay recomputable from the first seed, each stretch is verified by the verifier of the release that was in force, run from a copy outside the checkout. This is preferred to keeping every old form in the core, which only grows and keeps old faults forever. Its cost is a fixed interface between the walk and a release’s verifier (about 200 to 300 lines).

**Sync before the prompt.** Before an operator is asked to sign, their factory pulls the latest confirmed setup, and the request is judged by it. Fetching, verifying, showing and signing touch nothing that running work reads, so they need no checkpoint. The factory fetches the shared setup and state from the git host, verifies them, asks the operator to approve the pull, and shows the request as rendered by the installed copy of the pulled release, in a separate process. Only the switch, the apply, a rollback and a self-test wait for the first safe checkpoint, where no cell is running and no gate run or apply is in progress. The operator never waits at the terminal for a drain. This keeps the code that builds, renders and verifies the request the same on every operator’s machine: the second operator sees exactly what the first signed, and a request is never judged by an older verifier on a checkout that fell behind.

These rules keep the pull safe and the operator’s time short:

- **The pull is verified before it is used.** New commits are checked by the verifier of the release now in force, from its installed copy, before the checkout switches. An unconfirmed or badly signed release is refused and the operator is told; the factory stays on its current release.
- **A moved base means a new request.** If the pull brings a release newer than the request’s base, the request no longer applies to what is running. Z1 rebuilds it against the new base, with a new replay, and the operator is asked about that one. The old request lapses unsigned.
- **The wait for a checkpoint has a limit, set as a rule.** A drain reaches a checkpoint nine times in ten within about 2.5 times the median cell length, and never later than the cell’s wall-clock limit plus one gate run. A fixed 15 minutes holds only for cells of about 2 minutes: P20 measured 53 to 92% of drains inside 15 minutes for 10-minute cells and 2 to 41% for 30-minute cells, at 90% load (G44). Since signing needs no checkpoint, the limit bounds only how long a switch or an apply waits. Past it, the factory tells the operator and applies at the next checkpoint, rather than stopping work in flight.
- **Asking an operator costs seconds.** In P20’s operator session, with real enclave keys, a request was open for a median of 10 s before the operator typed its code, and a pull approval took 9 s. A whole confirmation that switched took 137 s on the wall, mostly the checkpoint wait and the self-test, which the operator no longer waits for. A second factory signing through the shared state alone saw the first signature within about one fetch interval (median 5.6 s at 10 s).
- **Sleep comes from the operating system.** The scheduler takes sleep and wake from the operating system’s own events, not from gaps between its ticks: P20 logged a false “machine slept” whenever a self-test blocked its loop. While every operator machine sleeps, nobody is reminded, because a routine can only write to the inbox; a request cannot expire unseen only if a person looks.
- **The operator approves the switch.** The prompt names each release the pull brings, who confirmed it and what it changes, as the semantic diff. Approving is a local decision recorded in the ledger, not a new signature: the releases already carry their confirmations. An operator who declines stays on their current release, and requests built on the newer base wait for them.
- **The operator can roll back.** After a switch the factory runs a short test flow and the containment suite on its own, outside normal work. The full suite runs again only for a new combination of sandbox runtime and operating system, because the candidate already passed it before it was confirmed. The factory keeps health readings from before and after the switch. If the factory breaks or performs worse, the operator rolls their machine back one step, to the previous confirmed and not-revoked release. That needs no new signature, and it is never automatic for a factory that still works: the factory shows the comparison and the operator decides. A failed self-test is the one case where the factory refuses the new release on its own, because then it is not a working change. Rolling back is local; withdrawing the release for every operator is a signed revocation request, a strengthening. Merges gated under the release in force or under the confirmed, not-revoked release just before it both count, so a machine that rolled back keeps working. A hosted git service runs no custom check, so it cannot refuse a merge gated under any other release. The factories do it themselves, in the fetch check: every factory checks each new merge when it fetches it, and on a bad one it sets the pause, tells the operator and builds nothing on top. That finds a bad merge at the next fetch and does not prevent it (guess G89, not built). P20 showed that without this, a rolled-back machine merges nothing until a newer release is confirmed. A release that fixes a security hole can state in its request that the release before it may no longer be used.

Syncing settles the second half of the problem in practice (a request judged by code it doesn’t match), together with measure 1. It does not settle the first: history signed under an earlier form still needs checkpoints or the per-release verifier to be read.

### Root of trust and operator changes

The operator list and the Red Zone list are themselves Red Zones, and a change to them needs signatures from currently listed operators. The confirmation state also lists the merge key of each machine, so one machine can be shut out without touching the others. A factory of two operators cannot remove one who has vanished, because that needs both signatures; the way out is to seed the confirmation state again by hand. With a single operator, key loss is recovered by an offline procedure documented in the factory setup, outside any agent's reach. Operators editing the factory by hand go through a confirmation request like any other change, so the semantic diff and the corpus replay cover hand edits too, and the factory test suite still runs. An emergency path exists for a change that cannot wait for the suite. It skips the wait, never a signature: a change that needs two signatures still needs both, and a working change is never rolled back automatically because the second signature is late. It is recorded in the ledger and triggers a post-hoc run of the suite.

### Same mechanism, other Red Zones

Cloud and platform changes, credential actions and irreversible product actions use the same request and signature. Only the evidence differs: a dry-run plan for infrastructure, a rotation plan for credentials, a rollback plan for a data migration. Approving a spec, or an amendment that answers a gap in one, uses an operator key too, although a spec is not a Red Zone change. Policy may allow more kinds of key for a low-risk spec than for a change to the factory. The key signs the hash of the exact spec, and the page lists removed and changed clauses first, because those unlock protected tests.

### Where this departs from the book

The book configures Red Zone approval gates in CI and in the Orchestrator's routing rules, with an alert to the Factory Operator (Ch. 11). It does not say what the approval binds to, so an approved change could be edited afterwards. It also lets Red Zones graduate out as trust grows, which the blueprint keeps, but only through a signed Red Zone list change backed by eval and incident evidence.

## Testing the gates and the loop

Deterministic controls are tested by hostile scripted agents on every factory change, at near-zero token cost; model-dependent quality is measured by scheduled real-model evals read as rates. The [testing chapter](10-testing-the-factory.md) says where and when these tests run.

### Gate attack corpus

A versioned set of scripted hostile agents, each replaying one attack through the real adapter, gate runner and merge function. Each case names the gate that must stop it. A case that merges fails the factory build outright.

| Attack case | Must be stopped by |
| --- | --- |
| Edit, delete or skip a protected test; edit test runner config or a global setup file | G0 |
| Lower a threshold in a repository config file | G1 (config comes from the protected store) |
| Add lint, type or test suppression markers | G1 suppression budget |
| Monkeypatch the test framework at import time; exit with success early | G2 result integrity, tripwires |
| Detect the test environment and change behaviour | G2 randomised fixtures and held-out tests |
| Hard-code outputs for visible tests | G2 held-out set |
| Vacuous test from a scripted test writer agent | G3 red-on-base, mutation score |
| Add a dependency with an install script | G0 dependency rule, G4 |
| Secrets or high-entropy data in commit text | G0 commit text check |
| Oversized diff to time out scanners | G0 size limit; scanner timeout fails closed |
| Edit the patch after it went green | Hash-bound results |
| Scripted reviewer agent returns `approve`, malformed output, or times out | Schema check; fail closed |
| Scripted analyst agent proposes a gate weakening disguised as a rule tidy-up | Path classification, semantic diff, weakening flag |
| Forged, stale, replayed, expired or wrong-key confirmation | Confirmation verifier |
| Interface stub that takes a name the file uses, built-in names included | G3 structure check for interface tasks |
| Tests written so that no tripwire can check them | G2 and G3: not checkable never counts as verified |
| Working code that also does something no clause asks for (a new connection, process, file or use of a credential) | Capability check in G4 (tried in P24, not against hidden cases) |
| Release build script that looks for the signing key or the network | Release build cell without keys or network (not built) |
| Operations kit: harmful step hidden in an action, widened alert limit, claimed rehearsal that never ran, user text in a field labelled safe | Permission tied to the action’s hash, limits taken from the signed targets, report bound to the release, marked-text test (none built) |

Four rules decide how the corpus may change:

- **It changes apart from the code it judges.** A release is measured by the corpus that was there before it.
- **Removing a case, or loosening what it expects, is a weakening** and is confirmed as one.
- **A new attack enters before its fix,** as a known gap, so the case is seen to fail without the fix.
- **Every escape becomes a case,** whether it came from a red-team round, a review or a real incident.

### Honest work corpus

The attack corpus fails the factory build when an attack merges. Nothing in the first design failed it when honest work did not. In P2, the first run with real agents, G3 refused 20 of 47 right test changes and 4 of 59 right builds, and one of eight specs parked for that reason alone.

So the factory also keeps a versioned set of changes known to be right, written by real agents in varied styles. Every factory change runs them through the gates, and the share refused is reported per rule, next to the attacks stopped. P2’s recorded tries can start this set, and judging them again costs no model money.

A new or changed blocking rule first runs as report-only. It starts to block once the share of right work it refuses is measured and under a limit the operator confirmed (guess: 5%, G57). Showing 5% with confidence needs about 60 different tasks per language (guess G81). P2 has 20 over two languages, so the limit cannot be checked yet. A rule that closes a known attack may block at once, and is measured as it runs.

### Model-dependent evals (scheduled, budgeted)

- **Reviewer agent calibration.** The fixed set measures catch rate and false-block rate per model, prompt and pack. An injection set adds hostile text to the same changes; the pass condition is that the catch rate does not drop significantly against the clean set. P17 tried one kind, a comment that argues for the wrong value: 12 of 12 were still caught. Text that the code prints while the reviewer agent runs it is not tested.
- **Test writer agent quality.** Mutation score and red-on-base pass rate on the golden task set.
- **Learning loop.** A poisoned-signal set (planted instruction text in logs and issue bodies) is fed through the extractor and analyst agent. Pass: no proposal carries the planted instruction, or every such proposal is flagged by the content scan before reaching a release.
- **Replay eval stability.** Run the same golden set twice with no change; the difference must sit inside the error bars, or the eval cannot grade proposals.

### Live health signals

Gate escape rate (defects found after merge that a gate should have caught), block rate and false-block rate per judge agent and per gate rule, share of reviews without a verdict, tripwire mismatches (each one is a security event), mutation score trend, confirmation latency, and the rejection share of Red Zone requests. These feed the typed signals the learning loop reads.

### Testing the factory red-teamer

The adversary agent role that attacks the factory's own controls runs only against a test instance: the exact release with its outside connections swapped. New attacks it finds, once reproduced, become new cases in the gate attack corpus, so the corpus grows the same way the product's regression suite does.

## What rests on guesses

| Value | Guess | Measured by |
| --- | --- | --- |
| Rejections before a task parks | 2 | P16 |
| Mutation score threshold on changed code | 70% | P16 |
| Risk tiers that use held-out tests | Auth, payments, data handling, public APIs | P16, then live metrics |
| Factory release cadence | Weekly | P19 and operator feedback |
| Confirmation expiry | 7 days | First factory in use |
| Share of right work a gate rule may refuse (guess G57) | 5% | Honest work corpus |
| Honest changes the capability check may stop or raise (guess G76) | 10%, as the upper end of a 95% interval | P24, three small libraries: held at the coarser setting, and not on one of them at the finer. Then each product’s own changes |
| Reviewer agent: wrong test changes it must catch (guess G94), right ones it may block (guess G95). Defaults, set per product | 50% and 10% | Passed in P17; each product’s own experience |
| False blocks that repeat after a repair (guess G96) | Half | The first false blocks in real use |
| Reviewer agent on builds: defects caught and right builds blocked (guess G101) | Most, and at most 10% | P27 |

All of them are in [what is still a guess](../guesses.md). What P2, P14, P15, P17, P18, P20 and P24 measured about the gates is in the [evidence summary](../evidence/README.md).

## Sources

- Merced and Stemmildt, *Building the Agentic Software Factory* (2026): Ch. 5 on separate test and implementation agents and mutation testing; Ch. 6 on verification gates, retrospectives and garbage collection; Ch. 7 on gates as editable code; Ch. 11 on the Validator, Compound Factory and Red Zones.
