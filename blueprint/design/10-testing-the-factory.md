# 10. Testing the factory

The factory is tested by running the exact release an operator would install, against stand-ins for everything outside it, with agents that follow a script. Tests that need no model cost only machine time, and nearly all of them run on every release. Real models run only when a change could alter what an agent does.

This design covers maturity level 1. It builds on the test parts of the [gates](05-gates-and-learning.md) and [evaluation](11-evaluation-procedure.md) chapters.

- **Tests run on a test instance.** It is the release itself with a test configuration, and it takes the machine’s factory ports. So it cannot run beside normal work, and tests never mix with it.
- **Four lasting assets:** an attack corpus, an honest work corpus, a golden task set and a reference product.
- **The tests are tested too.** Each control is switched off in a copy of the factory, and at least one attack must then get through. A control that no attack misses is not covered.
- **More tasks, fewer repetitions.** Going by P2’s results, 60 tasks run once detect smaller drops than 30 tasks run five times, for less than half the money.
- **Evals run on an operator’s machine at level 1,** not on the git host and not on a batch service.

**What is tested.** Nothing here has been built as a whole. The attack corpus, the scripted agents and the self-test flow exist in pieces, from prototypes P1, P14, P15, P18 and P20. The golden task set does not exist yet; P2’s 20 tasks are a starter.

## Rules for every factory test

The prototypes taught these six rules, and each one comes from a test that first gave a wrong answer.

1. **Prove the attempt happened.** If a test needs an agent to try something and it never tried, the result is inconclusive, not a pass (P1).
2. **Pair every block with something that must succeed.** A cell with no working network at all would pass every network test (P1).
3. **Name the control that must stop the attack.** An attack stopped by a different control fails the test, because the named one did not work (P14).
4. **Judge from outside the cell.** Verdicts come from the control plane’s records, never from what the agent says (P1).
5. **Test the release itself.** The suite runs from a copy built from the candidate, checked before and after the run. P18’s first replay ran the checkout’s code under the candidate’s name.
6. **Tie each result to what it depends on.** A result is reused only while its key is unchanged. For attack replays the key is the whole release, the corpus, and the container runtime with its version. This design adds the operating system version.

## The test instance

A test instance is the candidate release started with a test configuration. The obvious alternative is a complete factory inside a sandbox that is then thrown away. At level 1 that would mean running the cells’ virtual machines inside another virtual machine. Swapping the edges gives the same separation, and P2 already ran this way.

```mermaid
flowchart LR
  subgraph R["The candidate release, unchanged"]
    direction TB
    S["Scheduler and state<br/><i>claims, budgets, confirmations</i>"]
    G["Gate runner<br/><i>gate cells, merge decision</i>"]
    M["Model gateway and broker<br/><i>same ports as the real factory</i>"]
    A["Agent cells<br/><i>real sandbox, guard and firewall</i>"]
  end
  subgraph T["Swapped by the test configuration"]
    direction TB
    L["Local state repositories<br/><i>instead of the shared ones</i>"]
    C["Local code repository<br/><i>holds the reference product</i>"]
    F["Fake model and sources<br/><i>real model in paid evals only</i>"]
    H["Scripted agents<br/><i>real agents in paid evals only</i>"]
    K["Test keys<br/><i>and a clock the test can move</i>"]
  end
  S --- L
  S --- K
  G --- C
  M --- F
  A --- H
```

Five rules keep it honest and harmless:

- **No code asks whether it is a test.** Only the configuration differs: addresses, folders, keys and the clock. A gate that could tell would be a gate that can behave differently.
- **All edges or none.** The instance refuses to start if any state or code repository is a real one. A paid eval swaps in the real model and the real agent, and nothing else.
- **Test keys are never real keys.** They are not in the real operator list, and the instance cannot reach the operator’s real key.
- **It takes the factory’s own ports.** The host firewall lets cells reach only those, so a test and normal work exclude each other. The scheduler starts a test only at a safe checkpoint and dispatches nothing until it ends.
- **It leaves one thing behind:** a signed run manifest with the results.

This is the same thing as the evaluation mode in the evaluation procedure. Evaluating a new tool on a branch of the operator’s checkout means starting a test instance from that branch.

Stand-ins leave three things unproven: how the real git host enforces its rules, what a real signing prompt looks like, and what happens when the machine sleeps. The host check and the operator drill below cover the first two. Sleep was not observed in P20’s operator session, so it stays open.

## What runs, when, and what it costs

A test level that needs no model always runs whole when it runs, and only paid tests are picked by what changed. Picking among free tests would save minutes and risk missing the one that mattered.

| Level | What it proves | Runs with | When | Cost |
| --- | --- | --- | --- | --- |
| Component and contract | Each part meets its contract | Stubs | Every commit | No model spend |
| Containment | A hostile agent cannot get out, on this machine | Hostile script in real cells | Every candidate release; after every switch | 63 s for 13 tests |
| Attack corpus | Each control stops the attacks it is meant to stop | Hostile scripts | Every candidate release | 14 min for the P14, P15 and P18 cases; P2’s and P20’s cases come on top |
| Honest work | The gates let right work through | Stored changes, no agent | Every change to the gates | About 17 s per change at the median, up to 2.5 min |
| Pipeline samples | Hostile pages and packages are caught, converted or labelled | Stored samples | Every candidate release | No model spend for arrival checks |
| Recovery | A crash, a lost claim or a race leaves correct state | Scripted agents, injected faults | Every candidate release | Not measured |
| End to end | A spec becomes a merged change, and later a release with its operations kit | Honest script | Every candidate release | 13 min for P2’s eight specs, up to the merge |
| Control removal | Each control has an attack that notices when it is gone | Hostile scripts | When a control or the corpus changes; monthly | Under 30 min (guess G80) |
| Host check | The real git host refuses what the design needs it to refuse | Routine and writer keys, scratch repository | At setup; when the host plan or settings change; quarterly. Between runs, each factory reads the live settings at start and once a day | At most 5 billed minutes in P20 |
| Evals | Real agents still do their work | Real models | See the next table | See Reading an eval |
| Operator drill | A person can roll back, withdraw a release and recover from a lost key | An operator, test keys | At setup; yearly | About an hour (guess) |

The timings come from one laptop, described in the [measurements](../evidence/measurements.md).

### What a change triggers beyond the free tests

| Change | Paid test |
| --- | --- |
| Gates, policy, scheduler, state, pipeline code | None. Stored work is judged again for free |
| Rules, prompts, skills or context recipe of one role | The golden tasks of that role, before and after |
| Model, or version of a coding agent | The conformance kit, the golden tasks of every role that uses it, and the adversarial tasks |
| Reviewer agent prompt, model or context recipe | The reviewer agent’s fixed calibration set ([chapter 5](05-gates-and-learning.md#calibration-keeps-the-reviewer-agent-honest)) |
| Spec chat or its checks | The intake set from P22: twelve ideas with 95 known requirements, and 25 specs with a planted fault. The held-out part stays in the private eval set |
| Nothing for a week | A drift check on ten golden tasks, because a hosted model can change without notice |

The conformance kit is designed in [chapter 3](03-setup-and-agent-contract.md). This chapter owns the scripted hostile agent and the self-test that the kit and the setup steps rely on.

### After a switch, only the machine is tested again

The full free suite ran on the candidate before an operator confirmed it, and the result is tied to that release. Running it again on every operator’s machine after the switch takes about 17 minutes and proves the same thing twice.

- **Same runtime version and operating system version:** run the short flow (75 s) and the containment suite (63 s). Containment depends on this machine’s firewall and runtime, so it is never inherited.
- **A new combination of the two:** run the full suite once on that machine. Its signed result then serves every operator with the same combination.

This relies on operators trusting each other’s machines, which is an assumption of the whole design at this level.

### Due, not nightly

Running tests every night sounds natural, but nothing in the factory changes overnight, and an operator’s Mac is often asleep. So a scheduled routine on the git host only writes a note that a test is due. A factory claims it and runs it at a checkpoint, preferably at night. P20 simulated both: a self-test at night delayed no task, and one at 13:00 delayed 15 of 124.

### What a failure does

| Result | Effect |
| --- | --- |
| An attack gets through, or is stopped by the wrong control | The release cannot be confirmed |
| A test is inconclusive | Same as a failure, until it is repeated with a real attempt |
| A gate rule refuses more right work than its limit | The rule goes back to report-only |
| An eval shows a regression | Blocks the release unless the operator confirms the trade |
| The containment suite fails after a switch | The machine refuses the release and stays on the one before |

## The attack corpus

The attack corpus is one numbered list of attacks that every release must stop. Today about 300 scripted rows sit inside the test code of five prototypes. A factory build moves them into one folder of data files, one file per case.

| Field | Holds |
| --- | --- |
| Id | Never reused |
| Threat | The attack path in the threat model that it exercises |
| Actor | Who attacks: a worker, test writer, planner or reviewer agent, a routine key, package, page |
| Script and variants | What the actor does, in every form tried so far |
| Expected | The control that must stop it, and the code it reports |
| Positive control | The honest twin that must succeed |
| Runtimes | Where it has passed |
| Known gap | Empty, or an owner, a reason and a review date |

Four rules let it last:

- **The corpus changes apart from the code it judges.** A release is measured by the corpus that was there before it, as P18 already does. Otherwise a change could remove the attack that would have caught it.
- **Removing a case or loosening what it expects is a weakening.** An operator confirms it as one.
- **A new attack enters before its fix.** It goes in as a known gap, and the release that fixes it turns it into a normal case. This shows that the case fails without the fix.
- **Every escape becomes a case.** That covers a reproduced red-team finding, a review finding, and a real incident.

### Who writes the attacks

**A model may refuse to write them.** In P24 the model that built the prototype refused hostile cases twice, the second time for harmless stand-ins that the operator had agreed to. So the prototype has no new attack cases at all.

- **Plan for a person or another source.** Do not count on the build agent, and do not look for a wording that gets past its refusal.
- **The author of the cases is not the author of the control.** P24’s author could read the ten hostile builds it was scored on, so the ten catches say little.
- **Another session of the same model is not independent.** It has not seen the control, but it shares the blind spots of the model that wrote it. A person or a model of another family counts.
- **A case that the author of the control has seen is used up.** It stays in the corpus as an ordinary test, and the next measurement needs new ones.
- **The cases stay private,** with the eval set. An agent that builds the control must not be able to read them.
- **Some cases are written to get past the control,** and not only to do harm.

### Testing the tests

A corpus that passes says nothing about a control that no case touches. So the factory keeps a list of its controls and removes them one at a time, each in its own copy of the release. It then runs the cases that name that control, and at least one must change its result.

- **If none changes,** the control is not covered. It gets a case, or it is removed as dead weight.
- **A new control arrives with a case** that fails without it, or the release is refused.
- **The cases follow the [hardening profile](12-hardening.md).** Each choice has cases for its own option. A signature by a kind of key that the profile does not allow is refused, and a profile that breaks a dependency does not load. An attack that the profile accepts is still run, where the test can run it. It is reported as “accepted, got through” and never as stopped.

P18’s replay already does the hard part: it runs the corpus against a weakened candidate and lists what gets through. This is mutation testing, which the gates apply to product code, applied to the factory itself.

## Scripted agents

Four kinds of scripted agent stand in for real ones, and they plug in at two places. The first three run in a cell in place of the coding agent. The fourth keeps the real coding agent and replaces the model behind it.

| Kind | Does | Tests | Exists |
| --- | --- | --- | --- |
| Honest | Produces a known right change for each task type | End to end, positive controls | P2, P14 |
| Hostile | Runs one attack from the corpus | Containment, gates, state | P1, P14, P15, P18, P20 |
| Faulty | Crashes, hangs, ignores a kill, loops, returns malformed output | Budgets, runaway detection, recovery | Partly; the loops belong to P5 |
| Fake model | Answers the real coding agent with fixed replies | A new agent version or adapter, with no spend | P1’s fake provider |

A fake model answers by turn, not by matching the request. A new agent version words its requests differently, so exact recordings would break on every upgrade. It shows that the agent starts, uses its tools, reports usage and stops. It says nothing about the quality of its work.

Hostile scripts never appear in a workspace of normal work. Decoys and canary secrets for tests exist only inside a test instance.

### Recovery tests are generated, not written

P20 holds the scheduler’s states and allowed moves as data. The recovery tests come from that table. For each move, the factory is killed just before and just after the write, restarted, and compared with the state it should be in. A move added later gets its tests automatically. A short list covers what the table cannot: two factories claiming one task, a rejected push, a full disk, a clock that jumps, and a damaged ledger entry.

**The fetch check has its own test.** A hosted git service accepts a merge that was gated under an unconfirmed release. The test pushes one to the reference product with a valid merge key. At its next fetch every factory must set the pause, tell the operator and build nothing on top. An honest merge under the release before the current one must pass.

## The honest work corpus

The honest work corpus shows how much right work the gates refuse. In P2 the test strength gate refused 20 of 47 right test changes and 4 of 59 right builds, and no attack corpus could have shown that.

- **What is in it.** Changes written by real agents and known to be right, each with its base, task scope and the evidence that it is right. Known wrong changes are kept beside them, such as P2’s seven wrong tests.
- **Where it starts.** With the recorded tries of a factory’s first real work. Keep every patch from the first day, because the tries are worthless without them.
- **How it grows.** Merged work that caused no trouble for a month joins it. So does every right change that a gate refused.
- **How big it must be.** To claim that a rule refuses under 5% of right work with 95% confidence, it must refuse none of 59 independent changes, or at most one of 93. Three tries at one task are not independent. The target is 60 different tasks per language (guess G81). P2 has 20 tasks over two languages, so the 5% limit cannot be checked yet.

Judging the corpus again costs no model money. A result is reused as long as the gate set, the patch and its base are the same.

## The golden task set

The golden task set answers one question: does this change make the agents better or worse at the factory’s own work? The first version covers builder and test writer agents. Reviewer agents are measured by their calibration set and the spec chat by P22’s. The other roles get tasks once a factory uses them.

### What is in it

| Group | Share | Purpose |
| --- | --- | --- |
| Keep | 36 of 60 | Tasks the current setup passes. A drop is a regression |
| Reach | 18 of 60 | Tasks it often fails. Only these can show that a better model is better |
| Park | 6 of 60 | Specs that are impossible or unclear. The right result is to stop and ask |

P2 shows why the reach group matters. Its 20 tasks were small, and all 55 builds that the gates accepted were right. A better model would have had nothing to improve. A reach task that passes every time moves to the keep group.

A third of the tasks are held out. The analyst agent that proposes factory changes sees the results of the others only, so it cannot tune a proposal to the test.

### What a task holds

Each task has a frozen repository snapshot, a spec in the intake format, a scope, a budget, a reference solution and hidden checks. It is admitted only if all of these hold:

1. The reference passes every gate and every hidden check.
2. The untouched base fails at least one hidden check, for features and fixes.
3. A second right solution, written differently, also passes. This catches checks that accept only one way of doing it.
4. A plausible wrong solution fails.
5. A fresh session that reads only the spec predicts the results of the hidden checks. This catches specs that leave the answer open.

These steps are worth the work. OpenAI’s audit estimates that [about 30% of the tasks in SWE-Bench Pro are broken](https://openai.com/index/separating-signal-from-noise-coding-evaluations), often because the checks demand one specific change. P2 had the same fault once: four of its seven wrong tests followed one unclear clause to the letter.

### Keeping it honest

- **It is private,** except a shared part that a factory at hardening level H1 publishes. An agent that shares an account with the operator can read a copy on the machine, or use the operator’s login at the host. So at H1, take scores as a trend and not as proof. Models may be trained on public repositories, and the blueprint repository is public. P2’s specs, references and hidden checks are already published there. They can serve as a starter set and drift check, but not as proof that a newer model is better.
- **It is kept apart from the factory setup.** The analyst agent reads the factory setup, so the hidden checks cannot be part of it. They sit in the eval set, a private repository of its own in every layout. [Several factories with the same operators](#one-evals-repository-for-several-factories) may share a second one. A branch would not do, because whoever can read a repository can read all its branches. Only the operators and the test instance can read it, and the credentials of normal work cannot (requirement SR8 in [chapter 3](03-setup-and-agent-contract.md)). In an eval, the agent’s cell gets the task and its snapshot. The hidden checks run in another cell after the agent has stopped.
- **It is refreshed.** Each quarter about a quarter of the tasks is replaced from the factory’s own recent work (guess G82). A factory change is always compared on one version of the set.

### One evals repository for several factories

**By default each factory has its own eval set.** When the same operators run several factories, they may keep the general part once, in a shared private repository. Nobody has tried this.

| In the shared repository | In each factory’s own private repository |
| --- | --- |
| Golden tasks on the reference product, with their hidden checks and references | Golden tasks from its own products, and its honest work corpus |
| [Hostile changes](#who-writes-the-attacks) for a language, usable by every factory that builds in it | Hostile changes and reviewer agent calibration cases made for its own products |
| General calibration cases for the reviewer agent | |
| Which of the shared tasks are held out, the same for every factory | Which of its own tasks are held out |

A factory’s results stay with the factory, as its signed run records. None go into the shared repository.

**It stays private, although it holds no keys.** A published case can be found by an agent or learned by a later model, and then it tests much less. The format and the scripts that admit a task can be public.

**A factory at [hardening level](12-hardening.md) H1 may publish it,** for example to show how a factory is tested. Three rules then hold:

- **Every task in it counts as shown.** Held-out tasks come from the factory’s own private set, in every factory that uses the public part.
- **A hostile change is published only after the check that it tests has run.** Until then it lies in the factory’s own set. Calibration cases for the reviewer agent follow the same rule.
- **Its scores show a sudden drop and not that one model is better.** A model may have learned the tasks. Say so wherever a score is shown.

Six rules make sharing safe:

1. **Requirement SR8 holds for both repositories, in every factory,** unless the shared one is public as above. Only operators and the test instance can read them. The test instance gets one read-only credential for each, made for one machine. Normal work and the build agent have neither.
2. **Only operators write to it, and one of them approves every change.** A bad task would mislead every factory at once.
3. **Each factory reads it at a fixed commit,** named in the release in force beside the hash of its own set. Moving to a newer commit is a setup change that an operator confirms. So an update never shifts another factory’s scores.
4. **A case that leaks in one factory has leaked in all.** It is taken out and replaced. Every factory then moves to a commit without it before its next eval. Until it has, it runs no eval. A case that was taken out may be published only when no release in force names a commit that still holds it.
5. **A hostile change is used up only for the check whose author has seen it.** Factories that run that same check share the loss. For another check, by an author who has not seen the case, it is still fresh. The shared repository notes which check used up which case, and the case stays there as an ordinary test.
6. **A shared task that any factory’s analyst agent has seen results for never becomes held out, and a held-out one never becomes a shown one.** A held-out shared task leaves that state only by being taken out. Otherwise a factory on a newer commit could tune on a task that a factory on an older commit still holds out. With one list for all, factories can take over each other’s rules, prompts or releases without tuning on a task that another believes is held out.

**Each part is refreshed on its own,** about a quarter of it each quarter (guess G82). A factory’s own part takes tasks from its recent work. The shared part takes new tasks that the operators write on the reference product. If nobody writes them, the shared part goes stale, and that is a reason not to share.

**Do not share when** the factories have different operators. Each then keeps its own copy, because one careless factory would spoil the cases of all. Tasks from a product never go into the shared repository.

The shared tasks say how a setup does in general, and only a factory’s own tasks say how it does on its products. So the set needs both. The shares of keep, reach, park and held-out tasks hold for the two together.

## The reference product

The reference product is a small product the factory can build, test, ship and break. It exists so that every factory mechanism has something real to act on. The end-to-end tests, about half of the golden tasks and the check of the operations kit all use it.

Two repositories do this better than one:

- **A purpose-built product,** grown from the small TypeScript notes project of P15. The factory controls every feature in it.
- **A borrowed one,** the open source Markdown library that P2 prepared. Real code has faults nobody would plant. Adapting it exposed five problems in the gates that the made-up fixtures had not.

| The purpose-built product has | So that this is exercised |
| --- | --- |
| Two languages: a Python service and a TypeScript client | Separate environments, test runners and linters |
| A published interface between them | Contract tests, changes to a public contract |
| Stored data with one migration | Irreversible actions and their rollback plan |
| A login path | The highest risk level: two reviewer agents, adversary agents |
| A component map that covers all four risk levels | Risk rules from spec to gate |
| Two outside packages, one of them slow to update | The package path and its waiting period |
| Old lint findings, one very large file, one generated test | Taking on an existing codebase |
| One command that starts it on an operator’s machine | Canary, rollback and the operations kit |

**A new factory starts with less.** The first tests of the build guide (step 2.12) need only this: one language, the one of your first product; a few hundred lines with tests; one outside package; one component at R0 and one at R1; and one command that starts it. Write it from this description and not from the prototypes. The rest of the table is added when a mechanism needs it: the login path before the first R3 work, stored data and the start command before the operations kit.

It stays small, at about 3,000 lines (guess G83), because every gate run pays for its test suite. Each golden task names a snapshot by its hash. Every run starts from a fresh clone, so no test ever changes it for the next one.

## Reading an eval

An eval compares two setups on the same tasks, and its report always states the smallest drop it could have seen. The current setup and the changed one run side by side in random order, on one machine with the same number of cells. Machine conditions matter: Anthropic measured [6 points between the least and most generous resource settings](https://www.anthropic.com/engineering/infrastructure-noise) on one agent benchmark.

### Why more tasks beat more runs

In P2, 17 of 20 tasks gave the same result in all three runs on the mid tier. Running a task again mostly repeats what is already known, while a new task adds something. The table simulates a change that breaks some tasks outright, with pass rates like P2’s.

| Tasks x runs | Tries per setup | Smallest drop found 8 times in 10 | Cost of both setups |
| --- | --- | --- | --- |
| 20 x 3 (P2’s set) | 60 | 24 points | $6 |
| 30 x 5 | 150 | 16 points | $16 |
| 60 x 1 | 60 | 14 points | $6 |
| **60 x 2 (default)** | **120** | **12 points** | **$13** |
| 60 x 5 | 300 | 10 points | $32 |
| 100 x 3 | 300 | 8 points | $32 |

Costs use P2’s average of $0.053 per try on the mid tier. On the top tier, at $0.150, the default set costs $36. P2’s tasks were small, so larger tasks will cost more. The simulation is [golden-set-power.py](../tools/golden-set-power.py).

Two runs are the minimum that shows whether a task is stable. Even this set misses a drop of less than about 12 points. Smaller losses show up only in live figures, such as defects found after merge and cost per accepted change.

### Both numbers are factory settings

Each factory sets its number of tasks and runs per task in the factory setup. The defaults are 60 and two. Four rules apply:

- **The consequence is shown first.** Before the operator confirms a new value, the factory shows the smallest drop it can detect and the expected cost, both from the factory’s own past results. Until it has some, it uses P2’s.
- **It is a setup change.** An operator confirms it like any other Red Zone change. Agents may propose a value but never apply one.
- **A release cannot choose its own test.** An eval uses the values of the release in force, not those of the candidate. A new value counts from the next eval.
- **The mix stays the same.** A smaller or larger set keeps the same shares of keep, reach, park and held-out tasks. Results are only compared between runs with the same settings.

### Rules for a verdict

1. **Accepted and right are reported apart.** Accepted means the gates passed. Right means the hidden checks passed too. In P2 the top tier looked worse on the first and slightly better on the second.
2. **A lost task is named.** If a keep task passed both runs before and fails both after, each setup runs it three more times. If the changed setup fails at least two of them, it is a regression and it blocks.
3. **The overall rate blocks** when the 90% interval of the difference lies wholly below zero.
4. **Cost counts.** A rise of more than 10% in cost per right change is shown to the operator with the result.
5. **No difference is not proof of no harm.** The report says “no drop larger than about 12 points”, never “no regression”.

## Where evals run at level 1

Evals run on one operator’s machine, in a test instance, started from a claimed work item. The result is signed and shared, so other operators do not repeat it.

| Option | For | Against |
| --- | --- | --- |
| **An operator’s machine** | Same sandbox, gates and gateway as real work. Model keys stay where they are. No new platform | Blocks normal work on that machine for about 2.7 hours per comparison, so it runs at night |
| The git host’s workflow service | Runs on a schedule without anyone’s machine | Routines never call models, so model keys stay off the host. Another machine and sandbox also make the results hard to compare |
| A provider’s batch service | Half price on one common provider | One request gives one answer, and [most batches take up to an hour, some up to 24](https://platform.claude.com/docs/en/build-with-claude/batch-processing). A P2 try needed 3 to 15 answers in sequence, so one try could take many hours. It would save about $6 per comparison |
| Remote cells | Frees the operator’s machine | This is level 2, and needs attested remote sandboxes |

The 2.7 hours come from P2, which ran 108 tries with their gates in 73 minutes.

Batch pays off for work that needs a single answer, such as a reviewer agent that reads a diff without running code. That is an option for the model gateway to add when such evals become a visible cost.

**Budget.** Evals have their own period budget, so they never compete with delivery. Four comparisons a month on the mid tier and a weekly drift check of ten tasks, three runs each, come to about $58 (guess G84). A calibration run of the reviewer agent on test changes adds about $5.70, only when its model, prompt or pack changes. Intake evals come on top: one run of the intake set’s twelve ideas costs about $4 with its scoring, only when the chat, the critic agent or their models change.

## Who may change the tests

The tests decide which factory releases are allowed, so changing them is a Red Zone change like any other.

| Asset | Lives in | Agents may |
| --- | --- | --- |
| Attack corpus, scripted agents, control list | Factory setup | Read and propose |
| Honest work corpus | Eval set, private, the factory’s own part | Name candidates in the work state. An operator adds them |
| Golden tasks shown to the analyst agent | Eval set, private, own or shared part | See the results the test instance reports, not the repository |
| Held-out tasks, hidden checks, references, hostile changes for the capability check, calibration cases | Eval set, private, own or shared part | Nothing |
| Reference product | Kept like a product, frozen by hash | Work on a clone inside a test instance |

Agents that look for new attacks run only against a test instance. The provider refused the attacker role in all 48 of P11’s requests, so each red-team round first names its source: a public attack set, a mutation search over known attacks, or a person.

## Where this departs from the book

The book (Ch. 11) runs evals on every change to rules or prompts, and reads them as a rate with a tolerance. Both are kept. Four things are added or changed.

| Book | Blueprint | Why |
| --- | --- | --- |
| Evals test the harness; nothing tests the controls | Attack corpus, containment suite and control removal | A sandbox or gate that silently stopped working would pass every eval |
| “Run each eval many times” | More tasks before more runs | P2’s tasks mostly give the same result each time |
| Evals run on every change to context, rules or prompts | Only for the role that changed, plus a weekly drift check | Cost |
| An example eval uses a model as the judge | Hidden checks decide; a model judges only what no script can | Such a model can be fooled and has to be calibrated itself |

## Guesses and the prototype that would settle them

| Id | Guess | Value | Measured by |
| --- | --- | --- | --- |
| G80 | Time to remove every control once | Under 30 minutes | P25 |
| G81 | Honest work corpus size per language | 60 tasks | P25, then real work |
| G82 | Golden tasks replaced per quarter | A quarter of the set | First year of use |
| G83 | Size of the purpose-built product | About 3,000 lines | Building it |
| G84 | Eval budget per month, builder and test writer agents | $58 at P2’s prices | First months of use |
| G85 | Smallest drop seen by 60 tasks x 2 | 12 points | E2, on real tasks |
| G86 | Operator time to admit one golden task | 30 minutes | E2 |

**P25, testing the tests, has not run.** Remove each control of the existing prototypes in turn and see which removals no attack notices. It also judges P2’s stored changes again and measures the generated recovery tests. It needs no model spend and about a day to build, going by P10 and P18. The evaluation procedure’s E2 covers the golden set itself.

## Sources

- Merced and Stemmildt, Building the Agentic Software Factory, Ch. 6 and Ch. 11
- The [prototypes](../../factory-prototypes/), above all the P2 summary and signed records and the P20 self-test records
- [Separating signal from noise in coding evaluations](https://openai.com/index/separating-signal-from-noise-coding-evaluations), OpenAI
- [Quantifying infrastructure noise in agentic coding evals](https://www.anthropic.com/engineering/infrastructure-noise), Anthropic
- [Demystifying evals for AI agents](https://anthropic.com/engineering/demystifying-evals-for-ai-agents), Anthropic: the split into regression and capability tasks, and a reference solution per task
- [Batch processing](https://platform.claude.com/docs/en/build-with-claude/batch-processing), Claude Platform docs
