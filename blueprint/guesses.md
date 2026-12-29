# What is still a guess

This is the list to read before trusting a number or a mechanism in this blueprint. 66 of the 100 numbered values are guesses in full or in part, and 39 are [measured](evidence/measurements.md) in full or in part. Some whole mechanisms have never run at all, and ten known attacks have no working control.

A guess is not a random number. It is a starting value with a reason, and a named way to replace it. A factory can start with these values and correct them from its own records.

Roles that agents fill are named as such, for example “the reviewer agent”. An operator is always a person. [Who is who](README.md#who-is-who) has the full list.

## What could change the design

These are ordered by how much would have to change if the guess is wrong.

| What is assumed | If it is wrong | What settles it |
| --- | --- | --- |
| A reviewer agent catches at least half of the wrong tests | The reviewer agent step for tests goes, and wrong tests need another control | P17, **in progress** |
| A person signs a spec that is complete and means one thing | Everything downstream builds the wrong product correctly | P22, **not run** |
| A check for undeclared capabilities stops few honest changes | The most serious attack path (B5) stays open | P24, not run |
| The factory can run in its own account on an operator’s machine | A program with the operator’s rights can use the merge key (K1) | P23, not run |
| Costs of small tasks say something about larger ones | Prices, tier choice and budgets need new values | The first real product |
| Golden tasks detect a harmful factory change | Factory upgrades are a matter of faith | E2, not run |
| Every factory can check merges that the git host cannot refuse | A bad merge goes unnoticed | A short test, G89 |
| An operations kit written by agents is enough to run a product | The customer case fails | P26, not run |

## Open until P17: does a reviewer agent catch wrong tests?

In P2, 7 of 34 accepted test changes were wrong and no gate saw it. So this version asks for a reviewer agent session on every change to protected tests, at every risk level. Whether that works is not known. These parts of the design wait for the result:

- the rule itself. It is dropped if the reviewer agent catches fewer than 30% of wrong tests. Between 30% and 50% an operator decides;
- what the reviewer agent is given. Excerpts are chosen by the files a change touches, and a change to tests touches no source code, so today’s rule gives the reviewer agent no source;
- the question it is asked, and what happens when the clause itself is unclear;
- how the verdict travels back, and whether the reviewer agent may run code;
- whether calibration uses a fixed set of cases or defects seeded among real reviews. This version describes seeding;
- how well the reviewer agent stands up to hostile text (paths B4, B5 and B7 of the [threat model](design/02-threat-model.md)).

One alternative is also measured: a second build that never sees the tests, compared with the first by script.

| Id | Quantity | Value in use | Status | What would settle it |
| --- | --- | --- | --- | --- |
| G60 | Cost of a reviewer agent session on one test change, and the share of wrong tests it catches | Unknown. Chapter 5 asks for this session on every change to protected tests | Guess | P17 |
| G94 | Share of wrong test changes a reviewer agent must catch for the rule to stay. Default of a product setting | 50% | Guess | P17 |
| G95 | Share of right test changes a reviewer agent may block. Default of a product setting | 10% | Guess | P17 |
| G96 | Share of false blocks where the repaired change is blocked again | Half | Guess | P17 |

G94, G95 and the 30% are settings of each product, so a factory can choose its own.

## Open until P22: does intake produce a good spec?

The chat, the critic agent, the independent reader agents, the planner agent and the signing page have never run. P2 used specs written by hand. The [weak points already known](design/04-intake-and-planning.md#known-weak-points) are in chapter 4.

| Id | Quantity | Value in use | Status | What would settle it |
| --- | --- | --- | --- | --- |
| G50 | Spec chat: questions at a time, and critic agent rounds | 3 and 2 | Guess | P22 |
| G97 | Cost of intake per spec | Unknown | Guess | P22 |
| G98 | Share of hidden requirements the spec chat recovers | Unknown | Guess | P22 |
| G99 | Share of planted ambiguity each spec check catches, with its false alarms | Unknown | Guess | P22 |
| G100 | A person’s minutes per spec | Unknown | Guess | P22 |

Path S5 of the threat model, a person who signs a spec that says something they did not want, also waits for P22.

## Attacks with no working control

Of 58 attack paths, 14 are answered by a measured control, 15 are partly tested, 19 have a control on paper only and 10 have none that works. A control is designed for each of the ten, and none is built. [Chapter 2](design/02-threat-model.md#paths-with-no-control) describes them.

| Path | Attack | Designed control | Tested by |
| --- | --- | --- | --- |
| B5 | A change passes every gate and also does something hostile | Capability check on what a change newly uses | P24 |
| K1 | A program with the operator’s rights uses the merge key | An account of its own for the factory | P23 |
| B10 | The release build reaches the signing key | A build cell without keys or network | A hostile build script |
| C3 | A broken shared kernel reaches the gate cells | A kernel or virtual machine apart for gates | P1’s suite on the new placement |
| C8, C9 | A scout agent carries private data to the open web | Two kinds of scout agent; questions capped, scanned and counted | P21 |
| K6 | The git host’s rules are switched off | Read them at start and daily, and refuse to merge when they differ | A scratch repository |
| Q10 | A documentation routine leaks its write key | No such routine at L1 | A hostile document |
| S3 | A background program steals a touch | An account of its own; an unrequested prompt stops the factory | P23 |
| K7 | A revocation is hidden from a new machine | Compare its state with a second operator or a signed checkpoint | P13 |

## Mechanisms that have never run

Each is designed in full and rests on reasoning alone.

| Mechanism | Chapter | Would be tested by |
| --- | --- | --- |
| Spec chat, critic, independent reader and planner agents | [4](design/04-intake-and-planning.md) | P22 |
| Reviewer and adversary agents | [5](design/05-gates-and-learning.md) | P17 (reviewer agent) |
| Held-out tests | [5](design/05-gates-and-learning.md) | P16 |
| Learning loop with weekly factory releases | [5](design/05-gates-and-learning.md) | P19 |
| Labels on content that follow a cell and change what it may do | [2](design/02-threat-model.md) | Nothing planned |
| Inspection of model calls and tool calls at the gateway | [7](design/07-egress-gateway.md) | P21 |
| Runaway detection and budget extensions | [8](design/08-cost-model.md) | P5 |
| Operations kit, rollout and rollback | [9](design/09-operations-kit.md) | P26 |
| Test instance as a whole, golden tasks, control removal | [10](design/10-testing-the-factory.md) | E2, P25 |
| Check of new merges at each fetch | [3](design/03-setup-and-agent-contract.md) | A short test, G89 |
| Two real operators on two machines | [3](design/03-setup-and-agent-contract.md) | The first factory with two |
| Everything at L2 and L3 | all | Not in this version |

## The register

Ids are never reused, and a prototype refers to the id it measures. The prototypes are in the [catalogue](evidence/README.md#prototype-catalogue).

### Threats and setup (chapters 2 and 3)

| Id | Quantity | Value in use | Status | What would settle it |
| --- | --- | --- | --- | --- |
| G76 | Share of honest changes the capability check stops or raises | At most 10% | Guess | P24, over P2’s 119 accepted changes |
| G77 | Longest question to a web scout agent | 300 characters | Guess | P21 |
| G78 | How often the git host’s rules are read | At start and once a day | Guess. The gap is at most one day of merges | Operation |
| G79 | The factory’s own account works with both container runtimes, the firewall rule, notifications and the presence key | Yes | Guess | P23 |
| G87 | Fetch, claim and renewal times | Fetch every 60 s, claims last 10 minutes, renewal every 200 s | Guess. Used in P20 on simulated time and in one operator session | First factory with two real operators |
| G88 | Cadence and billed time of the routine job | Hourly, about 720 billed minutes a month | Guess, calculated from per-minute rounding | First month of a real factory |
| G89 | The fetch check on product merges is enough on a host that runs no custom checks | Yes | Guess. The check is not built | A short test beside the factory’s own tests |
| G90 | Cost and time of the whole conformance kit per combination | Under $1 and under five minutes | Guess. P1’s part cost $0.07 to $0.20 in one to two minutes | First run of the full kit |
| G91 | Work to write an adapter for a third agent | About a day | Guess | Whoever adds the third agent |
| G92 | Setup time | Half a day for the first operator, about an hour for the second | Guess | First factory built from the blueprint |
| G93 | Both example layouts pass the separation test on a common git host | Yes | Guess, in part from host documentation | Setup step 1, on scratch repositories |

### Intake and budgets (chapter 4)

| Id | Quantity | Value in use | Status | What would settle it |
| --- | --- | --- | --- | --- |
| G10 | Intent pause | Spend plus the forecast for remaining tasks passes the signed ceiling. Replaces twice the planner agent’s estimate: in a study of coding agents the median self-estimate was 22% of the input tokens used | Guess. P2 did not settle it: in a replay of 8 specs only one pause came early enough to save money | then production data |
| G51 | Clauses per task, and per spec size (XS, S, M, L) | 1, 3, 10 and 25 clauses for a spec of size XS, S, M and L | Guess. Clauses per task are measured | then real specs |
| G52 | Reserve for replanning in a spec’s forecast | 20% | Guess. P2 could not measure it, because its plans came from fixed patterns and nothing was replanned | First specs with a planner agent |
| G54 | Tasks in a new product’s first funding step | 10 | Guess | First new product |
| G56 | Spec gaps one task may report | 3 | Guess. P2 saw 0 reports in 158 tries, but one clause was ambiguous and nobody reported it | then real specs |

### Gates (chapter 5)

| Id | Quantity | Value in use | Status | What would settle it |
| --- | --- | --- | --- | --- |
| G57 | Share of right work a gate rule may refuse | 5% | Guess. In P2, G3 refused 43% of right test changes and 7% of right builds | Honest work corpus |

### Remote content (chapter 6)

| Id | Quantity | Value in use | Status | What would settle it |
| --- | --- | --- | --- | --- |
| G40 | Turns an agent carries a fetched page for | Unknown, to be measured by P2’s golden task runs. P10 used T = 10 to 40 as a band. The earlier ledgers hold no run that fits (0 of 250 real-agent runs made a served documentation request) | Guess. P2 fetched no pages. A repository file an agent had read was sent again in 4 later calls at the median, over only 9 reads | P2 |
| G63 | What it costs an attacker to buy a place on a most-used list | Unknown. The new-name rule rests on it being expensive | Guess | Nothing planned |
| G64 | Package names one task may cause an outside request for | 5 with the typed request | Guess. It bounds the leak through chosen names to 14 bytes a task | Real tasks |
| G65 | Security fixes that need the path around the cooldown, and the price of one review | Differences up to 60,000 characters are reviewed | Guess. 4 of 20 real fixes were larger | P12 |

### Cost, context and runaway detection (chapter 8)

| Id | Quantity | Value in use | Status | What would settle it |
| --- | --- | --- | --- | --- |
| G1 | Context ceiling as a share of the model's window | Well below the window; share unknown. P2 saw no loss up to 46,000 tokens, its largest context | Guess | P3 |
| G2 | Builder agent task pack size | 20 to 40k tokens | Guess | P3 |
| G5 | Cache hit rate with and without harness batching | Unknown | Guess | P4 |
| G6 | Soft budget warning | 80% | Guess | P5 |
| G7 | Budget extension size | Up to 15% | Guess | P5 |
| G8 | Runaway thresholds: turns without progress, repeat count, token-rate percentile | Turns without progress, repeat count and token rate: no value yet | No value. The containment threshold is [measured](evidence/measurements.md) | P1 (containment), P5 (rest) |
| G9 | Factory circuit breaker | 3x trailing hourly spend | Guess | P5, then production data |
| G11 | Builder agent wall clock | 30 to 45 minutes for larger tasks | Guess. Small tasks are measured | P7 |
| G13 | Flat-rate plan capacity per window | Unknown | Guess | P8 |
| G14 | Billed versus real routine minutes | Rounding loss unknown | Guess | P6 |
| G15 | Cells per operator machine | 2 agent cells at once on a runtime with a kernel per cell | Guess, from measured memory per cell | P7 (inputs: P1) |
| G49 | Reminder cadence for a waiting request (4 hours, then daily) | Not measured; a policy value, tested on the injected clock | Guess | P20 |

### Operations kit (chapter 9)

| Id | Quantity | Value in use | Status | What would settle it |
| --- | --- | --- | --- | --- |
| G67 | Time a full rehearsal of an operations kit (K1 to K3) takes on one machine | Under 15 minutes for a small service | Guess | P26 |
| G68 | Cost of one blind rehearsal agent run | Under $1 | Guess | P26 |
| G69 | Share of planted kit gaps the blind rehearsal agent finds, against a reviewer agent that only reads | Clearly more, amount unknown | Guess | P26 |
| G70 | Share of changes that need a kit task | 1 in 5 | Guess | First real product |
| G71 | Longest wait for a staged rollout step to see enough requests | 4 hours | Guess | First operated product |
| G72 | Time the old version stays ready after a switch | 24 hours | Guess | First operated product |
| G73 | Failed actions before a person is called | 2 | Guess | P26, then real incidents |
| G74 | How often the full life cycle check (K2) runs without a trigger | Monthly | Guess | First operated product |
| G75 | Share of operation-related changes the K0 script misses | Under 10% | Guess | P26 |

### Tests and golden tasks (chapter 10)

| Id | Quantity | Value in use | Status | What would settle it |
| --- | --- | --- | --- | --- |
| G19 | Golden task set size per role | 60 tasks by default for builder and test writer agents together, set in the factory settings | Guess | E2 |
| G20 | Repetitions per task (k) | 2 by default | Starting default, a factory setting. More tasks find more than more runs | E2 |
| G80 | Time to remove every control once | Under 30 minutes | Guess | P25 |
| G81 | Size of the honest work corpus per language | 60 different tasks | Guess | P25, then real work |
| G82 | Golden tasks replaced per quarter | A quarter of the set | Guess | First year of use |
| G83 | Size of the purpose-built reference product | About 3,000 lines | Guess | Building it |
| G84 | Eval budget per month, builder and test writer agents | $58 at P2’s prices | Guess, calculated from P2 | First months of use |
| G86 | Operator time to admit one golden task | 30 minutes | Guess | E2 |

### Evaluation (chapter 11)

| Id | Quantity | Value in use | Status | What would settle it |
| --- | --- | --- | --- | --- |
| G17 | Operator effort per evaluation tier | As listed in chapter 11 | Guess | E3 |
| G18 | Replacement effort that moves an evaluation up a tier | More than a week of operator time | Guess | E3, then decision records |
| G21 | Switching margin | 10% | Starting default | E2 |
| G22 | Shadow pilot window | 50 tasks or two weeks | Guess | E2, then pilots |
| G23 | Price change that triggers re-evaluation | 20% | Starting default | E4 |
| G24 | Market scan cadence for agents and models | Quarterly | Starting default | E4 |
| G25 | Minimum assurance level per placement | As listed in chapter 11, with the two changes from the threat model | Guess | Admission of the first real components |

### Values without an id

The chapters mark these as guesses too. They get an id when something is planned to measure them.

| Value | Guess | Chapter |
| --- | --- | --- |
| Rejections before a task parks | 2 | 5 |
| Mutation score needed on changed code | 70% | 5 |
| Kinds of work that use held-out tests | Sign-in, payments, data handling, public interfaces | 5 |
| Extra review work for calibration jobs | 2 to 5% of review tokens | 5 |
| How often the factory releases a new version of itself | Weekly | 5 |
| Time before an unsigned request expires | 7 days | 5 |
| Requests an operator sees | A few a week | 5 |
| Honest content the pipeline may refuse | 2% | 6 |
| Gateway check, 95th percentile | 5 ms | 7 |
| Depth of decoding in canary and secret checks | 2 | 7 |
| Honest tasks stopped by the gateway | At most 1% | 7 |
| Cost of the intent monitor when it reads every turn | 2% of a task | 7 |
| New high-entropy text that may leave per task | 4 KB | 7 |
| Turns the monitor samples without a trigger | 20% | 7 |
| Operator drill | About an hour | 10 |
| Share of operator time and model tokens in total cost | The two largest items | 11 |
