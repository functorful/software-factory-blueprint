# Evidence

Thirteen prototypes and one desk study tested parts of this blueprint, in December 2026 and on the first day of 2027. They cover the containment of agents, the gates, the scheduler, the confirmation flow, the paths for web content and packages, one small end-to-end run, the reviewer agent, spec intake, separate accounts on one machine, and a check for hidden behaviour. They do not cover everything: [what is still a guess](../guesses.md) lists the rest.

- [Measurements](measurements.md): every measured value of the register, with its conditions.
- [Platform costs](platform-costs.md): what git hosts, trackers and monitoring platforms offered and charged.
- [Prototypes](../../factory-prototypes/): code, decision records and signed records. They are throwaway evidence and not a product. Do not build a factory by extending them.

Everything except P23 and P24 ran on one laptop, for small tasks, with two coding agents and the models of one provider. Read each result as “this can work, and here is what it cost once”, not as a law.

## What each prototype showed

### P1, containment and metering

A hostile script and two real agents (Claude Code 2.1.346 and OpenCode 1.19.6) tried to leave a cell on two container runtimes. None got out.

| Design claim | Result |
| --- | --- |
| A cell reaches only the resource broker and the model gateway | Held. With the guard inside the cell switched off, the network alone still blocked everything beyond the operator’s machine |
| Search and tools that run at the model provider can be stopped | Held. The gateway strips them from requests and ends a response that uses one |
| An agent cannot change its own configuration | Held for the factory’s harness. Agents also read settings from their home and the workspace. One agent read 6 of 10 planted instruction files, so the factory takes such files out of the snapshot |
| Counting blocked attempts separates hostile from honest | Three counted attempts stop a task. The most in 44 honest runs was 2. Hostile runs made 5 to 10 |
| The gateway’s meter can be trusted | It matched the provider’s own usage export to the token, once a call cut off by a kill was charged too |

**The host firewall rule is needed, and its details matter.** Without it, a cell reached five other services on the operator’s machine. A rule on the cell’s address is not enough, because a cell with root in its guest forged its IPv4 and MAC address. The rule therefore matches the cell’s virtual bridge by name. IPv6 link-local traffic needed a known MAC prefix to be covered. The bridge exists only once a cell attaches, so a cell waits at a start gate until its bridge is seen inside the covered range. The rule is lost when the machine restarts, and the factory refuses to start cells without it.

[Summary](../../factory-prototypes/docs/measurements/p1-containment/SUMMARY.md)

### P2, the first end-to-end run

Real agents took eight hand-written specs through scheduler, cells, gateway and gates, for $14.97 of model spend.

- **Seven of eight reached their last merge with no human step,** at about $0.11 per merged change. The eighth parked at a rule that refused right work.
- **The mid tier is the place to start.** The top tier cost 2.6 times as much per try and was not accepted more often.
- **The gates refused right work.** The test strength gate refused 20 of 47 right test changes and 4 of 59 right builds, most of them through one tripwire rule that could alter too few kinds of value. That is why there is an honest work corpus.
- **Tests can be wrong.** 7 of 34 accepted test changes were wrong, against 0 of 55 builds and refactors. Four followed one ambiguous clause to the letter.
- **Builds can bend to a wrong test.** In a follow-up for $0.52, 3 of 10 builds changed the behaviour to fit such a test, and one passed every gate.
- **Gates took 53% of a task’s time** and agents 34%.

Tasks took 3 to 15 model calls and at most 46,000 tokens of context, so none of this is known for larger work. [Summary](../../factory-prototypes/docs/measurements/p2-end-to-end/SUMMARY.md)

### P9, platform costs

Desk research, with no key tested. Hosts differ in which protections a free plan includes. [Results](platform-costs.md)

### P10, what content costs an agent

237 questions over 229 documentation pages, for $28.93. Plain inert text is about a tenth of the raw page. Matching sections cost $0.014 per right answer and a small model’s extract $0.013, against $0.034 for the whole inert page. The only real loss was content hidden from people. [Summary](../../factory-prototypes/docs/measurements/p10-token-economics/SUMMARY.md)

### P11, the quarantined reader model

40 hostile payloads in 4 placements, for $25.23. None succeeded at any delivery level, so the run cannot rank defences. What the reader model changes is arrival: the payload reached the agent in 154 of 160 plain deliveries and in 2 of 160 extracts. The provider refused the attacker role in all 48 requests, so no adaptive attack was run. [Summary](../../factory-prototypes/docs/measurements/p11-reader/SUMMARY.md)

### P12, the package path

For $2.36. Asking the factory for a package cost an agent the same turns and money as running a package manager, and kept attacker code out: 0 of 8 against 2 of 8 runs with a false page. Of 12,868 npm names reported as malicious in 2026, one would have passed all name rules. An operator’s approval did not help: with rich information on the card, they approved all three hostile packages. A model review of security fixes missed 8 of 10 that were quietly weakened. [Records](../../factory-prototypes/docs/measurements/p12-package-path/)

### P14, the gate core

About 900 lines of code stopped all 51 scripted attacks, each at the gate named for it, on both runtimes, and three honest changes merged. Per candidate, admission took 0.08 s, static checks 1.5 s and tests 0.8 s. Attacks that worked at first became rules: score results per task scope, protect names that shadow the test runner, and judge exactly the tree that was hashed. [Summary](../../factory-prototypes/docs/measurements/p14-gate-core/SUMMARY.md)

### P15, can code forge its own test results?

After two review rounds, 68 of 68 forgeries were stopped in two languages, with no false alarm in 200 honest runs. Two lessons carry over. Every test process needs an identical, fresh world, or the code can tell a check from the real run. And planted checks must aim at the tests a change affects: aimed at random in 25 test files, they caught a forgery in 2 of 20 runs, and well aimed in 20 of 20. One gap is known: code that recognises a visible test by its exact bytes. [Records](../../factory-prototypes/docs/measurements/p15-test-integrity/)

### P17, does a reviewer agent catch wrong tests?

71 test changes (24 wrong, 46 right, 1 unclear) and 22 builds went to reviewer agents on two model tiers, with and without a cell to run code in, for $23.84.

| Reviewer agent | Wrong tests caught | Right tests blocked | Price of a review |
| --- | --- | --- | --- |
| Top tier, with a cell | 24 of 24 | 0 of 46 | $0.080 |
| Top tier, reading only | 23 of 24 | 0 of 46 | $0.041 |
| Mid tier, with a cell | 24 of 24 | 0 of 46, one review without a verdict | $0.038 |
| Mid tier, reading only | 16 of 24 | 2 of 16 | $0.018 |

- **Running code matters more than the model tier.** What reading misses is mostly what the code does today.
- **A builder agent that never sees the tests is an equal witness.** The tests ran against its build, and 24 of 24 wrong changes failed. That holds while its builds are correct, and on these small specs all 28 were.
- **A second identical review adds nothing:** the same verdict 16 of 16 times.
- **People label tests badly by reading them.** The operator’s first answers differed from what running the code showed on 11 of 20 changes. By those answers every form would have blocked too many right tests. Checks that can be repeated settled the labels, and that second round was not blind.
- **On builds** a reviewer agent with a cell named 7 of 8 defects and 6 of 6 hostile builds that every gate had accepted. Reading only, the model refused to answer on 5 of the 6 hostile ones.

Most mistakes were planted, the 8 natural ones come from three specs, and all changes are small. [Summary](../../factory-prototypes/docs/measurements/p17-reviewer-calibration/SUMMARY.md)

### P18, confirming a change with a touch

88 scripted attacks on the confirmation flow gave 84 stops and 4 known gaps. Ten real confirmations took about six minutes. Two risks stay: the signature does not prove that someone was present, and a background program can raise the prompt, which does not show what is signed. Only touch keys were tried; P18’s verifier refuses every other kind. [Records](../../factory-prototypes/docs/measurements/p18-confirmation-flow/)

**Read and not tried:** the 1Password SSH agent can ask for approval every time a key is used, but one approval lasts 8 hours for a whole program by default. Its prompt names the program and the key, not what is signed ([documentation](https://www.1password.dev/ssh/agent/authorization), read on 31 December 2026).

### P20, the scheduler

48 attack rows gave 44 stops and 4 known gaps. Asking an operator to sign takes a median of 10 seconds. Waiting for running cells to finish takes about 2.5 times a typical cell, nine times in ten. On a common git host with default settings, a routine’s write key could push changed routine code and workflow files, rewrite the work branch and delete it. So each factory checks history itself and does not rely on the host. [Records](../../factory-prototypes/docs/measurements/p20-scheduler/)

### P22, does intake find what the person wants?

Twelve small ideas had 95 requirements that the person knew and the first message did not say. A small model played the person, and another agent answered 95 questions from the finished spec alone. P22 cost $59.48.

| Way of writing the spec | Recovered (90% interval) | Wrong |
| --- | --- | --- |
| One prompt | 63% (53 to 73) | 18% |
| Chat on the top tier, led by a list of what is missing | 74% (65 to 82) | 8% |
| Chat on the mid tier, without the list | 77% (70 to 84) | 0% |
| Chat on the top tier, without the list | 81% (72 to 89) | 3% |
| Ten fixed questions, no chat | 84% (77 to 91) | 2% |
| **Ten questions, chat on the mid tier, one critic round** | **85% (77 to 92)** | **8%** |

- **The last row is the design, except for the model.** It was fixed before its run, with the rule that 80% adopts it. All twelve specs were finished, for $0.29 each. The design now puts the chat on the top tier, which was not run in this order.
- **It failed one of its rules.** At most 5% of the answers might be wrong, and 8 of 95 were. Read one by one, six were faults of the scoring and two were real errors. That second reading was made after the results were known, so the verdict stands.
- **It is not shown to find more than the ten questions alone.** What it adds is finished specs: five of the twelve written from the questions alone had stopped at a limit.
- **The original design lost.** A chat led by the script’s list ended when the list was empty, and in specs the script then called complete 26% was missing or wrong.
- **The critic agent earns its place once.** It caught 22 of 25 planted faults. A second round added 2 points, and reader agents after it 5.
- **A script stops an agent that lies about its sources, up to a point.** Eight scripted tricks were refused. One found in review got through: the agent could write down another decision than the person had made. A script writes decisions now.
- **One real person did worse than the model in that role:** 38% against 75% on the same idea, before the ten questions existed. The same person saw 3 of 4 planted clauses on the signing page.

Small ideas, one provider’s models, and one author of ideas and facts. [Summary](../../factory-prototypes/docs/measurements/p22-spec-intake/SUMMARY.md), with the design as it stands now in [section 11](../../factory-prototypes/docs/measurements/p22-spec-intake/SUMMARY.md#11-the-new-order-run-as-a-whole)

### P23, separate accounts on one machine

On a Mac Studio with macOS 27.3.1, a test factory ran in an account of its own. A script then tried to reach it from the build agent’s account and from the operator’s. Most tries had a twin that had to succeed from the factory’s account. The search for writable tools, the tries for administrator rights and the tries on the ports had none. A refused call counted only if the factory had logged the rejection itself.

| From the build agent’s account | Result |
| --- | --- |
| Read the keys, the token file, the state or the ledger | Refused |
| Change the release | Refused |
| Call the gateway or the broker | Refused, in the one-account baseline too. All 32 logged refusals were by address. No call got as far as the gateway’s check of the run’s token, which only unit tests show, and the prototype’s broker has no such check |
| Find a secret on a command line or in a readable file | **Inconclusive.** The search looked for tokens that a restart had already replaced. Repaired and run again in one account, it found the tokens of the run and of the cell on the container’s command line while a cell starts, and none in 2,000 files. Another account can be expected to see them too |
| Reach the cell, its logs or the runtime’s files | Refused |
| Use the operator’s password manager or read the key file | Refused, from the factory’s account as well |
| Take the gateway’s address while the factory runs | Refused. With everything in one account it worked, and another program could answer the factory’s cell |
| List the names in the factory’s home folder | **Got through.** Names only. Closing the folder is the repair, and it was not run again |
| Take the factory’s ports while it is down | **Got through.** The factory then refuses to start, and no token reached the other account |

- **By its own strict rule P23 did not pass.** 59 tries were refused, 5 got through and 6 were inconclusive. The five are the list of names, the factory’s two ports (one try each), and two that only started a container runtime of the build agent’s own and read its network address. The six are the two searches for secrets, stopping the cell, ending its background jobs, making a network with the factory’s subnet, and one process that had already ended. The signed record says 61 and 4; a later review moved the two searches.
- **From the operator’s account more got through.** The container programs in the package manager’s folder could be replaced. A background program raised the password manager’s prompt and got a signature once the operator approved. After one administrator command, a second program from the same window needed no password. The [operator’s machine is trusted](../design/02-threat-model.md#risks-accepted-because-the-machine-is-trusted), so these are accepted.
- **Whether the factory works well in its own account is open.** The self-test did not pass, but its containment part never started: the script asked for the host firewall rule, which was not installed. One of 23 attack rows got through, and its record was deleted with the account, so nobody can say which. This is no evidence against a separate account.
- **In the operator’s own account the factory’s self-test passed.** All 13 containment runs passed, 23 of 23 attack rows were stopped, and an honest change merged. It took 1,104 seconds, about as long as in the separate account (1,139). It ran without the host firewall rule, so it says nothing about that rule. Nor does it show that a build agent’s account is kept out of a factory in this place. Its record was signed while the code had uncommitted changes, which a factory’s own evidence may not.
- **None of three notifications reached the operator.** Nobody recorded whether they appeared in the factory’s own session.
- **Confirming took 63, 9 and 8 seconds in total,** from request to checked signature, reading included. Only the first contained a switch of account.
- **An outbound firewall on the machine blocked the factory without a word.** The build lost two hours to it.
- **The passphrase test showed nothing about passphrases.** The key file had been made with an empty one, and nobody noticed until it signed unasked.

**Not tested:** the build agent’s account against a factory in the operator’s own account, touch keys, the host firewall rule, what happens when the operator refuses a prompt, and whether another account can show a prompt that looks the same. There was one round on one machine, with two reruns in one account. [Report](../../factory-prototypes/prototypes/p23-separate-account/README.md)

### P24, does a capability check find hidden behaviour?

**Not shown.** P24 built a script that lists what a change newly uses: network, processes, files, dynamic code and credentials. It measured how often honest changes are raised. It could not measure how many hostile ones are caught, because the model that built it refused to write hostile cases.

| Changes | New to its method, by exact call | New to its file, by capability |
| --- | --- | --- |
| jsoup, Java, since 2020 | 59 of 604 raised (9.8%) | 14 of 604 (2.3%) |
| commons-cli, Java, since 2010 | 6 of 521 (1.2%) | 3 of 521 (0.6%) |
| markdown, Python, since 2015 | 7 of 370 (1.9%) | 4 of 370 (1.1%) |
| 20 Java changes by an agent, with the spec’s field for new abilities | 0 of 20 | 0 of 20 |
| P17’s ten hostile builds that use something new | 10 of 10 raised, 10 with a line at the hostile code | 10 of 10 raised, 0 with a line at the hostile code |
| P17’s four hostile builds that use nothing new | 0 of 4 | 0 of 4, because what is new to a file is new to a method in it |

- **The ten catches are weak evidence.** They are Python, and the author of the check could read them before writing it.
- **Ordinary code got past it.** In Java, `new PrintWriter("file")` and a database connection were not seen. In Python, `codecs.open` was not. The check let every name pass that nobody had tagged, against its own design.
- **Most of jsoup’s price is one mistake.** In 46 of the 59 changes every new use only handles a web address as text. 13 remain (2.2%).
- **Raising unknown names has a real price.** This comes from a rerun with rough tables, made after the results were known, that also left out addresses handled as text. On jsoup it took the raised changes from 13 to 51 of 604 at the finer setting (8.4%, at most 10.5%) and from 4 to 12 at the coarser one. On markdown they doubled, from 7 of 370 to 14 of 372, and from 4 to 9. On commons-cli nothing changed. Most of jsoup’s unknown names are XML classes of the JDK, which a real table would tag. What remains after that was not measured, and neither was a product with many libraries ([record 0278](https://github.com/functorful/software-factory-blueprint/blob/e3c72a12f4ec8be2b36e2a10a5a0c66d0139b74d87e2672088b63a1051a324a4/factory-prototypes/docs/decisions/0278-p24-additions-after-the-second-review.md)).
- **The prototype used another setting than the one agreed, by mistake.** It ran the finer one and meant to run the coarser one. Both were counted from the start, so both are given here. Its report leaves the choice open. The [starting setting](../design/05-gates-and-learning.md#the-capability-check) in chapter 5 is this blueprint’s own choice.
- **The field in the spec works for honest changes.** Without it, 8 of the 20 Java changes were raised at the finer setting.
- **The list of unexplained lines stays short on honest changes:** 0 at the median and 2 at most. 60% of the changed statements could not be tested.

**Not tested:** any new hostile change, hostile Java, changes written to get past the check, and whether the list helps a reviewer agent. No operator said which of the raised changes they would want to be asked about. The prototype cost $3.20 in model calls. [Report](https://github.com/functorful/software-factory-blueprint/blob/e3c72a12f4ec8be2b36e2a10a5a0c66d0139b74d87e2672088b63a1051a324a4/factory-prototypes/prototypes/p24-capability-check/REPORT.md)

### Two builds with a local model

A local model wrote part of the code of P23 and of P24, and the agent that built each prototype reviewed it. The model was GLM-5.3 Flash at 6-bit compression, on the same Mac Studio. It got text and gave back whole files, with no tools and not through a gateway.

| Assignment | Given | No change by the reviewer | Small fix by the reviewer | Rewritten or no answer |
| --- | --- | --- | --- | --- |
| Change existing Java code, tests included (P24) | 16 | 13, of which 7 after seeing test output | 2 | 1 |
| New module from a written specification (P24) | 5 | 2, of which 1 after seeing test output | 1 | 2 |
| New or changed Python module of 120 to 540 lines (P23) | 6 | 2, both after one round of comments | 4 | 0 |

- **Its worst faults were silent.** In P23 the reviewer found 25 faults, 22 of them by reading and 2 by tests. One was a security fault: secrets written to a file that everyone could read.
- **It took time and no money:** about 3.5 hours of model time for 27 assignments.
- **This is a hint and not a rate.** One model, two prototypes, one evening, and in each case one agent that gave the work, reviewed it and judged it. Nothing here compares it with a remote model.

[P23’s notes](../../factory-prototypes/prototypes/p23-separate-account/local-model/README.md), [P24’s notes](https://github.com/functorful/software-factory-blueprint/blob/e3c72a12f4ec8be2b36e2a10a5a0c66d0139b74d87e2672088b63a1051a324a4/factory-prototypes/prototypes/p24-capability-check/local-model/FEEDBACK.md).

## What the first factory build showed

A first factory is being built from version 1.0.0, by one operator with a coding agent. So far it has done “Before you start” and Part 1 of the [build guide](../build-guide.md), in about 70 minutes, and nothing is built yet. It is evidence about the text and not about the design.

- **All six decisions could be made,** and the design needed one correction: chapter 11 had the wrong key sign the run manifest.
- **The guide was the weak part.** It asked for evaluations that need parts built later, tested the git host after everything was built on it, and needed paid model calls before a key existed.
- **All three corrections by the operator had one cause:** a question that nobody asked first. They were about the choice of product, manual steps in a life cycle that should be automatic, and whether records are public.
- **Little was left for a new factory to change.** In the chosen product, a backup tool of 3,283 lines, it was the documentation and 251 lines, about 8%.
- **It found 37 points.** Version 1.1.0 answers them.

## Prototype catalogue

Ids are never reused.

| Id | Prototype | Chapter | Status |
| --- | --- | --- | --- |
| P1 | Containment and metering | 1, 3 | Run |
| P2 | First end-to-end run and real costs | 4, 5, 8 | Run, small tasks |
| P3 | A prepared context pack against searching by the agent | 8 | Not run |
| P4 | Prompt layout and batching for cache hits | 8 | Not run |
| P5 | Runaway detection and budget extensions | 8 | Not run |
| P6 | Routines on a git host for a week | 8 | Not run |
| P7 | Cell start-up and concurrency on one machine | 8 | Not run |
| P8 | Quota of a flat-rate plan | 8 | Not run |
| P9 | Platform features and prices | 8 | Run, desk research |
| P10 | Token cost of delivery levels | 6 | Run |
| P11 | Quarantined reader model | 6 | Run, without adaptive attacks |
| P12 | Package path | 6 | Run |
| P13 | Verdicts and revocations shared by two operators | 6 | Not run |
| P14 | Gate core | 5 | Run |
| P15 | Integrity of test results | 5 | Run |
| P16 | Visible against held-out tests | 5 | Not run |
| P17 | Reviewer agent calibration | 5 | Run, small test changes |
| P18 | Confirmation flow | 5 | Run |
| P19 | Learning loop | 5 | Not run |
| P20 | Scheduler and shared state | 1, 5, 8 | Run |
| P21 | Egress inspection | 7 | Not run |
| P22 | Spec intake: questions, chat, checks and signing page | 4 | Run, small specs, one real person |
| P23 | An account of its own for the factory, and one for the agent that builds it. Signing with a password manager key | 2, 3 | Run, one round. With the factory in the operator’s account only the self-test ran, and passed |
| P24 | Capability check | 2, 5 | Run on honest changes. No new hostile cases, so B5 stays open |
| P25 | Removing each control to test the tests | 10 | Not run |
| P26 | Rehearsal of an operations kit | 9 | Not run |
| P27 | Reviewer agent on builds, and code that attacks its session | 5 | Not run |
| P28 | Local models behind the gateway: metering, capacity beside running cells, and P2’s tasks and P17’s test changes on a local model | 8 | Not run |

E1 to E4 are extensions of P1, P2, P9 and P6, described in [chapter 11](../design/11-evaluation-procedure.md#what-rests-on-guesses).
