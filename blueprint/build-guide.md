# Build guide

This guide takes you from nothing to an L1 factory that merges a small change without help. L1 means that the factory runs on the operators’ own machines and shares its setup and state through git. It has three parts: decide, build the components, set up the machine. Each step ends with a check, and the next step waits until the check passes.

**Nobody has followed this guide from start to end yet.** The components were built and tested one by one as [prototypes](evidence/README.md). The guide is the shortest path the design supports, not a report of a factory that exists. If a step does not work as written, the blueprint is wrong: note it, and correct the chapter.

**Who does what.** Agents may write any of the code. Until your own factory works, review that code yourself, and test each control by attacking it. A person does every setup step, because each one is in a Red Zone, which means that only a person may confirm it.

## Before you start

You need:

- a machine for each operator with an operating system that can run disposable cells. The prototypes ran on macOS, and Linux is not covered by this version;
- a git host and one model provider, each with an account you can put a spending cap on;
- a small product with tests to practise on, never your most important one.

Read chapters [1](design/01-architecture.md) and [2](design/02-threat-model.md) in full. Read each other chapter when its step comes.

Then accept two things in writing, because the design cannot remove them yet:

1. The [ten attack paths without a working control](guesses.md#attacks-with-no-working-control). Do not give the factory code or data for which these risks are too high.
2. This rule: **no coding agent runs outside a cell in the account that holds the factory’s keys.** That includes the agent you use to build the factory, once the keys exist.

## Part 1: decide

| # | Decide | Read | Done when |
| --- | --- | --- | --- |
| 1.1 | Which product comes first, and how sensitive it is | [2](design/02-threat-model.md) | Each folder of its repository has a data class |
| 1.2 | The git host and plan | [3](design/03-setup-and-agent-contract.md), [prices](evidence/platform-costs.md) | You know how the host can keep each record apart. Setup step 1 tests it |
| 1.3 | Separate repositories or branches for the factory’s records | [3](design/03-setup-and-agent-contract.md) | The layout answers requirements SR1 to SR8. The eval set is a private repository of its own in every case |
| 1.4 | The sandbox runtime | [3](design/03-setup-and-agent-contract.md), [11](design/11-evaluation-procedure.md) | It offers the six capabilities in chapter 3. Prefer a runtime that gives each cell its own kernel |
| 1.5 | The first coding agent and the model for each tier | [8](design/08-cost-model.md), [11](design/11-evaluation-procedure.md) | Its traffic can go through your gateway, and it runs without a person |
| 1.6 | Budgets: per month, per spec, for intake and for tests | [8](design/08-cost-model.md) | The numbers are written down, with a cap at the provider above them |

Choose tools with the [evaluation procedure](design/11-evaluation-procedure.md), and write a decision record for each. For a first factory, the light tier is enough for everything except the sandbox runtime, the git host and the coding agent.

## Part 2: build the components

Build in this order. Containment comes first because everything after it runs untrusted code, and each component is attacked before the next one relies on it.

| # | Component | Read | Done when |
| --- | --- | --- | --- |
| 2.1 | **Evidence ledger and run manifests.** An append-only record that everything else writes to | [1](design/01-architecture.md), [11](design/11-evaluation-procedure.md) | A changed entry is noticed. A record from uncommitted code is refused |
| 2.2 | **Cells, model gateway, resource broker, host firewall rule** | [3](design/03-setup-and-agent-contract.md), [6](design/06-remote-resources.md) | A hostile script inside a cell tries every way out and fails, and each try is logged. It fails too with the guard inside the cell switched off. An honest call succeeds |
| 2.3 | **Budget meter** at the gateway | [8](design/08-cost-model.md) | Your count of tokens is within 2% of the provider’s, including a call cut off by a kill |
| 2.4 | **Gate core:** admission, static checks, tests, merge function, signed merge | [5](design/05-gates-and-learning.md) | Each scripted attack is stopped by the gate named for it, and an honest change merges |
| 2.5 | **Integrity of test results:** fresh world per test process, tripwires, mutation testing | [5](design/05-gates-and-learning.md) | Forged results are caught. A set of right changes passes. Count both, because this part refused much right work in P2 |
| 2.6 | **Confirmation flow:** request, difference in meaning, presence signature, verifier | [5](design/05-gates-and-learning.md) | An old, edited, expired or wrongly signed request is refused |
| 2.7 | **Scheduler and shared state:** claims, budget holds, parking, pause, inbox | [1](design/01-architecture.md), [8](design/08-cost-model.md) | Two schedulers race for one task and one wins. A crash at any moment leaves a correct state |
| 2.8 | **Check of new merges at each fetch** | [3](design/03-setup-and-agent-contract.md) | A merge made under an unconfirmed release sets the pause |
| 2.9 | **Package path:** mirror, name and age rules, lock check at the gate | [6](design/06-remote-resources.md) | A package with an install script and an unknown name are refused, and a normal one installs |
| 2.10 | **Intake:** schemas, form check, the ten questions, signing page, plans from fixed patterns | [4](design/04-intake-and-planning.md) | A broken spec is refused with a list of what is missing. A spec with an unanswered proposed clause cannot be signed. A signed one becomes tasks |
| 2.11 | **Reviewer agent session** for changes to protected tests, and for builds from risk level R1 up | [5](design/05-gates-and-learning.md) | No verdict (crash, timeout, refusal or broken form) blocks the merge. Code in its cell cannot reach the gateway or give a verdict. The calibration set passes the product’s limits. Record every verdict |
| 2.12 | **Test configuration:** the same release with outside connections swapped | [10](design/10-testing-the-factory.md) | One command runs all attacks and all honest changes. It refuses to start if any repository is a real one |

**What can wait.** The factory can merge its first change without these. Add them in the order your work asks for them.

| Later | Until then | Read |
| --- | --- | --- |
| Spec chat and critic agent | Answer the ten questions, write the spec by hand and have a second person read it | [4](design/04-intake-and-planning.md) |
| Independent reader agents | Keep specs at size S and risk level R1 or lower | [4](design/04-intake-and-planning.md) |
| Planner agent | Use only work that fits a fixed pattern | [4](design/04-intake-and-planning.md) |
| Web and documentation pipeline | Agents work without the web. They get packages only | [6](design/06-remote-resources.md) |
| Capability check | Keep the first product low in risk. Read the changed lines yourself now and then | [5](design/05-gates-and-learning.md) |
| Inspection at the gateway | Containment holds without it | [7](design/07-egress-gateway.md) |
| Operations kit and delivery | A person ships | [9](design/09-operations-kit.md) |
| Release build cell without keys | Do not sign releases from the factory | [2](design/02-threat-model.md) |
| Golden tasks | Keep every try from the first day. They become the honest work corpus | [10](design/10-testing-the-factory.md) |
| Learning loop | Change the factory by hand, through a confirmed release | [5](design/05-gates-and-learning.md) |

Adversary agents, held-out tests and a second reviewer agent belong to the high risk levels. So do not send work of level R2 or R3 through the factory before they exist.

## Part 3: set up the factory

These thirteen steps create the real factory from the components. Each ends with a check that must pass before the next begins.

| # | Step | Passed when |
| --- | --- | --- |
| 1 | Try the git host and plan with scratch repositories | The separation test passes on that plan, in the chosen layout, with the credentials the factory will use |
| 2 | Create the places for the eight records, with their protections and a spending cap for workflows | SR2, SR3, SR7 and SR8 are each tried and hold. An unsigned push to the product branch is refused. The other four need the factory’s own checks and come in step 7 |
| 3 | Install the sandbox runtime | A cell starts, stops from outside, and its image builds to the same digest twice |
| 4 | Install the host firewall rule | A scan from a test cell reaches the factory’s ports and nothing else |
| 5 | Create two presence keys, then the machine’s keys | A test signature needs a touch, and a signature by a plain key is refused |
| 6 | Start the confirmation state with the first release and the operator list | The first commit’s hash is on paper, and a fresh copy verifies from it |
| 7 | Install the release from that state | The installed copy hashes to the release in force. Its read of the host’s rules matches the signed list. SR1, SR4, SR5 and SR6 are each tried and hold |
| 8 | Run the factory’s own tests with scripted agents | Every hostile attempt is stopped by the control named for it |
| 9 | Add model keys, each with a cap at the provider | One honest call is metered to the token the provider reports |
| 10 | Admit the first coding agent | All 13 tests of the conformance kit pass on this runtime |
| 11 | Turn on the routines | A run by hand writes one note, and a factory reads it |
| 12 | Send one small spec through | It is signed, built, gated and merged |
| 13 | Add the second operator | A claim race has one winner, and a request signed on one machine applies on the other |

- **Step 5 has a limit.** A plain key that is on the operator list makes a signature that looks the same. So check how each key was made before you list it, because the signature alone does not prove a touch.
- **Step 6 deserves the most care.** Nothing vouches for the first release except you. Start from a clean checkout at a commit you have reviewed.
- **Step 8 comes before any real agent runs.** It took about 17 minutes in P20.
- **An account of its own for the factory** becomes a step before step 3 if prototype P23 passes. Its check is that your normal account cannot read the factory’s keys or state.
- **After a restart, repeat step 4.** The firewall rule does not survive one.

Expect half a day for the first operator and an hour for the second (guess G92).

## The first weeks

1. **Send small work only,** at risk levels R0 and R1. All prices and success rates in this blueprint come from changes of a few files.
2. **Look at every refused change.** Decide whether it was right. A rule that refuses right work goes back to reporting only, unless it closes a known attack.
3. **Read a sample of merged changes.** You look for behaviour that no clause asked for, and for tests that expect the wrong thing. No gate looks for either yet.
4. **Replace guesses with your own numbers.** Start with the cost per merged change, the share of right work refused, and the budget for one try. Add each with its conditions, as in the [measurements](evidence/measurements.md).
5. **Practise the bad day.** Roll a machine back, set and clear the pause, and withdraw a release.
6. **Then widen,** one thing at a time: larger specs, a second product, then a higher risk level.

## When not to go on

Stop and fix the factory if an attack gets through in step 8, if a cell reaches anything beyond the factory’s ports, or if a merge appears that no gate run explains. Set the pause first.
