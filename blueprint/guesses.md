# What is still a guess

This is the list to read before trusting a number or a mechanism in this blueprint. 79 of the 122 numbered values are guesses in full or in part, and 56 are [measured](evidence/measurements.md) in full or in part. Some whole mechanisms have never run at all, and eight known attacks have no working control. Two more are accepted.

A guess is not a random number. It is a starting value with a reason, and a named way to replace it. A factory can start with these values and correct them from its own records.

Roles that agents fill are named as such, for example “the reviewer agent”. An operator is always a person. [Who is who](README.md#who-is-who) has the full list.

## What could change the design

These are ordered by how much would have to change if the guess is wrong.

| What is assumed | If it is wrong | What settles it |
| --- | --- | --- |
| A person signs a spec that is complete and means one thing | Everything downstream builds the wrong product correctly | The first real specs. P22 tried twelve small ideas, almost all with a model in the person’s place |
| A reviewer agent does as well on larger changes and on builds as on small test changes | Wrong tests and defects pass at higher risk levels | P27, not run, and each factory’s calibration set |
| A check for undeclared capabilities finds hidden behaviour | The most serious attack path (B5) stays open | Step 2.13, with hostile changes its author did not write. [P24](evidence/README.md#p24-does-a-capability-check-find-hidden-behaviour) showed only that it raises under 10% of honest changes in three small libraries |
| The operator’s machine is clean, and from hardening level H2 up no agent runs in the account with the keys | Whoever gets in can act as the factory (K1, S3) | Nothing. It is [accepted](design/02-threat-model.md#risks-accepted-because-the-machine-is-trusted) |
| A build agent in an account of its own cannot reach the factory’s keys, cells or gateway | Whoever repairs the factory with an agent hands it the keys | The seven tries in setup steps 5 and 7. [P23](evidence/README.md#p23-separate-accounts-on-one-machine) saw the keys and every call to the gateway refused, with the factory in an account of its own. Stopping a cell and joining the factory’s network were not settled |
| A local model does T1 and T2 work well enough | A factory that relies on one pays in failed tries and waiting time | [Two builds](evidence/README.md#two-builds-with-a-local-model) give a first hint. P28, not run, and each factory’s golden tasks |
| Costs of small tasks say something about larger ones | Prices, tier choice and budgets need new values | The first real product |
| Golden tasks detect a harmful factory change | Factory upgrades are a matter of faith | E2, not run |
| Every factory can check merges that the git host cannot refuse | A bad merge goes unnoticed | A short test, G89 |
| An operations kit written by agents is enough to run a product | The customer case fails | P26, not run |

## The reviewer agent: what P17 left open

P17 showed that a reviewer agent that can run code catches wrong tests ([evidence](evidence/README.md#p17-does-a-reviewer-agent-catch-wrong-tests)). These points are still open:

- how it does on larger changes, in other languages and on specs unlike the 14 that were tried;
- how often it catches defects in builds, and how often it blocks right ones;
- whether code under review can take over its session, once that code runs as a second user;
- how often test writer agents make mistakes. That decides how much a review is worth.

| Id | Quantity | Value in use | Status | What would settle it |
| --- | --- | --- | --- | --- |
| G94 | Share of wrong test changes a reviewer agent must catch for the rule to stay. Default of a product setting | 50% | Chosen. Passed in P17 | Each product’s own experience |
| G95 | Share of right test changes a reviewer agent may block. Default of a product setting | 10% | Chosen. Passed in P17 | Each product’s own experience |
| G96 | Share of false blocks where the repaired change is blocked again | Half | Guess. P17 had no false block to follow | The first false blocks in real use |
| G101 | Reviewer agent on builds: share of defects caught, and share of right builds blocked | Most, and at most 10% | Guess. P17 tried 22 builds | P27 |

G94, G95 and the 30% below which the rule is dropped are settings of each product, so a factory can choose its own.

## Intake: what P22 left open

P22 showed that ten questions, a short chat and one critic round give a usable small spec ([evidence](evidence/README.md#p22-does-intake-find-what-the-person-wants)). These points are still open:

- what real people get out of it. One person tried two chats and six signing pages;
- the chat agent on the best tier after the ten questions. P22 ran that order with the mid tier;
- specs of more than 13 clauses, new products, and high risk;
- whether a better spec gives better code;
- rules that were added because of P22 and not tried: the script records every answer, a failure is asked about unless the agent rules it out, each proposed clause gets its own yes or no, and the critic agent may lower an origin.

| Id | Quantity | Value in use | Status | What would settle it |
| --- | --- | --- | --- | --- |
| G50 | Spec chat: questions at a time | 3 | Guess. Critic agent rounds are measured | The first real specs |
| G100 | A person’s minutes per spec | About 5 to 30 for a chat, 2 to 26 for a page | One person. Too few to plan with | The first real specs |
| G103 | Price of intake for small specs at low risk, for sizes M and L or R2, and for R3 | About $0.80, at most about $1.00, and $1.45 | Guess, added up from parts. For small specs: the $0.29 of G97 holds about $0.05 for the critic agent’s own call. The rest, $0.24, is the chat agent’s: the chat and the repair after the critic round. At three times the price that is about $0.72, and $0.77 in all | The first such specs |
| G104 | Asking about a failure, unless the agent rules the case out, lowers what a spec gets wrong | Yes | Guess, on one case in P22 | The first real specs, or the intake set |
| G105 | For an existing codebase, clauses written from the code area by area are enough | Yes | Guess | The first existing product |

## Attacks with no working control

Of 58 attack paths, 14 are answered by a measured control, 18 are partly tested, 16 have a control on paper only, 8 have none that works and 2 are accepted. A control is designed for each of the eight. Only the one for B5 was tried, and it is not shown to work. The build guide gives each path [a deadline](build-guide.md#close-each-gap-before-it-can-hurt). [Chapter 2](design/02-threat-model.md#paths-with-no-control) describes them.

| Path | Attack | Designed control | Tested by |
| --- | --- | --- | --- |
| B5 | A change passes every gate and also does something hostile | Capability check on what a change newly uses | P24, on honest changes only. Step 2.13 tests the rest |
| B10 | The release build reaches the signing key | A build cell without keys or network | A hostile build script |
| C3 | A broken shared kernel reaches the gate cells | A kernel or virtual machine apart for gates | P1’s suite on the new placement |
| C8, C9 | A scout agent carries private data to the open web | Two kinds of scout agent; questions capped, scanned and counted | P21 |
| K6 | The git host’s rules are switched off | Read them at start and daily, and refuse to merge when they differ | A scratch repository |
| Q10 | A documentation routine leaks its write key | No such routine at L1 | A hostile document |
| K7 | A revocation is hidden from a new machine | Compare its state with a second operator or a signed checkpoint | P13 |

**Accepted:** K1, a program with the operator’s rights uses the merge key, and S3, a background program steals an approval. Both need a hostile program on the operator’s trusted machine, or an agent that the operator lets into that account at [hardening level](design/12-hardening.md) H1. [Chapter 2](design/02-threat-model.md#risks-accepted-because-the-machine-is-trusted) says what each could do and what would close it.

## Mechanisms that have never run

Each is designed in full and rests on reasoning alone.

| Mechanism | Chapter | Would be tested by |
| --- | --- | --- |
| Intake for sizes M and L, new products and high risk, and planning by an agent beyond small work | [4](design/04-intake-and-planning.md) | The first such specs |
| Adversary agents | [5](design/05-gates-and-learning.md) | Nothing planned |
| A second user or cell for the code a reviewer agent runs | [5](design/05-gates-and-learning.md) | P27 |
| Held-out tests | [5](design/05-gates-and-learning.md) | P16 |
| Learning loop with weekly factory releases | [5](design/05-gates-and-learning.md) | P19 |
| Labels on content that follow a cell and change what it may do | [2](design/02-threat-model.md) | Nothing planned |
| A local model behind the gateway | [8](design/08-cost-model.md#local-models) | P28 |
| The factory in the operator’s own account, next to an account for the agent that builds or repairs it | [3](design/03-setup-and-agent-contract.md#who-fixes-the-factory-once-its-keys-exist) | Setup steps 5 and 7. P23 tried both in accounts of their own |
| An operator key in a file with a passphrase, and a refused prompt of a password manager | [3](design/03-setup-and-agent-contract.md#three-kinds-of-operator-key) | Nothing planned |
| Integration tests against a service inside the gate cell | [5](design/05-gates-and-learning.md#tests-that-need-a-service) | The first product that needs one |
| Test integrity and package rules for languages other than Python and TypeScript | [5](design/05-gates-and-learning.md#a-language-nobody-has-measured), [6](design/06-remote-resources.md) | The first such product |
| The factory’s release path taking over from a product’s own pipeline | [9](design/09-operations-kit.md#a-product-that-already-releases-by-itself) | The first product that has one |
| Release builds for several operating systems | [3](design/03-setup-and-agent-contract.md#sandboxes) | Not designed |
| Hardening levels and profiles as a whole: the check at start, moving up, and every option of H3 and H4 that is not in another row | [12](design/12-hardening.md) | The first factories that use them |
| A referee outside the machine that repeats the gates | [12](design/12-hardening.md) | Nothing planned |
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
| G76 | Share of honest changes the capability check stops or raises | At most 10%, as the upper end of a 95% interval | Guess for a product with many libraries. Three small libraries are [measured](evidence/measurements.md#capability-check) | Step 2.13, on the product’s own changes |
| G77 | Longest question to a web scout agent | 300 characters | Guess | P21 |
| G78 | How often the git host’s rules are read | At start and once a day | Guess. The gap is at most one day of merges | Operation |
| G79 | The factory’s own account, which is optional, works with both container runtimes, the firewall rule, notifications and the operator key | Assumed. One runtime works. Notifications did not reach the operator (0 of 3) | Guess for the second runtime, the firewall rule and the self-test. The rest is [measured](evidence/measurements.md#separate-accounts-on-one-machine) | Whoever chooses this layout |
| G87 | Fetch, claim and renewal times | Fetch every 60 s, claims last 10 minutes, renewal every 200 s | Guess. Used in P20 on simulated time and in one operator session | First factory with two real operators |
| G88 | Cadence and billed time of the routine job | Hourly, about 720 billed minutes a month | Guess, calculated from per-minute rounding | First month of a real factory |
| G89 | The fetch check on product merges is enough on a host that runs no custom checks | Yes | Guess. The check is not built | A short test beside the factory’s own tests |
| G90 | Cost and time of the whole conformance kit per combination | Under $1 and under five minutes | Guess. P1’s part cost $0.07 to $0.20 in one to two minutes | First run of the full kit |
| G91 | Work to write an adapter for a third agent | About a day | Guess | Whoever adds the third agent |
| G92 | Setup time | Half a day for the first operator, about an hour for the second | Guess | First factory built from the blueprint |
| G93 | Both example layouts pass the separation test on a common git host | Yes | Guess, in part from host documentation | Step 1.3 of the build guide, on scratch repositories |
| G111 | Extra time per confirmation when the factory has its own account | Under 60 s | Guess where each confirmation needs a switch of account, as with a touch key. With a password manager only the total is [measured](evidence/measurements.md#separate-accounts-on-one-machine) | Whoever chooses this layout |
| G112 | Extra setup time for the build agent’s account and one for the factory | 45 minutes | Guess. P23 took about 75 minutes, most of it lost to faults in its own scripts | The first factory that does it |
| G113 | The factory keeps working in the background in its own account | Yes | Guess for the self-test. A running factory is [measured](evidence/measurements.md#separate-accounts-on-one-machine) | Whoever chooses this layout |
| G121 | Time to move a factory from hardening level H1 to H2, with new keys and a look back | An afternoon | Guess | The first factory that moves up |
| G122 | A factory in a virtual machine can start cells with a kernel each | Not on macOS as the guest, by its maker’s word. On other systems it depends on the processor and the system | Guess, from vendor pages | Step 1.4, by whoever wants this option |
| G109 | Days without a sign of life from the routines before the factory warns | 2 | Guess | First months of a real factory |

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
| G116 | Hostile changes with a new capability that the check names | All of at least 19, which shows at least 85% | Guess. P24 wrote no such cases | Step 2.13 |
| G118 | Hostile changes that use nothing new whose lines are on the list of unexplained lines | At least 80% | Guess. Not measured in P24 | Hostile changes written for it |
| G120 | Time the capability check and the list add to one change | Under 2 minutes | Guess for the check, about 14 s by an estimate. The list is [measured](evidence/measurements.md#capability-check) | The first factory that builds it |
| G57 | Share of right work a gate rule may refuse | 5% | Guess. In P2, G3 refused 43% of right test changes and 7% of right builds | Honest work corpus |

### Remote content (chapter 6)

| Id | Quantity | Value in use | Status | What would settle it |
| --- | --- | --- | --- | --- |
| G40 | Turns an agent carries a fetched page for | Unknown. P10 used T = 10 to 40 as a band. The earlier ledgers hold no run that fits (0 of 250 real-agent runs made a served documentation request) | Guess. P2 fetched no pages. A repository file an agent had read was sent again in 4 later calls at the median, over only 9 reads | The first factory whose agents fetch documentation |
| G63 | What it costs an attacker to buy a place on a most-used list | Unknown. The new-name rule rests on it being expensive | Guess | Nothing planned |
| G64 | Package names one task may cause an outside request for | 5 with the typed request | Guess. It bounds the leak through chosen names to 14 bytes a task | Real tasks |
| G65 | Security fixes that need the path around the cooldown, and the price of one review | Differences up to 60,000 characters are reviewed | Guess. 4 of 20 real fixes were larger | The first real security fixes that need it |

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
| G106 | How local models do in each role, against a remote model of the same tier | Unknown. Allowed at the start only where a script or a gate judges the result | No value. [Two builds](evidence/README.md#two-builds-with-a-local-model) show where one model did well, without a comparison | P28 |
| G107 | Calls at once to one local model, and the cells that still fit beside it | Unknown. Start with one call at a time | Guess | P28, with P7 |
| G108 | A local server’s token count agrees with a recount | Within 2% | Guess | P28 |
| G110 | Price of a change to plan with, before a factory has its own | $1, against $0.11 measured for small changes without a review | Guess | The first ten merged changes |
| G49 | Reminder cadence for a waiting request (4 hours, then daily) | Not measured; a policy value, tested on the injected clock | Guess | The first months with real operators |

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
