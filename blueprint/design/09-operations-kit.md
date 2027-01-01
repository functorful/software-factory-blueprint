# 9. Operations kit

The operations kit is everything a person or a program needs to run a release without asking the people or agents who built it. The factory produces and tests one with every release, whoever operates the product.

In this chapter, the **customer** is whoever the software is built for when they are not the factory’s own operators: a client, or another team in the same company. A product built for the operators themselves has no customer, and only the parts about the factory shipping and operating apply.

Five rules carry the design:

- **One kit for both cases.** When the factory operates a product, it works from the same kit a customer would get. That way the kit is used, and its gaps show up at home first.
- **A claim counts once it has been rehearsed.** The factory installs, upgrades, rolls back, restores and breaks the product in a throwaway environment by following the kit. Anything not rehearsed is listed as such.
- **The kit says what can be done. Policy says what may be done without a person.** Agents write parts of the kit, so the kit can never grant a permission.
- **Going back comes before fixing.** The first response to a bad release is a rehearsed rollback by a script. A fix follows as a normal spec.
- **The product must be safe while the factory is asleep.** At L1 the factory runs on laptops, so anything urgent has to run where the product runs.

**What is tested.** Nothing in this chapter has been built or tested. Prototype P26 would measure it, and it is planned for after this version. Numbers marked *(guess)* have an entry in [the list of guesses](../guesses.md).

## Two cases, one release

Shipping and operating are separate duties, and each belongs to either the factory or the customer. The product’s operations profile says which, per environment.

```mermaid
flowchart TB
  M["Merge and build once<br/><i>artifact, bill of materials</i>"] --> K["Update the kit<br/><i>derive by script, write the rest</i>"]
  K --> R["<b>Rehearse it</b><br/><i>install, upgrade, break, recover</i>"]
  R --> S["<b>Signed release</b><br/><i>artifact, kit and rehearsal report</i>"]
  S --> C1
  S --> F1
  subgraph C["Customer case"]
    C1["Customer checks and installs<br/><i>same checks, on their own platform</i>"] --> C2["Customer operates<br/><i>the factory has no access</i>"]
  end
  subgraph F["Factory case"]
    F1["Delivery controller ships<br/><i>staged by traffic, rolls back alone</i>"] --> F2["Factory operates<br/><i>only actions named in the kit</i>"]
  end
  C2 -->|bug reports| D["Draft spec at intake"]
  F2 -->|incident records| D
```

The two cases differ only after the signed release. Mixed cases work too: a customer can ship into their own network and let the factory watch, or let the factory ship and run everything else themselves.

### The operations profile

The profile holds what no agent can work out from the code. A person states it in the spec chat for a new product, and it changes only through a signed spec.

| Field | Example | Used for |
| --- | --- | --- |
| Who ships, who operates | Factory ships to test, customer to production | Which steps run after the release |
| Service targets | 99.5% of requests succeed over 30 days | Alerts, rollback limits, release pauses |
| Loss and downtime allowed in a disaster | Lose at most 1 hour of data, be back in 4 hours | Backup schedule, restore rehearsal |
| Expected traffic | 2,000 requests a day | How a release is rolled out |
| Data held and how long | Email addresses, 2 years | Log rules, retention, risk level |
| Platform on offer | Runs containers, has a managed database | Which kit binding to rehearse |
| Person to call | A name and a channel | Alerts that need a person |
| Support period | 5 years | How long shipped versions are watched |

Service targets become ordinary clauses with the `measure` check that the spec schema already has.

## Where this departs from the book

The book (chapter 11) covers shipping and operating in about three pages, always for a factory that runs the product itself. It does not mention handing over to another operator, backup and restore, or testing a rollback before it is needed.

| Area | Book | Blueprint | Why |
| --- | --- | --- | --- |
| Handover | Not covered | A rehearsed kit with every release | Many customers operate what they receive |
| Deployment | “Agent-governed”, watched by monitoring agents | A script decides from thresholds in the kit | A threshold check needs no model, and an agent there would hold production access |
| Canary | 5 to 10% of traffic for every release | Rollout chosen by traffic volume | On a small product, 5% is too little traffic to show anything |
| Rollback | Automatic when a metric passes its limit | Kept, but only between versions whose rollback was rehearsed | A rollback after a data change can do more harm than the fault |
| Incident fix | Operator reviews the patch before production | Operator approves the spec before the work, then gates and rollout decide | A person approves intent, and no person sits in routine cycles |
| Lessons from incidents | Written into decision records that every worker agent loads | Become a fix spec and a new rehearsal case | Logs carry attackers’ text, so they must not reach shared instructions |

The book is right that monitoring should not depend on a person watching, that known faults deserve a rollback before a patch, and that unknown ones go to a person. All three are kept.

### What form the kit takes

| Option | Strength | Weakness | Verdict |
| --- | --- | --- | --- |
| Written guide | Cheap, works anywhere | Cannot be tested, goes stale | Rendered from the kit, never the source |
| Ready-made files for one platform | Works at once on that platform | Ties the customer to it | Shipped as an example, for the platform it was rehearsed on |
| An existing neutral format | Others have built tools for it | Covers a small part (see below) | May be used inside a binding |
| **Neutral contract plus a thin binding per platform** | Testable, and only the binding changes per platform | The factory must maintain a schema | **Chosen** |

Two neutral formats were checked. [Score](https://docs.score.dev/docs/score-specification/score-spec-reference/) describes containers, ports and needed resources, and nothing about backup, alerts, upgrade or rollback. [CNAB](https://github.com/cnabio/cnab-spec/blob/master/101-bundle-json.md) defines install, upgrade and uninstall and lets a bundle declare its own actions, but has no health checks or alerts. The kit borrows CNAB’s idea that each action declares whether it changes anything.

## What is in the kit

The kit is a set of structured files next to the code, and the readable guide is generated from them. A **binding** maps the kit to one platform, for example how “restart” is done there.

| Part | Contents | Made by |
| --- | --- | --- |
| Release record | Artifact hashes, signature, bill of materials, spec hash, versions it can upgrade from and roll back to | Script |
| Platform needs | What the platform must offer, each with a check that proves it is there | Agent, checked in rehearsal |
| Settings | Every setting: type, default, whether it is secret, what changing it affects | Script, from the settings schema in the code |
| Actions | Install, upgrade, roll back, restart, scale, switch a feature off, back up, restore, rotate a secret, export data, remove | Agent |
| Signals | Health checks, metrics, log fields and who controls each field’s content | Script lists them, agent describes them |
| Alerts | Condition, urgency, the runbook it opens | Limits from the service targets, by script |
| Runbooks | Symptom, checks, actions to try, when to stop and call a person | Agent |
| Data | Stores, backup and restore, migration steps, retention | Agent |
| Security notes | What is exposed, required roles, how to report a weakness, support period | Script and agent |
| Rehearsal report | What was tried, how long it took, what was not tried | Script |

Two rules keep it usable. An alert without a runbook is refused. And every time in the guide, such as “restore takes 6 minutes”, comes from a rehearsal, with the data size it was measured on.

### Actions are typed

A runbook lists named actions and never holds free commands. Each action says what it needs, what it may touch, how to tell that it worked, and whether it can be undone.

```
action: roll-back
  changes: running version
  parameter: to_version, one of the release record's rollback versions
  before: target version is still available; no one-way data step since then
  done when: health check passes for 5 minutes on to_version
  time limit: 10 minutes
  undo: upgrade

alert: requests-failing-fast
  when: error budget burns 14.4 times too fast over 1 hour and over 5 minutes
  urgency: now
  first action: roll-back, if a release happened in the last 24 hours
  runbook: requests-failing
```

### Only what the product needs

A command-line tool does not need a pager. The product kind sets which parts are required, so a small product pays for a small kit.

| Kind | Required parts |
| --- | --- |
| Library | Release record, platform needs, security notes, upgrade notes |
| Installed tool or app | The above, plus settings, install, upgrade, roll back and remove |
| Service without its own data | The above, plus signals, alerts, runbooks, restart and scale |
| Service with data | Everything |

**What a product does decides its kind, not how it is installed.** An installed tool counts as a service if it runs on a schedule with nobody watching. It counts as a service with data if losing what it keeps or guards would do harm. A backup tool that runs every night is both, so it needs signals, alerts, runbooks and a restore test.

### Keeping it in step with the code

Most changes do not affect operation, so most changes should not touch the kit. A script compares each change with the kit and looks for a new setting, port, outside service, log field, metric, scheduled job or data migration. If one appears without a kit entry, the change is refused. The planner agent’s fixed patterns then add a kit task, next to the docs task, only when the spec touches one of these.

This check sees only what is declared in code. A new setting read in an unusual way slips past it, and the rehearsal is what should catch that.

## How the kit is verified

The kit is tested by using it. Each level proves something the one before cannot, and the cheap ones run most often. The factory’s own way of doing this is checked on the purpose-built reference product of [chapter 10](10-testing-the-factory.md).

| Level | What happens | What it proves | When |
| --- | --- | --- | --- |
| K0 Form | A script checks the schema, the links between parts, and the kit against the code | Nothing is missing or stale on paper | Every change |
| K1 Install | Install on an empty environment from the kit alone, then run the health check and a few user journeys | The release can start somewhere else | Every release |
| K2 Life cycle | Upgrade from each supported version with data in it, roll back, upgrade again. Back up, destroy, restore, compare the data | Rollback and restore work, and how long they take | Releases that touch data, settings or actions, and at least monthly *(guess)* |
| K3 Faults | Cause each fault an alert watches for. The alert must fire, its runbook must clear it, and health must return | Alerts and runbooks are real | When signals, alerts or runbooks change |
| K4 Blind rehearsal | A fresh agent with only the kit installs the product and clears a fault | The kit is enough for someone who was not there | First release, and when install steps or runbooks change |
| K5 Second platform | K1 and K2 again on a different kind of platform | The kit really is platform-neutral | First release for a customer, and when platform needs change |

Scripts judge every level from the end state: data compared, health measured, versions read back. No agent’s report counts as evidence.

### Rules for rehearsals

- **Each fault test has a control.** The same alert must stay silent in a healthy run, or its firing proves nothing. P1 taught this.
- **Old code meets new data.** Before a rollback version is listed, its own tests run against data the new version has written.
- **The environment is throwaway and closed.** Rehearsals run code that agents wrote, so they get the same sandbox as a gate, with local stand-ins for outside services and no production secrets.
- **Results belong to one release.** They are tied to the hashes of the artifact, the kit and the binding. A change to any of them voids the results it affects.
- **What was not tried is on page one.** Behaviour under real load and real outside services cannot be rehearsed this way, and the report says so.

### Why a blind agent

A reviewer agent that reads the kit can say it looks complete. Only an agent or a person who follows it finds the step that is missing.

The weak point is that a capable agent fills gaps from general knowledge, where a tired person would be stuck. So the blind rehearsal agent may run only actions from the kit, and every time it tries something else, that is recorded as a gap. Its result is a list of gaps for the kit writer agent. A gap blocks the release only when a script confirms that the end state was not reached.

| Alternative | Verdict |
| --- | --- |
| A judge agent reads the kit | Cheaper, and finds unclear text only. Kept as the normal review |
| A person tries it | Best evidence. Asked of the customer at acceptance, not of the operator on every release |
| No test, rely on review | Free, and leaves the first real test to the first real incident |

## When the customer ships or operates

Delivery ends with a signed release the customer can check for themselves. The factory never holds credentials for a customer’s systems.

1. **Check the package.** The customer verifies the signature and hashes with one command.
2. **Check the platform.** The kit’s own checks run against the customer’s platform and list what is missing before anything is installed.
3. **Bind it.** The kit ships with the binding that was rehearsed. If the customer’s platform differs, they adapt it and run the same checks.
4. **Accept it.** The customer installs, runs the user journeys, then rolls back and upgrades once in a test environment. The script writes an acceptance record.
5. **Report back.** Problems arrive through intake. A command in the kit collects a diagnostic bundle without user content, and the customer reads it before sending it.

Everything a customer sends is labelled raw external content, because the factory cannot know what is in it. If the customer agrees to return the acceptance record, it shows the factory which platforms the kit has worked on.

### After the handover

Shipped versions keep needing attention for the whole support period. The factory keeps a register of who received which release. A scheduled routine compares the bill of materials of every supported release with new advisories and writes a note when one matches. That becomes a draft maintenance spec, which an operator approves like any other, and then a new release with its own kit.

**A legal clock may apply.** Since September 11, 2026, the EU Cyber Resilience Act asks manufacturers to [report an actively exploited weakness within 24 hours](https://cms.law/en/int/legal-updates/ready-respond-report-the-cyber-resilience-act-s-reporting-regime-is-here) of learning of it. From December 11, 2027 it also asks for [a bill of materials, security instructions for users and a stated support period](https://bootlin.com/blog/cyber-resilience-act-cra-obligations-for-manufacturers/), normally at least five years. Software used only as a remote service [regularly falls outside it](https://www.orrick.com/en/Insights/2026/09/EU-Cyber-Resilience-Act-New-Guidance-Clarifies-Scope-Reporting). The kit has a place for each of these items. Who counts as the manufacturer when a factory builds for a customer is a legal question to settle in the contract.

## A product that already releases by itself

**Adopting the factory never turns an automatic step back into a manual one.** If the product’s own pipeline tests, releases or deploys today, it goes on doing so, and the factory’s merge starts it like any other push. The factory’s own delivery replaces it later, in one step.

While the old pipeline runs:

- **A merge is a release.** So a change that merges must be safe to ship at once. The limits on what a new factory may change (R0 and R1) do that work.
- **The pipeline is out of reach of agents.** Its files are protected paths that only a person changes. It starts from the main branch only, never from a proposal.
- **Its known weak spots are closed first.** Outside actions are pinned to an exact version, the job token can read only, except in the job that publishes, and no stored secret is used where a short-lived token will do. The build runs in one job, and the right to publish is in another job that never runs the product’s code. This narrows path B10 and does not close it, because the build can still change what gets published.
- **What it does not check is written down.** A pipeline that builds merged code beside its own right to publish has path B10 of the [threat model](02-threat-model.md) open. Nothing in this chapter is rehearsed for its releases, and nothing rolls them back unless it does so itself.

**The factory takes over when its own path does at least as much.** An operator signs that switch, and checks four things before it:

1. Every step that is automatic today is automatic in the new path, for every system the product is built for.
2. A release through the new path was rehearsed, and rolled back once.
3. The old pipeline’s right to publish is removed in the same change, so that never two paths can release.
4. Going back to the old pipeline is one change.

If the new path covers only part, for example one operating system of three, the old pipeline keeps the rest. A person ships only a product that never had an automated release, and only until the factory’s delivery is built.

## When the factory ships

By default, a routine release reaches production with no person involved after the spec was approved. The delivery controller, a script, runs the kit’s actions and reads the kit’s limits.

### What still needs a person

| Step | Who decides |
| --- | --- |
| New version on an environment that already runs the product | Delivery controller |
| Rollback to a rehearsed version | Delivery controller |
| First release to a new environment | Operator signs |
| Change to infrastructure, or a new outside service or secret | Operator signs |
| A data step that cannot be undone | Operator signs |
| A change to the list of automatic actions or their limits | Operator signs, as factory setup |

The last four are the factory’s Red Zones, applied to releases.

### How much runs without a person is a setting

The automatic path is the default, and it is configurable. The settings are policy, per product and environment, so a test environment can run freely while production asks first.

| Setting | Choices | Default |
| --- | --- | --- |
| Routine release | Automatic, or an operator signs each one | Automatic |
| Roll back, restart, scale, switch a feature off (one setting each) | Automatic, ask first, or never | Automatic |

- **Asking uses the existing confirmation request.** The release is built and rehearsed, then waits for a signature. The notice reaches the operator the same way as any other request.
- **The settings cannot loosen a Red Zone.** The four steps that an operator signs in the table above stay signed whatever is configured.
- **An unconfirmed release always undoes itself.** That is part of the rollout, so turning automatic rollback off does not remove it. It only affects rollbacks after a release has been confirmed.
- **Changing a setting is a change to factory setup.** An operator signs it. A move towards automatic is a weakening, so it is shown as one, and with two or more operators two of them sign. An agent can propose one and never apply it.

### Rollout follows traffic

A canary works only if it sees enough requests to tell a bad release from bad luck. The table shows how long a 5% canary needs to notice a rise from a normal 0.1% of failed requests.

| Failures rise to | Requests the canary needs | At 1,000 a day | At 10,000 a day | At 1 million a day |
| --- | --- | --- | --- | --- |
| 10% | 38 | 18 hours | 2 hours | 1 minute |
| 2% | 265 | 5 days | 13 hours | 8 minutes |
| 1% | 670 | 13 days | 32 hours | 19 minutes |

These are calculated for steady traffic, with a 1% chance of a false alarm and a 90% chance of noticing. So the controller picks the rollout from the expected traffic in the profile:

- **Staged.** Used when a 5% share sees enough requests within 4 hours *(guess)*. The share grows in steps, and new and old versions are compared over the same period.
- **Side by side.** For smaller products. The new version starts next to the old one with no users, passes the kit’s user journeys, then takes all traffic at once. The old version stays ready for 24 hours *(guess)*.
- **Replace.** For products that can run only one copy. The rollback is the safety net, so K2 must have passed for this exact pair of versions.

Side by side catches a broken release and misses a slightly worse one. Google’s own guide calls comparing before with after [risky](https://sre.google/workbook/canarying-releases/), because time itself changes the numbers. For a small product that is the best available, and the rehearsal report says so.

Too little data is never read as healthy. A staged rollout that has not seen enough requests in time stops at its current share and tells the operator.

### Releases that undo themselves

At L1 the controller runs on a laptop that can sleep, lose its network or crash halfway through a rollout. So each step is provisional: the platform goes back to the old version by itself unless the controller confirms the new one before a deadline. Network equipment has worked this way for years. Juniper’s [confirmed commit](https://www.juniper.net/documentation/us/en/software/junos/netconf/topics/task/netconf-configuration-committing-with-confirmation.html) returns to the previous configuration after 10 minutes without confirmation.

This needs something on the platform’s side that can act on a timer. It is a required platform need for any product the factory ships at L1. With several operators, the one who starts a release claims that environment with a claim commit, so two factories never ship to it at once.

### Data changes in two releases

A rollback is safe only if the old version can live with the new data. So a change to stored data follows [expand, migrate, contract](https://www.martinfowler.com/bliki/ParallelChange.html):

1. One release adds the new form beside the old one and fills it. This release can be rolled back.
2. A later release removes the old form, once no supported rollback version needs it. This one cannot be undone, so an operator signs it, with a fresh backup and a restore time from K2.

The planner agent’s fixed patterns gain this split. A migration that removes or rewrites data in the same release that introduces the new form is refused by a script where the migration is declared, and caught by the old-code-new-data test where it is not.

## When the factory operates

Scripts watch and take the first step, an agent may propose the next one, and a person gets everything else.

### The response ladder

1. **Reflex, by script.** The alert’s first action runs if policy allows it: restart, roll back, or switch a feature off. No model is involved.
2. **Proposal, by an agent.** If the reflex did not help, the remediation planner agent reads a cleaned bundle and picks an action from the kit with its parameters. The runbook executor checks it against policy and runs it.
3. **Check, by script.** The action’s own “done when” decides whether it worked. The agent’s opinion does not count.
4. **Person.** After two failed actions *(guess)*, for an unknown symptom, or for anything that cannot be undone, the person in the profile is called.
5. **Record.** A script writes the incident record. It becomes a draft fix spec and a new K3 fault case, so the same fault is rehearsed from then on.

The fix itself waits for an operator to approve its spec, like every spec. That is acceptable because the reflex has already brought the service back in the common case.

**Why agents get a short list and not a shell.** In [Incident-Arena](https://arxiv.org/pdf/2610.00648), a 2026 benchmark of 20 repair tasks on live systems, the best agent passed 59% of its runs. About 22% of all failures involved changing something the task did not permit. In [ITBench-AA](https://huggingface.co/blog/ibm-research/itbench-aa), the best score for only naming the cause was 47%. An agent is useful for a suggestion and not yet reliable enough to act freely.

### The first list of automatic actions

By default, policy allows four actions that can all be undone: roll back to a rehearsed version, restart, scale within set limits, and switch a feature off. The permission is tied to the hash of the action’s definition. If an agent later edits what “restart” does, the permission lapses until an operator signs again.

### Where it runs at L1

Laptops sleep, so an L1 factory cannot be the thing that keeps a product up. If the platform cannot restart the product, undo a release and call a person by itself, the factory does not operate it, and the customer does.

| Duty | Runs on | Why |
| --- | --- | --- |
| Health checks, alerts, restart, undo of an unconfirmed release, calling a person | The product’s platform | Must work at 3 in the morning |
| Agent proposals, incident records, draft fixes | An operator’s factory, when awake | Useful within hours |
| Checks of old releases against new advisories | Remote scheduled routine | Needs no production access |

Three other ways to cover the hours when no factory is awake were weighed:

| Alternative | Verdict |
| --- | --- |
| Remote scheduled routine watches production | Refused. It would put production credentials on the git host, and scheduled runs are too coarse |
| An always-on machine for the delivery controller | Works, and is the natural first step to L2. Not part of L1 |
| Accept slower response at L1 | Fine for proposals, records and fixes. Refused for restart, undo and calling a person, which the platform must do |

When a new product’s profile asks for more than its platform can hold, the spec check says so before anything is built.

### Alerts

Alerts come from the service targets, not from agents’ ideas of what looks unusual. They use the settings from [Google’s guide](https://sre.google/workbook/alerting-on-slos/) for a 99.9% target over 30 days, and the script adjusts them for other targets.

| Urgency | Error budget burns | Measured over |
| --- | --- | --- |
| Call a person now | 14.4 times too fast | 1 hour and 5 minutes |
| Call a person now | 6 times too fast | 6 hours and 30 minutes |
| Next working day | At the limit | 3 days and 6 hours |

Small products need one change. At 10 requests an hour and that target, a single failure looks like a burn 1,000 times too fast. So the kit adds its user journeys as regular artificial requests and alerts on those. They cover only part of what users do, and they are kept out of the measured service level so that they cannot hide real failures.

**When the error budget is spent,** the scheduler stops new features for that product and lets only fixes and maintenance through, until it recovers or an operator overrides it.

### What agents may read

Logs carry text that strangers wrote. A [2025 study](https://arxiv.org/html/2508.06394v2) steered operations agents by sending faulty requests to public pages, so that false explanations ended up in the logs. It worked in about 90% of tries, and one result was an agent installing an attacker’s package.

The kit makes this easier to stop, because it lists every log field and who controls its content. The telemetry broker passes counts, codes, versions and timings to the agent, and replaces user-controlled fields with a placeholder. The study’s authors propose the same kind of cleaning. If the raw text is needed, it goes through the quarantined reader model of [chapter 6](06-remote-resources.md).

The labels are tested, not trusted. During rehearsal a script sends marked text into every input and looks for it in every log field and metric label. A field that shows a mark but is labelled safe fails the kit.

## Attacks and failures

The kit is a new path from agent-written files to production, so it gets the same suspicion as code.

| Attack or failure | Answer |
| --- | --- |
| An agent hides a harmful step in an action | Actions are code: gates, review, and a sandboxed rehearsal. The permission is tied to the definition’s hash |
| An agent widens a limit or silences an alert | Alert limits come from the signed service targets by script. A removed alert or runbook is shown to the reviewer agent first |
| The kit claims a rehearsal that never ran | The report is written by the gate runner and tied to the release’s hashes |
| False text in logs steers the remediation planner agent | User-controlled fields are replaced, and the planner agent can only pick listed actions |
| An attacker causes errors to force a rollback to a weak version | A version with a known weakness leaves the rollback list. One automatic rollback per release, then a person |
| Repeated faults run up cost or restarts | A limit on automatic actions per hour, and incident drafts have their own budget |
| Production credentials leak from the factory | Only the delivery controller holds them, per environment and with separate roles for reading, releasing and operating. None of them can delete data; a signed one-way step gets its own credential, once |
| A customer’s report carries hostile text | It enters intake as raw external content |
| The package is swapped on its way to the customer | Signature and hashes are checked before anything runs |
| A rollback damages data | Old-code-new-data test, and one-way steps only with a signature |

**One risk stays.** At L1 the delivery controller’s credentials sit on an operator’s machine. That follows from trusting that machine. Short-lived credentials limit the damage where the platform offers them.

## Cost

Most releases should cost no model tokens for the kit, because only a change that affects operation triggers a kit task. K0 to K3 are scripts on the operator’s machine. K4 is the only level that needs a model, and it runs rarely.

The costs to watch are the extra platform in K5, storage for old versions kept ready, artificial requests, and telemetry volume. The operations profile caps the last two per product.

## What rests on guesses

Guesses G67 to G75 belong to this chapter. They are in [what is still a guess](../guesses.md), with P26 as the prototype that would measure most of them.

## Sources

- Merced and Stemmildt, *Building the Agentic Software Factory*, Packt, 2026, chapters 9 and 11
- Google, *The Site Reliability Workbook*: [Canarying Releases](https://sre.google/workbook/canarying-releases/) and [Alerting on SLOs](https://sre.google/workbook/alerting-on-slos/)
- [Incident-Arena](https://arxiv.org/pdf/2610.00648), 2026, and [ITBench-AA](https://huggingface.co/blog/ibm-research/itbench-aa), May 2026
- [When AIOps Become “AI Oops”](https://arxiv.org/html/2508.06394v2), August 2025
- [Score specification](https://docs.score.dev/docs/score-specification/score-spec-reference/) and [CNAB bundle format](https://github.com/cnabio/cnab-spec/blob/master/101-bundle-json.md)
- [Parallel Change](https://www.martinfowler.com/bliki/ParallelChange.html), Martin Fowler’s site
- [Confirmed commit](https://www.juniper.net/documentation/us/en/software/junos/netconf/topics/task/netconf-configuration-committing-with-confirmation.html), Juniper
- EU Cyber Resilience Act summaries by [CMS](https://cms.law/en/int/legal-updates/ready-respond-report-the-cyber-resilience-act-s-reporting-regime-is-here), [Bootlin](https://bootlin.com/blog/cyber-resilience-act-cra-obligations-for-manufacturers/) and [Orrick](https://www.orrick.com/en/Insights/2026/09/EU-Cyber-Resilience-Act-New-Guidance-Clarifies-Scope-Reporting). These are summaries by law firms and an engineering company, not legal advice
- Canary traffic figures: calculated for this chapter with an exact binomial test
