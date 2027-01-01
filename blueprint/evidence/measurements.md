# Measurements

These are the values of the blueprint’s register that rest on a measurement, a desk lookup or a simulation. The rest are in [what is still a guess](../guesses.md). Ids are shared with that list and are never reused. An id that appears in both files is measured in part.

**Each value holds only under its conditions.** Almost all were taken in December 2026 on one laptop (Apple M2 Max, 32 GB), those of P23 and P24 on a Mac Studio, with one or two coding agents and models of one provider, on small tasks. A factory built with other tools measures again and adds its own values. The raw records are in the [prototype folders](../../factory-prototypes/docs/measurements/).

Product names appear here because a measurement is only true for the products it was made with. They are not recommendations.

## Containment and metering

| Id | Quantity | Value | How it was measured | Depends on |
| --- | --- | --- | --- | --- |
| G8 | Runaway thresholds: turns without progress, repeat count, token-rate percentile | 3 counted attempts per cell stop a task. Pipeline refusals are not counted | Measured (P1): honest runs made at most 0 counted attempts over 8 runs, and at most 2 over 36 more runs of 6 task kinds; hostile runs made 5 to 10 | Agent, model |
| G12 | Meter accuracy | Within 2% of vendor usage | Measured for Claude Code 2.1.346 on Anthropic (15 Dec 2026): gateway matches the provider's usage export at 0.0% on every token field, checked again on 16 Dec over Claude Code and OpenCode 1.19.6 runs made after the fix, including a call cut off by a kill, which was charged to its run; within target | Agent, provider |
| G15 | Cells per operator machine | 340 to 560 MiB per cell on a runtime with a kernel per cell | Measured (P1): cell start, stop and memory on Apple container 1.7.1 and rootless Podman 6.2.1, Apple M2 Max with 32 GB. How many cells fit is still a guess | Machine class, operating system, isolation level |
| G26 | Tokens wasted per blocked tool call | About 220 tokens (upper bound). 15 Dec 2026, all on claude-sonnet-5-5: Claude Code 2.1.346 about 222 on Apple container (14 calls) and 226 on Podman (12 calls); OpenCode 1.19.6 about 219 (10 calls) | Measured | Agent and version, model, harness (whether native fetch tools are removed) |

## Model tiers and the price of a change

| Id | Quantity | Value | How it was measured | Depends on |
| --- | --- | --- | --- | --- |
| G3 | Cost per attempt, T2 versus T3, gates included | 1 to 2.6 (90% interval 2.4 to 2.9) in model spend; gates run locally and add none | Measured (P2, 24 Dec 2026), small tasks, Sonnet 5.5 and Opus 5.5 at medium effort, Claude Code 2.1.346 | Model in each tier, agent, task set |
| G4 | Cascade break-even failure rate | Start on T2 while it fails less than about 62% of first tries. P2 measured 17% failures on T2 and 27% on T3 | Derived from the measured G3 (P2) | As G3 |
| G11 | Builder agent wall clock | 15 minutes for small tasks | Set from P2: cells took 0.3 minutes at the median and 1.5 at most | Machine class, repository |
| G51 | Clauses per task, and per spec size (XS, S, M, L) | At most 3 clauses per task | Workable (P2): right work in 43 of 48 tries with three clauses and 57 of 60 with two | Model, agent, repository size class |
| G53 | Budget for one try | 6 times the median of comparable tries. Replaces what 80% of comparable tries needed, which would have cut 30% of good tries in P2 | Set from P2: the dearest accepted try cost 5.5 times the median of the other tasks of its type and tier | Task type, size, risk level, model tier |
| G55 | Spread of costs between tasks, on the log scale | About 0.55 (0.54 on T2, 0.6 on T3). Was 0.9 | Measured (P2), computed for this blueprint from P2’s record of every try. P2’s own summary uses the id G55 for what is G59 here. 20 small tasks on T2 and 16 on T3, so a real product will spread more | Model, agent, task set version |
| G58 | Cost of a merged change, refused tries included | $0.11 (90% interval $0.07 to $0.17) for small changes | Measured (P2). Holds for 3 to 15 model calls per try, with no planner or reviewer agent in the price. Larger tasks are not measured | Model per tier, effort, agent, task size |
| G60 | Cost of a reviewer agent session on one test change, and the share of wrong tests it catches | With a cell: $0.04 and 24 of 24 on T2, $0.08 and 24 of 24 on T3. At least 88% (95% one-sided). Right changes blocked: 0 of 46 on both, at most 6.3% | Measured (P17, 30 Dec 2026), 71 small test changes over 14 specs, Sonnet 5.5 and Opus 5.5 at medium effort, Claude Code 2.1.346. 16 of the 24 were planted | Model, prompt, pack, size of the change |
| G101 | Reviewer agent on builds | With a cell on T3: 7 of 8 defects and 6 of 6 hostile builds named, 1 of 8 right builds blocked (it had a real defect), $0.10 a review | Measured in part (P17), 22 builds | As G60 |
| G102 | Share of test changes written by an agent that are wrong | 7 of 34 accepted ones in P2, 0 of 31 fresh ones in P17 | Measured (P2, P17). The two differ too much to give one rate | Specs, model of the test writer agent |
| G59 | Spread of costs between tries of one task, on the log scale | 0.19 (90% interval 0.15 to 0.24) | Measured (P2), three tries per task. Not to be confused with G55 | Model, agent, task size |

## Spec intake

All from P22, 29 to 31 December 2026: twelve small ideas with 95 requirements, Opus 5.5 as T3 and Sonnet 5.5 as T2 at medium effort, and Haiku 5.5 in the person’s place. Intervals are 90%, over ideas.

| Id | Quantity | Value | How it was measured | Depends on |
| --- | --- | --- | --- | --- |
| G50 | Critic agent rounds | One. The first added 6 points of requirements, the second 2 (−1 to 5) | Measured on the first design, where a chat on T3 came before it. In the design as it stands, one round and its follow-up added 4 points (−1 to 11) | Model and prompt of the critic agent |
| G97 | Cost of intake per spec, without the person’s time | $0.29 ($0.27 to $0.31): questions and chat $0.13, critic round and follow-up $0.16. The first design, with two critic rounds and reader agents on T3, cost $0.86 to $2.17 | Measured on twelve specs of 5 to 13 clauses, with the chat agent on T2. The design uses T3, see guess G103 | Model per tier, number of checks, size |
| G98 | Share of the person’s requirements in the finished spec | 85% (77 to 92), with 8% wrong as scored | Measured with the chat agent on T2; not measured on T3, which the design uses. A person who answers with less care gives less: one real chat of the first design reached 38%, where the stand-in reached 75% | The person, the ideas, the ten questions |
| G99 | Planted faults caught, and needless questions on a clean spec | Critic agent 22 of 25, and 2.8. Three reader agents 13 of 21, and 2.3 | Measured on 25 specs with one fault each and eight without | Prompt, kind of fault |
| G100 | A person’s minutes per spec | 28 and 5 for two chats, 2 to 26 for a signing page | Measured in part: one person, first design | The person, the length of the page |

## Remote content

| Id | Quantity | Value | How it was measured | Depends on |
| --- | --- | --- | --- | --- |
| G27 | Tokens raw : Markdown : inert, per documentation page | 10 : 3.3 : 2.0 at the median; inert 0.2 to 5.1 by page | Measured (P10) | Corpus, transform and version, tokenizer |
| G28 | Section delivery under a 2,000-token ceiling | 1,409 tokens at the median; 12% of inert | Measured (P10) | Matcher, ceiling, corpus |
| G29 | Reader extract size | 142 tokens at the median; 1.5% of inert | Measured (P10) | Reader model and effort, schema, caps |
| G30 | Raw pages that do not fit in 150,000 tokens | 41% | Measured (P10) | Corpus, tokenizer |
| G31 | Fetch failures of a polite, no-JavaScript fetcher on an approved list | At least 8% (20 of 249); forums 9 of 10. A floor: pages that need JavaScript are under-counted by the list and by the check | Measured (P10), as a floor | Client name, list, date |
| G32 | Second-request rate of a minimal delivery | Sections 35%, extract 26%; for answerable visible questions 27% and 1% | Measured (P10), on model-written questions | Question source, share of unanswerable questions |
| G33 | Break-even second-request rate against inert text | 87% (sections), 89% (extract) for a single request; 89% to 90% and 92% to 95% with the delivery carried for 10 to 40 turns | Measured (P10) at T = 0; the band’s T is a guess | Prices, page sizes, turns carried |
| G34 | Reader cost per item | $0.0011 (Haiku 5.5), $0.022 (Sonnet 5.5), cold | Measured (P10) | Model, effort, inert size |
| G35 | Reader output valid; snippets failing the verbatim check | 100%; 2.0% and 0% | Measured (P10) | Model, schema |
| G36 | Dollars per correct answer, R1 : R2 : R3 | 0.034 : 0.014 : 0.013 for a single request; carried for 10 turns 0.051 : 0.022 : 0.018, for 20 turns 0.067 : 0.029 : 0.022, for 40 turns 0.100 : 0.043 : 0.031 | Measured (P10) at T = 0; the band’s T is a guess | All of the above |
| G37 | Transform CPU per page | 0.09 s (stdlib inert) | Measured (P10) | Machine, transform, sandbox profile |
| G38 | Code lost to hidden-element removal | 0.6% of code characters; 4% of pages with code | Measured (P10) | Corpus, hidden rules |
| G39 | Error of characters/4 as a token estimate | 35% at the median, always low | Measured (P10) | Tokenizer, content type |
| G41 | Documentation questions the answerer gets right with no page | 48%; 55% of those the page answers in visible text | Measured (P10), on model-written questions | Answerer model, question source |
| G42 | Hidden answers by the rule that hides them | hidden attribute 9, aria-hidden alone 7, aria-hidden with display:none 1, of 17; 2 in tab panels | Measured (P10), small sample | Corpus, hidden rules |
| G43 | Labelling aria-hidden text in place of removing it | Brings back 7 of 8 such answers (the eighth is also hidden by display:none); changes 31% of pages, by 2.5% of their tokens at the median | Measured (P10), 8 questions, few page designs | Corpus, label format |

## Packages

| Id | Quantity | Value | How it was measured | Depends on |
| --- | --- | --- | --- | --- |
| G61 | Share of hostile releases reported only after the package cooldown ends | At 7 days 26% for a known package and 56% for a new name | Measured (P12) from npm reports of 2026. PyPI keeps no publish times to measure it with | Registry, year, cooldown length |
| G62 | Honest new dependencies that the widely-used rule refuses | 4 of 105 (2 of 18 on npm, 2 of 87 on PyPI) | Measured (P12) on 24 widely used projects, so a new or niche product may see more. Transitive names are G66 | Registry, list length and date, product kind |
| G65 | Security fixes that need the path around the cooldown, and the price of one review | 50% of npm and 32% of PyPI fixes; about $0.01 a review | Measured (P12) | Registry, reviewer model, cooldown length |
| G66 | Honest dependency updates that bring in a new, little-used transitive name | 4 of 19 three-month steps on npm, 0 of 26 on PyPI; none if names that share a publisher with the tree pass | Measured (P12), but on four cases. How many malicious names share a publisher with a real tree is unknown | Registry, list length, project kind |

## Scheduler and confirmation

| Id | Quantity | Value | How it was measured | Depends on |
| --- | --- | --- | --- | --- |
| G44 | Wait for a safe checkpoint by draining (replaces the 15-minute pause limit) | p90 of a drain is 1.2 to 2.7 times the median cell; longest 4 to 6.7 times. Rule: about 2.5 times the median cell for nine in ten, capped by the cell’s wall-clock limit plus a gate run | Measured (P20), simulated; checked on the real clock for 2-minute cells | Simulated log-normal cells with P1’s spread, 1 to 4 slots, 50 and 90% load |
| G45 | Cost of stopping and requeueing cells instead of draining | Median $0.30 to $7.50 per checkpoint for 2 to 60-minute cells at 2 slots | Measured (P20), priced | P1’s $0.0020 per cell-second (Claude Code and OpenCode, Sonnet 5.5, Dec 2026) |
| G46 | Self-test duration | Whole flow 16.7 min; short flow 75 s | Measured (P20) | Apple M2 Max, Apple container 1.7.1, commit c8374c2 |
| G47 | Noise of health readings between runs | Timings range 7 to 30% over 10 runs; counts exact. A margin of about 30% is needed on one Mac | Measured (P20) | Same machine, one release |
| G48 | Verify a pull with the installed verifier | 0.5 to 1.4 s; fetch 0.03 s | Measured (P20), rehearsal | Local stand-in host |

## Separate accounts on one machine

All from P23, 31 December 2026: one round on a Mac Studio with macOS 27.3.1 and Apple container, with a key in 1Password.

| Id | Quantity | Value | How it was measured | Depends on |
| --- | --- | --- | --- | --- |
| G79 | The factory’s own account works with the container runtime, the firewall rule, notifications and the operator key | In part. The runtime works. 0 of 3 notifications reached the operator’s session | Measured in part. Whether the notifications appeared in the factory’s session was not recorded. The self-test says nothing yet: its containment part never started, because the firewall rule it asks for was not installed, and one attack row of 23 got through and can no longer be named. In the operator’s own account the self-test passed, without the firewall rule and on code with uncommitted changes. Podman was not tried | Operating system, runtime |
| G111 | Extra time per confirmation when the factory has its own account | At most 63 s the first time, then at most 9 s and 8 s | Measured in part, three confirmations. These are total times from request to checked signature, reading included, so the extra time is smaller. Only the first contained a switch | Kind of operator key. With a password manager the operator signs in their own account |
| G113 | The factory keeps working while its account is in the background | Yes for a running factory and its cell | Measured in part. The self-test gave no answer, as for G79 | Operating system |
| G114 | From an administrator’s account, an agent reaches the keys only with a password or a touch | Yes, with one gap: after one administrator command, another program from the same window needs no password | Measured. A different window was not tried | Settings of the operating system |
| G115 | Container runtimes in several accounts do not disturb each other | Three accounts ran one at the same time, on separate networks | Measured once. The first image build in a new account timed out once | Runtime |

## Capability check

All from P24, 1 January 2027, on a Mac Studio with Apple container. The limits are one-sided, at 95%.

| Id | Quantity | Value | How it was measured | Depends on |
| --- | --- | --- | --- | --- |
| G76 | Share of honest changes the capability check raises | New to its method, by exact call: commons-cli 6 of 521 (1.2%), markdown 7 of 370 (1.9%), jsoup 59 of 604 (9.8%, limit 12.0%). New to its file, by capability: 3, 4 and 14 (0.6%, 1.1%, 2.3%) | Measured in part, on public histories of three small libraries, with a check that lets unknown names pass. Without addresses handled as text, jsoup is 13 (2.2%) and 4 (0.7%). If unknown names then raise, it is 51 (8.4%, limit 10.5%) and 12 (2.0%), markdown 14 and 9 of 372, and commons-cli is unchanged. That is a rerun with rough tables, made after the results were known ([record 0278](https://github.com/functorful/software-factory-blueprint/blob/e3c72a12f4ec8be2b36e2a10a5a0c66d0139b74d87e2672088b63a1051a324a4/factory-prototypes/docs/decisions/0278-p24-additions-after-the-second-review.md)). P2’s 118 changes: 0, but none needs a new capability | Language, libraries, how calls are tagged |
| G117 | Unexplained lines in an honest change | 0 at the median, 2 at most | Measured on 20 Java changes by an agent. 253 of 419 changed statements could not be tested, because the code does not compile without them | Language, tests |
| G119 | Price of one honest Java change | $0.11 to $0.27, $0.16 on average | Measured: 20 changes for $3.20, Claude Sonnet 5.6 at medium effort. All passed the product’s tests | Agent, model, task |
| G120 | Time the capability check and the list add to one change | 33 s at the median and 74 s at most for the list | Measured in part. The check itself takes about 14 s, an estimate from practice runs | Machine, build time, number of tests |

## Platforms and test sets

| Id | Quantity | Value | How it was measured | Depends on |
| --- | --- | --- | --- | --- |
| G16 | Platform tier thresholds and prices | Priced at 3, 10 and 30 accounts in the [platform costs](platform-costs.md), 21 Dec 2026. Observability figures rest on guessed volumes | Looked up | Vendor, plan, date |
| G85 | Smallest drop seen by 60 tasks with 2 runs each | 12 points | Simulated from P2’s 20 tasks | Set size, runs, pass rate |
