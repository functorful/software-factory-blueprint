# Part 1 in brief

This page holds what you need for the seven decisions in Part 1 of the [build guide](build-guide.md). It replaces reading seven long documents first. Each part links to the chapter behind it, and the chapter wins if the two ever differ.

## The factory in one minute

- **Agents propose and scripts decide.** An agent works in a disposable cell that has no keys and no network, except to the model gateway and the resource broker. Scripts on your machine, the control plane, decide what is merged, fetched and paid.
- **You do two things.** You sign each spec before work starts, and you confirm each change to the factory itself. Nobody reviews code in the routine work.
- **At level L1 everything runs on your machine,** except the git host, a few scheduled scripts on it, and the model providers. A model may also run on your machine.
- **You and your machine are trusted. Agents and models are not.** A program that runs with your rights can do what the factory can do. So, except at the lowest hardening level, no agent runs outside a cell in the account that holds the factory’s keys. That includes a coding agent you use for other work.

More: [architecture](design/01-architecture.md).

## Before 1.1: how much hardening

More locks mean more setup. You choose how many with a **hardening profile**, and you can change single choices in it.

| Level | What it adds | Meant for |
| --- | --- | --- |
| H1, open | Nothing beyond the floor. Any kind of key signs everything, and your own coding agents may share the account | Learning, public examples, small open-source products |
| H2, guarded | Your agents move to another account. A key in a file signs low-risk specs only | Your own product with private code |
| H3, strict | The factory gets its own account. Touch keys for everything except low-risk specs | Customers, and their code or data |
| H4, assured | A computer of its own, a second person, and proof kept elsewhere | Regulated work |

- **The factory’s own agents work in cells at every level.** So do the gates, the evidence and the spending caps.
- **At H1, an agent in your account can merge code without asking you.** It can read the merge key, whatever kind of key you sign with.
- **A public product passes its risk on.** Keep the right to publish it out of your agents’ reach, and tell its users how it is made.
- **You decide when to move up.** The factory shows you the risks again when a step makes them larger.
- H3 and H4 need parts that are not built yet.

More: [hardening](design/12-hardening.md).

## 1.1 The first product

**Two labels per path.** The data class says who may see the content: public, private, restricted (personal data, client files) or secret. The risk level says how much harm a bad change does. A public product still needs risk levels, because “public” says nothing about harm.

| Risk level | Typical work | A new factory may do it |
| --- | --- | --- |
| R0 | Documentation only | Yes |
| R1 | Internal behaviour | Yes |
| R2 | Public interfaces, personal data | Not before its protections exist |
| R3 | Sign-in, payments, deleting data | Not before its protections exist |

- The factory may not change whatever runs during a build or a release: build scripts, workflow files, installers. Take R3 for a path that you have not judged.
- **Add up what is left.** In the [first factory build](evidence/README.md#what-the-first-factory-build-showed), that was the documentation and about 8% of the code. That is a slow start, and it is better to know it before you choose.
- Run the product’s tests without a network. Tests that start a service in a container need [another form](design/05-gates-and-learning.md#tests-that-need-a-service).
- Look at what a push to the main branch starts, and keep it.

More: [labels](design/02-threat-model.md#label-scheme), [risk levels](design/04-intake-and-planning.md#risk-levels).

## 1.2 The git host

The host must offer credentials that reach one repository only. On the product’s main branch it must refuse force-pushes and deletion, accept one merge identity, and accept signed commits only.

- **Ask first whether the records may be public.** Some hosts give these protections away for public repositories and sell them for private ones.
- Public records need [their own rules](design/03-setup-and-agent-contract.md#running-a-factory-in-the-open) about what stays out of them.

More: [hosts and prices](evidence/platform-costs.md).

## 1.3 The layout

The factory keeps eight records, such as its setup, its confirmations, its work state and the notes of its routines. They must be kept apart, in repositories or in branches. The eval set is always a private repository of its own. Only a part shared between factories may be public, at hardening level H1. If the same operators run several factories, these may [share its general part](design/10-testing-the-factory.md#one-evals-repository-for-several-factories) in a second one.

- Start from separate repositories if you are unsure.
- If no secret may be stored at the host, put the routine’s code and its notes on two branches of one repository, and keep the rest apart.
- Run the [separation test](design/03-setup-and-agent-contract.md#the-separation-test) now, on scratch repositories.

More: [the records and SR1 to SR8](design/03-setup-and-agent-contract.md#git-repositories).

## 1.4 The sandbox runtime

It must offer six things: a network per run with no way out, a stop from outside, an address per cell, images that build to the same digest twice, a stated limit on cells, and a clear error when a cell fails to start.

- Prefer one kernel per cell. **It is required from hardening level H2 up.** At H1 cells may share the kernel of a virtual machine that holds nothing else, and you accept that. One kernel per cell starts in about 0.9 s and takes 340 to 560 MiB, against 0.3 s and 50 MiB with a shared kernel.
- Some of the six cannot be shown on paper. Mark them “to try”; step 2.2 tries them.
- You will install a firewall rule with administrator rights, and again after each restart.

More: [sandboxes](design/03-setup-and-agent-contract.md#sandboxes).

## 1.5 The agent and the models

An agent qualifies on paper when its model traffic can be sent to an address you choose, it runs without a person, its version can be pinned, and every place it reads settings from can be closed.

| Tier | Meant for | Starts with |
| --- | --- | --- |
| T0 | Anything a script can do | No model |
| T1 | Scout and triage agents | Small and fast |
| T2 | Builder agents, first try | Mid-range |
| T3 | Spec chat, planner, critic and reviewer agents; builder agents after a new kind of failure | The best you have |

- **Any tier can be a local model** once it has shown that it can do that tier’s work. No local model has run inside a factory yet, so begin where a script checks the result, and keep the reviewer agent on your strongest model. [Local models](design/08-cost-model.md#local-models) has the rules.
- Name a second choice per tier. With one provider, an outage stops everything.
- **If the agent that helps you decide comes from the vendor of a candidate,** it says so, gives a source for each claim, and does not decide. Someone else checks the record before the agent is admitted: another person, or an agent from another vendor.

More: [tiers](design/08-cost-model.md#model-tiering-per-role-class), [agent contract](design/03-setup-and-agent-contract.md#agent-adapter-contract).

## 1.6 Budgets

Set an amount per month, split it over building, intake, tests and operation, and keep a reserve. Then set limits per spec and per try, and put a cap at the provider above your own limit. The [worked example](design/08-cost-model.md#a-worked-example) stops at $150 a month.

- All measured prices are for small changes in small codebases. Plan with a multiple, and correct it after the first specs.
- Check at which level your provider can cap spending: per key, per project or per account.

## 1.7 The factory’s own language

Every component inherits it. Choose one you can review, with as few packages as possible.

## How you will sign

You approve specs and factory changes with a key. A touch key is the strongest, because software alone cannot use it. **It is not required:** a password manager that asks every time, or a key file with a passphrase, also works. With those two, the factory cannot tell that a person approved. You accept that in writing, and your hardening level says what each kind may approve: everything at H1, less at each level above. Only the first of the two has been tried, in three confirmations.

More: [three kinds of operator key](design/03-setup-and-agent-contract.md#three-kinds-of-operator-key).

## The open gaps

Eight known attacks have no working control. You accept them in writing, and each gets [a deadline](build-guide.md#close-each-gap-before-it-can-hurt). Until its test passes, the feature that opens it stays off. One matters before all others: the first merge of code waits for a script that flags what a change newly uses. You also accept [the risks of trusting your machine](design/02-threat-model.md#risks-accepted-because-the-machine-is-trusted), which block nothing.

## What you write down

One [decision record](design/11-evaluation-procedure.md#decisions-before-the-factory-exists) per decision, with status “provisional”: the choice, the second choice, what was only read and not tried, and which later step tries it. The first record also holds your hardening profile. For 1.4 and 1.5, add a short [capability card](design/11-evaluation-procedure.md#the-capability-card).
