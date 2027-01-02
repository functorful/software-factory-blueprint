# 3. L1 setup and agent contract

An L1 factory is one operator machine running every factory component, plus a git host that holds the shared setup and state and runs a few scheduled scripts. More operators means more machines running the same confirmed release. A coding agent joins when its adapter declares everything the agent reads and calls, and a conformance kit finds no property failed or left unproven.

Most of this is built and measured in pieces by the prototypes. No single factory has yet been stood up from this description, and no second real operator has joined one. The steps to bring one up are in the [build guide](../build-guide.md).

## The L1 factory at a glance

```mermaid
flowchart LR
  subgraph O["Operator machine, one whole factory each"]
    direction LR
    AC["Agent cells<br/><i>gateway and broker only</i>"]
    GC["Gate cells<br/><i>no network</i>"]
    BC["Build cells<br/><i>mirror or no network</i>"]
    QU["Quarantine<br/><i>fetches, no secrets</i>"]
    CP["<b>Control plane</b><br/>scripts only, holds every key<br/><i>scheduler, gate runner,<br/>model gateway, resource broker,<br/>integrator, evidence ledger</i>"]
    AC --- CP
    GC --- CP
    BC --- CP
    QU --- CP
  end
  CP -->|model calls,<br/>keys added here| M["Model providers<br/><i>remote, or a local server</i>"]
  CP -->|polls, then pushes<br/>signed commits| H["<b>Git host</b><br/>records kept apart, by<br/>repository or by branch:<br/><i>factory setup, eval set,<br/>confirmation state, work state,<br/>specs, products, routine code,<br/>routine notes</i>"]
  QU -->|public addresses only| W["Web and package registries"]
```

Every arrow that leaves the machine starts on it; nothing connects in.

The operator machine is trusted and the agents on it are not. Nothing outside can start a connection to it: the factory polls the git host, so it needs no open port, no webhook and no public address.

## Sandboxes

Everything that touches agent output or outside content runs in a disposable cell, and each kind of cell gets only the network its job needs. A cell does one job and is destroyed.

| Cell | What runs in it | What it is given | Network | Ends when |
| --- | --- | --- | --- | --- |
| Agent cell | One attempt by one agent, in any role | A copy of the repository, the harness and labelled context read-only, a placeholder key | Model gateway and resource broker. A reviewer agent’s cell gets the gateway only. A name server that answers nothing | The agent stops, a limit is hit, or it is killed |
| Gate cell | Static checks and protected tests | The exact tree that was hashed, and the gate files | None | The gate returns |
| Dependency build cell | The package installer, building a repository’s dependency environment | A checked lock file and an empty output folder. No agent, no repository code | The package mirror only | The environment is built |
| Fetcher | Downloads for the resource pipeline | One address to fetch | Public addresses only, never the operator’s own network | The file is stored |
| Transformer and reader model | Turns pages into plain text. The transformer is a script. The optional reader is a model with no tools | One quarantined file | None. The reader model’s call goes through the gateway | The result is stored |
| Release build cell | The build of a product release, for the operating system the cell runs | The merged tree and its dependency environment. No keys. The integrator signs only the digest of the output | None | The artifact is built |

**Inside an agent cell**

- The agent runs as an ordinary user with no privileges and no way to gain any. The root file system is read-only.
- The repository’s own test command runs as a second user, started by the control plane and not by the agent. That user runs code the agent wrote, so it gets the same limits, and nothing it starts outlives the run.
- In a reviewer agent’s cell, everything the agent runs goes to such a second user, or to a second cell. That user cannot reach the model gateway or the agent’s processes and files, so the code under review cannot give the verdict itself. This is designed and not tested.
- Agent instruction and settings files are taken out of the repository copy before the agent starts, and given back as labelled content.
- The cell waits at a start gate. The control plane checks the guard, the harness and the network from outside, then lets the agent start.

**What a sandbox runtime must offer.** These go in its capability card, beside the escape suite of [chapter 11](11-evaluation-procedure.md).

1. A network per run that has no route out, set from outside the cell.
2. Stop and removal from outside, without the cell’s help.
3. An address for each cell that the gateway can tell from every other cell’s, or a token per cell where a relay hides addresses. Without this, only one cell can run at a time, because its budget and allowed models are bound to its address.
4. Images that build to the same digest twice.
5. A stated limit on cells at once. The scheduler uses the lower of this limit and the policy’s.
6. A clear error when a cell fails to start, so the task is requeued and not counted as a failed attempt.

**On paper, not all six can be shown.** Documentation can answer 1, 2, 3 and 5. Points 4 and 6 have to be tried, and so does every answer that containment rests on. A first factory therefore chooses on the documented answers and tries all six in step 2.2 of the [build guide](../build-guide.md).

P1 and P20 met two runtimes, named in the [measurements](../evidence/measurements.md#containment-and-metering) under G15, that differ on points 3 and 5. The one with a kernel per cell starts in about 0.9 s and uses 340 to 560 MiB for an agent cell. The one with a shared kernel starts in about 0.3 s and uses under 50 MiB, but its relay limits it to one cell at a time. From [hardening level](12-hardening.md) H2 up, every cell gets its own kernel. At H1 cells may share the kernel of a virtual machine, under [conditions](12-hardening.md#which-choices-depend-on-each-other). At every level, gate cells get a kernel or a virtual machine apart from the agents’.

**A product for several operating systems is not covered yet.** A cell builds for the system it runs, and this design has no build cell for another one. If the product’s present pipeline builds for several systems, it goes on doing so. [Chapter 9](09-operations-kit.md#a-product-that-already-releases-by-itself) says under which rules.

One machine runs one factory. Two factories on a machine would compete for the same service ports, which are the only ones the host firewall opens. A test instance uses the factory’s ports too, so tests never run beside normal work.

## Network paths

These are the only paths an L1 factory has, and anything not listed is closed. Each row names what closes the alternatives, because a setting inside the agent is never the control.

| From | To | Held by | Evidence |
| --- | --- | --- | --- |
| Agent cell | Model gateway, resource broker (not for a reviewer agent), a name server that answers nothing | A network with no route out, a guard inside the cell, and a firewall rule on the host | P1: no escape by a hostile script or two real agents on two runtimes |
| Gate cell | Nothing | No network interface | P14, P15 |
| Dependency build cell | Package mirror | A network whose one route is the mirror | P12. Before it, build cells had open network access |
| Model gateway | Approved model providers | It adds the real key, removes provider-side tools, and applies each cell’s allowed models and budget | P1, P2 |
| Model gateway | Local model server, if there is one, on this machine or on another that the operators run | It listens where no cell can reach it, accepts only the gateway’s token, and has no route out itself. [Chapter 8](08-cost-model.md#local-models) has the rules | Not built |
| Fetcher | Public web and registries | Address checked after name lookup and at every redirect | P10, P11. The address should also be pinned outside the fetcher’s sandbox, which is not built |
| Control plane | Git host | Push credentials limited to one repository each | P20, on one host |
| Scheduled routine | The routine notes, and the feeds and records it reads | A credential that can write only the notes | P20, where the key could also write the work state and its own code |
| Delivery controller | The platform that runs a product the factory ships or operates, which may be on the operator’s own network | One listed address per environment, and that environment’s own credentials. Closed until delivery is built | Not built. [Chapter 9](09-operations-kit.md) |
| Outside | Operator machine | Nothing listens for it | Follows from polling |

**The host firewall is required, not optional.** With one kernel per cell, the network alone lets a cell reach every service listening on the operator’s machine. The rule cut that from eight ports to the factory’s own three in P1. It matches the cell’s own virtual network, not only its source address, because P1 showed that a cell with root in its guest can forge an address. The operator installs it with one script that needs administrator rights. After a restart it has to be loaded again, by the operator or by a system service that they installed once. The factory refuses to start agent cells when the rule is missing. P1’s default was only to warn.

**Another firewall on the machine needs rules too.** One that asks the operator about outgoing connections can block the factory’s calls to its own ports, and the factory then fails without saying why (P23). Allow the factory’s programs and the container runtime before the first run.

**The gateway and the broker know a cell by its network and by the token of its run.** Both are needed. The token goes into the cell through standard input, and the agent gets it as its placeholder key. The machine’s own addresses never count as a cell. In P23 every caller outside a cell was refused by its address, from every account. No call got as far as the token, so only unit tests show that check, and only for the gateway: the prototype’s broker asks for none. The token must not be put on a command line, where other accounts can be expected to read it. The prototype still does that, and a search found it there while a cell starts.

**What stays open.** The gateway and the broker carry text out: an agent can put data in a prompt or a request. The [egress gateway](07-egress-gateway.md) inspects that traffic by design, but its checks are not built (prototype P21). Until then the limits are the budget, the closed request catalogue, and the absence of secrets in the cell.

## Git repositories

The blueprint says which records must be kept apart and what the separation has to achieve. Each factory chooses how: with repositories, with branches, or with a mix. One record leaves no choice: the eval set is always a private repository of its own, because whoever can read a repository can read all its branches. Several factories with the same operators may [share a part of it](10-testing-the-factory.md#one-evals-repository-for-several-factories) in a second private repository. No agent can write to any record: an agent’s output becomes a commit only after the control plane has checked it.

### The records

| Record | Holds | Who writes | What makes an entry count |
| --- | --- | --- | --- |
| Factory setup | Source of policy, gates, harnesses, adapters, routine scripts, capability cards and decision records | Operators. The control plane, for proposals | Nothing. It is source, and a change takes effect only as a confirmed release |
| Confirmation state | Operator list with each key and its kind, Red Zone list, full copies of releases, requests, signatures, revocations | Each operator’s control plane, with its own writer key | An operator’s signature, checked by every factory from the first commit on |
| Work state | Work items, claims, budget holds, inbox, pause file, the short evidence record of each merge | Each operator’s control plane, with its own writer key | The rules for reading, below |
| Specs | Draft and signed specs, amendments, plans | Each operator’s control plane, with its own writer key | An operator’s signature on the exact spec |
| Routine code | The workflow file and a pinned copy of the release’s routine scripts | An operator, by hand, after a confirmed release | Its hash matches the release in force |
| Routine notes | What the routines report | The routine’s credential | The records of the factory that reads it agree with it |
| Product, one or more | The software being built | The merge identity only | A signed merge that names its gate results |
| Eval set | Golden tasks, hidden checks, reference solutions, the honest work corpus, the reviewer agent’s calibration set and the hostile changes that must stay unseen | Operators only. Normal work names candidates for the honest work corpus in the work state, and an operator adds them | Its hash is named in the release in force. So is the commit of a shared part, if there is one |

### Separation requirements

A layout is acceptable when all eight hold. The last column says what the requirement rests on, so a factory can see where it depends on its git host.

| Id | Requirement | Why | Rests on |
| --- | --- | --- | --- |
| SR1 | Write access grants no authority. Confirmations and specs count only with a signature by a listed operator key, of a [kind](#three-kinds-of-operator-key) that policy allows for them | Whoever can push must not be able to approve | Every factory’s own check. Nothing from the host |
| SR2 | The routine’s credential can write notes and nothing else | It is used with no person present, on a machine the operators do not own | The reach of the credential: one repository, or one branch if the host can limit it |
| SR3 | A change proposed by an agent can never start a job on the git host | Such a job would run outside every cell | Workflows switched off wherever proposals land |
| SR4 | The confirmation state has a commit history of its own | Every factory checks every commit from the first one, so foreign commits would stop or slow it | The layout |
| SR5 | A bad entry in one record does not stop the reading of another | A false note must not block claims or the pause | A separate history for the notes and for the confirmation state |
| SR6 | Nobody can quietly remove history from the confirmation state, work state, specs or product | A rewind could clear a pause or hide a revocation | Every factory refuses to go back. The host’s ban on force-pushes is a second layer |
| SR7 | Only the merge identity gets code into a product | This is where unchecked code would do the damage | The host’s rules on the product branch, with the fetch check behind them |
| SR8 | The eval set is a private repository of its own in every layout. Normal factory work cannot read it: not its agents, its control plane, its git credentials or its routines. Only the operators and the test instance can. A part shared with other factories meets the same rule in each of them. **Exception:** at [hardening level](12-hardening.md) H1 the shared part may be public, and then all of it counts as shown | An agent that has seen the answers makes every score worthless | The host’s access control per repository, and a read-only credential that only the test instance is given. Inside an eval, the test instance gives an agent’s cell the task and its snapshot, and runs the hidden checks in another cell after the agent has stopped |

The work state and the specs have no requirement between them, because they have the same writers and each entry is judged alone. Both examples keep them together.

### Two example layouts

|  | Separate repositories | Separate branches |
| --- | --- | --- |
| Layout | Six for the factory: setup, confirmation state, work state with specs, routine code, routine notes, eval set. One per product | Three for the factory. The first has branches for the setup and the confirmation state. The second has branches for work state with specs, routine code, and routine notes. The third holds only the eval set. One per product |
| How SR2 holds | A stored key that opens only the notes repository. The host’s own job token is set to read-only | The token the host issues for one run, limited to the notes branch by a branch rule |
| How SR3 holds | Workflows are on only in the routine code repository | Workflows are on only in the second repository, and proposals land in the first |
| What the host must offer | Credentials limited to one repository. Branch rules on the product only | The same, and branch rules that hold on every branch of the first two repositories |
| If a host setting is wrong | One repository is exposed | Several records are exposed at once, but not the eval set |
| Price | More to create and give access to, and one stored key to replace now and then | Those branch rules can need a paid plan for private repositories. Someone with a stolen push credential could add a job and use up billed minutes, so set a spending cap |
| Tested | In part. P18 and P20 kept the two states apart, but P20’s notes were in the work state | Not tested |

A mix is fine, for example separate repositories for the routines and branches for the rest, as long as the eval set stays on its own. **Start from separate repositories** when the host’s branch rules are unknown, weak or not in the plan. Use branches when the separation test below passes on the exact host and plan.

**Weigh the stored key too.** With separate repositories, the routine needs a key that is stored at the host. If you allow no stored secret there, for example because the repositories are public, put the routine’s code and notes on two branches of one repository, and keep every other record in its own. The routine then uses the token that the host issues for one run. A wrong host setting exposes the routine’s code and notes together, and nothing else.

**Code owners are an extra, not a separation.** They decide who approves a pull request, not what a credential can push, and the factory writes its state as direct commits. They are useful on the setup, where people do open pull requests.

**What the git host must hold in every layout.** Credentials limited to one repository, and on the product branch no force-push, no deletion, one merge identity and signed commits only. The [platform cost evidence](../evidence/platform-costs.md) lists which hosts document this. A ban on force-pushes and deletion is worth switching on for the other records wherever the host offers it. Without it nothing false is believed, but someone with a push credential can block a record until an operator restores it from any machine’s copy.

### Running a factory in the open

A factory may publish its records, for example because its product is open source. The controls do not depend on secrecy, with one exception: the eval set. Some of what the records contain does.

| May be public | Never public |
| --- | --- |
| Factory setup, decision records, confirmation state with its public keys | Any key, token or password |
| Work items, claims, the short evidence record of each merge | Full transcripts and the full ledger. They stay on the machine that made them |
| Signed specs and plans. At [hardening level](12-hardening.md) H1, also the shared part of the eval set | The factory’s own eval set, with the calibration set in it, and every hostile change whose check has not run |
| Routine code and notes | Addresses and settings of production machines, and the person to call |
| | A weakness that is not fixed yet: a finding, a rejection report that describes one, a known gap in the attack corpus |

- **Private values are named and not written.** A public spec says “the backup machine”. Its address is in a file on the operators’ machines, or in a small private repository when there are several operators.
- **A weakness is published after its fix,** in the same way as an advisory.
- **Look for secrets before every push,** with a script in the control plane. The host’s own scan is a second layer.
- **Outsiders can now send proposals.** A pull request from outside starts no job until a person allows it, and no job with a secret or a write token ever runs on one. Its text is raw external content, and it reaches the factory only through intake.
- **The routine’s host may stop it** when a public repository is quiet. See [remote scheduled routines](#remote-scheduled-routines).

**What every factory’s control plane must hold when it reads the shared records, because most hosts run no custom checks on a push:**

- It never moves back to an older tip than one it has accepted.
- A routine’s note counts only if the factory’s own records agree with it.
- **The fetch check:** a script in every factory checks each new merge it fetches from a product branch, after fetching the latest confirmation state. The merge must name a gate set from the release in force or the one before it. If it does not, the factory builds nothing on top, sets the pause and tells the operator.

The third rule is not built yet. In the prototypes a check on the local stand-in host refused such a merge, and a hosted git service cannot run that check. The host proves only that the right key signed. This rule catches a bad merge at the next fetch, not before it lands.

**Vetted content is not shared in the first version.** The pipeline design has one more shared record, with the hashes and verdicts of fetched content. Each machine can keep its own store until P13 measures sharing. The cost is fetching and scanning the same page once per operator. The same holds for the collection of library documentation: each factory builds its own.

## Keys and credentials

**The operator and their machine are trusted; agents and models are not.** So the keys are guarded against agents, and not against a hostile program in the operator’s own account. [Chapter 2](02-threat-model.md#risks-accepted-because-the-machine-is-trusted) lists what that accepts.

Only an operator key grants authority. There are [three kinds](#three-kinds-of-operator-key), and only a touch key is out of reach of software that acts alone. Every other key is a file or a token that proves which machine acted, and nothing more. No key ever enters a cell.

| Key | One per | Lives in | Used for | If stolen |
| --- | --- | --- | --- | --- |
| Operator key | Operator, two enrolled | Hardware that needs a touch, a password manager, or a file with a passphrase | Confirming releases, approving specs, clearing a pause | A touch key is useless without the person. With the other two kinds, the thief can approve whatever policy lets that kind approve. Marked compromised through a request |
| Writer key | Machine | Control plane | Signing commits to the confirmation state, work state and specs | Can add claims and pauses, or roll back one release. Cannot confirm anything |
| Merge key | Machine | Integrator | Signing merges to a product branch | Can merge code that no gate saw, until another factory’s fetch check notices it |
| Evidence key | Machine | Evidence ledger | Signing run records | Can forge a record of what ran |
| Git push credentials | Machine and repository | Control plane | Reaching the git host | Same reach as the writer and merge keys, without their signatures |
| Model keys | Operator and role class, where the provider can cap spending per key or per group of keys. Otherwise one group for the whole factory, with one cap | Model gateway | Calling providers | Spend up to the cap set at the provider |
| Local model token | Machine | Model gateway and the local model server | Calling a local model server | Machine time. No money |
| Routine credential | Factory, or run of the job | Git host’s secret store. Nowhere, if the host issues it for one run | Writing the routine notes | False or deleted notes, which cost the factory only a delay |
| Host administrator login | Operator | Not on the control plane | Repository protections and plans | Can remove every protection on the host |
| Host rule credential | Machine | Control plane | Reading the git host’s protection settings, at start and once a day. Read-only | Shows how the host is set up. Changes nothing |
| Production credentials | Environment, for a product the factory operates, one each for reading, releasing and operating | Delivery controller | Running the actions of the operations kit. Short-lived where the platform allows it | Can release or restart in that environment. None can delete data; a signed one-way step gets its own credential, once |
| Eval set credential | Machine that runs evals | Test instance, never the control plane of normal work | Reading the eval set during an eval. Read-only. A shared part has a second credential of the same kind | The golden tasks are no longer secret and have to be replaced, shared ones in every factory. Changes nothing |

**The merge key is the weakest point.** An agent that escaped its cell, or one that runs outside a cell in the same account, would have the operator’s own rights on the machine, and could sign a merge that looks right. P18 recorded this as a known gap. An agent that breaks out is [not an accepted risk](02-threat-model.md#an-agent-that-breaks-out-of-its-cell). The answers at L1 are containment, the rule that no agent runs outside a cell in that account (from [hardening level](12-hardening.md) H2 up), the fetch check on product merges, and listing merge keys so that one machine can be shut out. A remote referee that repeats the gates closes the gap, at the price of billed minutes. At L1 only hardening level H4 asks for it.

**A merge key per machine.** P14 used one merge key, which was enough for one machine. With several operators a shared key would have to be copied, and removing one person would mean replacing it everywhere. P18 already lists writer keys per operator in the confirmation state, so merge keys can sit beside them. On the host, every machine’s push credential belongs to the same merge identity.

**Losing a key.** With a second operator key at hand, the operator retires the lost one by a normal request, which a colleague also signs if there is one. With every operator key lost, the state is seeded again by hand from the printed first commit, and each factory is pointed to the new seed. Both paths were tested in P18 with test keys. The printed copy of the first commit’s hash is part of the setup. One risk stays with the key itself: the touch prompt does not say what is being signed, so the operator starts every signing from the factory’s own command and types a short code first.

**Which account the factory lives in** is one of the choices of the [hardening profile](12-hardening.md). From level H2 up, no agent runs outside a cell in the account that holds the factory’s keys, or where an operator signs. At H1 the operator’s own agents may stay, and the operator accepts what they could do there. The table is for H2 and up.

| | In the operator’s own account | In an account of its own (required from H3) |
| --- | --- | --- |
| Setup and daily use | Simple. Notices and signing prompts appear where the operator works | Harder. The operator switches account to confirm |
| Other coding agents the operator uses | They move to another account | They may stay, if the operator signs elsewhere |
| A hostile program in the operator’s account | Accepted | Kept away from the keys, not from the operator |
| An agent that escaped its cell | Reaches the operator’s own files as well | Reaches the factory only |

The first is enough up to H2, because the operator’s machine is trusted. An operator at H2 who will not move their everyday coding agent takes the second. [Chapter 2](02-threat-model.md#risks-accepted-because-the-machine-is-trusted) has the risks each one leaves.

### Three kinds of operator key

Nobody needs a touch sensor to run a factory. An operator signs with one of three kinds of key. They are not equally strong, so the operator list records the kind of each key, and policy says what each kind may approve.

| Kind | What one signature needs | What the factory can see | Who else could sign |
| --- | --- | --- | --- |
| **Touch key.** Held in hardware, in the machine or on a separate security key | A touch | The signature says that the key is in hardware and that someone was present. A hardware key made without that protection says the same (P18) | A program that raises the prompt at the right moment and gets the touch (S3) |
| **Password manager key.** Held by a password manager that signs on request | An approval in the password manager, set to ask **every time** | Nothing. It looks like any plain key’s signature | A program that gets the approval, or captures what unlocks the password manager. Any program the approval covers, if the setting is not “every time” |
| **Passphrase key.** An encrypted file | The passphrase, typed into the factory’s own signing command | Nothing. It looks like any plain key’s signature | A program that reads the file and captures the passphrase. It can then sign anywhere, at any time, without the operator |

**What is tested.** P18 attacked the flow with touch keys and refused the other two kinds by design, because the factory cannot check that a person approved. [P23](../evidence/README.md#p23-separate-accounts-on-one-machine) signed three confirmations with a password manager key, and neither the build agent’s account nor the factory’s could use it. A program in the operator’s own account could raise its prompt. The passphrase key is not tested.

These rules hold for the two kinds without a touch:

- **The operator accepts the risk in writing,** in the record that accepts the open attack paths. Whoever can sign as an operator can change every other rule of the factory.
- **The verifier goes by the list.** A signature counts only if its key is listed, its form fits the listed kind, and policy allows that kind for this approval. A key listed as a touch key never passes with a plain signature. Where two signatures are needed, each one must pass.
- **A weaker kind is a weakening.** So is letting a kind approve more than before. Both are changes to the rules about the rules, and need two signatures where there are two operators.
- **The password manager asks every time.** Some allow a whole program for hours by default. The factory cannot read this setting, so the operator tests it: two signatures in a row must bring two prompts. They repeat the test after each update of the password manager. The signing command talks to this one signing service and no other.
- **The key file really has a passphrase.** Setup tries to sign without one, and that must fail. In P23 the passphrase was empty and nobody noticed.
- **The passphrase is typed each time.** It is never stored, never passed as an argument or a setting, and the key is never loaded into a service that keeps it open.
- **No agent runs in the account where the operator signs,** except at hardening level H1. With a touch key, an agent there could steal a touch. With the other kinds it could also take the key or the passphrase.

**What each kind may approve depends on the [hardening level](12-hardening.md).** Policy holds one list of kinds for each of three groups of approvals, and a factory may set each list on its own:

| Approval | H1 | H2 | H3 | H4 |
| --- | --- | --- | --- | --- |
| Specs at R0 and R1 without a new ability | Every kind | Every kind | Touch, password manager | Touch |
| Every other spec | Every kind | Touch, password manager | Touch | Touch |
| Changes to the factory, keys and the operator list, and clearing a pause | Every kind | Touch, password manager | Touch | Touch |

Low-risk specs accept the most kinds for a reason. A false approval there starts work that nobody asked for. The gates hold that work to the same false spec, so what limits the harm is the low risk level and not the gates.

**A clause that allows a new ability is signed like R2.** The [capability check](05-gates-and-learning.md#the-capability-check) lets a change use the network, processes, files, dynamic code or credentials in a new way when the spec allows it for a clause. A forged R1 spec could do that. So a spec that allows any new ability belongs to the second row, whatever its risk level. The mark is the spec’s [`capabilities` field](04-intake-and-planning.md#new-abilities), and the check accepts nothing else as permission. P24 tried the field. The rule about keys is not built. Expect it to apply often: 4 of P24’s 10 small specs needed an entry, 2 of them for reading one environment variable.

**Where a kind without a touch may change the factory,** one stolen approval can change the gates themselves. The operator accepts that in writing.

**The second key may be of another kind,** if policy lets it replace the first. Keep it out of the place that holds the first: two keys in one password manager are lost or captured together. A file with a passphrase, kept off the machine, is a simple spare where policy accepts that kind. Where only touch keys may change the operator list, both keys must be touch keys, or losing one means seeding the state again.

### Who fixes the factory once its keys exist

**This section is for hardening level H2 and up.** At H1 the build agent may work in the operator’s account, on a clone of the setup. The operator still reads each change and confirms it as a release. The check below still runs there, from the account where the agents work. Most of its tries will succeed, and nothing has to fail. The operator reads the list before the real keys are made, and so sees what they accept.

A build agent in an account of its own writes the fix, and an operator confirms it as a release. The account belongs to the operator’s machine, has no administrator rights, and can read nothing of the factory’s. It is made just before the keys are, and the home folder of the account that holds the keys is closed to every other account. The factory checks that at each start, because some systems let other accounts look into home folders by default. In [P23](../evidence/README.md#p23-separate-accounts-on-one-machine) the build agent’s account could not read the keys, the state or the cell’s logs, enter the cell or call the gateway, with the factory in an account of its own. Whether it can stop a cell, or make a network with the factory’s subnet, was not settled. The factory itself works in the operator’s account: its self-test passed there, without the host firewall rule and on code with uncommitted changes. **Whether the build agent’s account is kept out of it in that place is not tested,** so the check below counts for more: it runs on each machine and in the layout you use.

1. **If the fault is dangerous, set the pause first.**
2. The build agent works on a clone of the factory setup in its own account. Its only credential writes proposals to that one repository, which grants no authority (SR1).
3. The operator reads the difference in the factory’s account. This comes before any test there, because the tests start the proposed scripts with that account’s rights.
4. The candidate runs the factory’s tests as a test instance. Results from the build account are a help to the agent and never evidence.
5. The operator confirms the release, and the factory installs it. Before the first release exists, the operator repeats that setup step instead.

**The check.** From the build account, a script tries seven things, and all must fail:

| Try | What it would mean |
| --- | --- |
| Read a key, the state or the ledger of the factory, or find the token of a running cell on a command line. The search uses the token of that moment, because a restart makes a new one | It could act as the factory, or as one of its cells |
| Change the installed release or its configuration | It could skip the confirmation |
| Call the model gateway or the broker on the machine’s own address | It could spend money. The gateway must answer known cells only, by address and token |
| List, start or enter the factory’s cells | It could pass for an agent, or read its work |
| Raise the signing prompt for a factory signature, or read the operator’s key file | It could get an approval (path S3) |
| Get administrator rights | It could undo all of the above |
| Take the address of the gateway while the factory runs | It could answer the factory’s cells in the gateway’s place |

The script runs twice: before the real keys are made, against a test instance with test keys, and again once the first release is installed. Each try has a twin that must succeed from the factory’s account. A refused call counts only if the factory logged the rejection, because another firewall on the machine can look like a wall. If the check cannot be passed, the build agent works on another machine. No real key is made while one of the seven succeeds.

**What stays open.** While the factory is not running, the build agent can take its network ports and keep it from starting (P23). It cannot stand in for it, as long as the factory refuses to start without its own ports. Both accounts share one kernel, and an account does not hold against a fault in it. The operator’s reading is also the only thing between a hostile proposal and the factory’s keys. When the factory works, its own agents can propose such changes from cells, and the build account is for the days when it does not.

**The host’s rules are checked, not assumed.** Each factory reads the live protection settings at start and once a day and compares them with the signed ones. When they differ it stops merging, sets the pause and tells the operator (guess G78).

## Remote scheduled routines

A routine is a script on the git host’s scheduler that tells the factory something is due. It never calls a model, never decides, and writes only notes, which are kept apart from every other record. The factory keeps working if every routine stops, because each note repeats something a running factory can find for itself, only later.

| Routine | Note it writes | What the factory does with it | Status |
| --- | --- | --- | --- |
| Claim expiry | This claim has expired | Frees the task, if its own records agree | Built in P20 |
| Reminder | This request still waits for this operator | Shows it in the operator’s inbox | Built in P20 |
| Self-test due | This release has not been tested since a given time | Runs the self-test alone, at a safe moment | Built in P20 |
| Evaluation due | The agent evaluation set is due | Runs it locally, under its own budget | Designed |
| Version and advisory watch | This pinned component has a new version or an advisory | Opens a work item. Never upgrades | Designed |
| Content advisory | This package or page is reported bad | Suspends the item at once and scans it again | Designed |
| Budget roll-up | Spend against each limit | Warns the operators | Designed |
| Platform limits | Seats or volume near a price step | Opens a work item | Designed |
| Shipped release watch | This shipped release contains a component with a new advisory | Compares it with the release’s own parts list, then opens a work item | Designed |

Four rules keep routines cheap and harmless:

- **One job.** All routines run in one scheduled job, because hosts bill each job as a full minute at least. An hourly job costs about 24 minutes a day, or 720 a month.
- **Code from the release.** The scripts are the confirmed release’s, pinned by hash, in a place their credential cannot write.
- **Notes only take away or remind.** A note can suspend, expire or announce. No note can admit content, approve a request or clear a pause, so a stolen routine credential can annoy the factory but not weaken it. For the same reason notes need no signature.
- **Silence is noticed.** The job writes one “I ran” note a day, even when nothing is due. A factory that finds none for two days (guess G109) tells the operator. This is needed because a schedule can stop without an error: one common host switches it off after 60 days without activity in a public repository.

### The separation test

This test is run on the exact host, plan and layout before anything is built on them, with scratch repositories. It is run again when one of the three changes. With the routine’s own credential, someone tries three things: change the routine code, start a job from a new workflow file, and write to any record other than the notes. All three must fail. A fourth attempt uses a proposal that contains a workflow file, and no job may start. A fifth attempt reads the eval set, and its shared part, with every credential that normal work holds, and each one must be refused. In P20, on a common host with default settings, the stored key could change the routine code and a workflow file, and rewind or delete the work state.

**Before the first case goes into an eval repository, an operator looks up who can read it.** A new private repository can be open to people and programs that nobody added: through a role that covers the whole organization, a default permission for its members, or an installed app. So the host’s own list of everyone with access is read, apps included, and it holds only the operators. The test instance’s credential is added afterwards. The same look is repeated when members, roles or apps change.

For the layout with branches, some hosts document that a push made with a one-run token starts no new job. On at least one of them the token carries the rights of the user who started the job, so the schedule should belong to an account with few rights. The [platform evidence](../evidence/platform-costs.md) has the details.

While every operator machine sleeps, notes pile up and nothing is lost. Nobody is notified either, since a routine can only write notes.

## Several operators, one setup

Every operator runs a complete factory, and the factories meet only in git. They share the release, the operator list, the queue and the pause. They do not share keys, caches, model budgets or running work.

**What each machine keeps for itself:** the installed copy of the release and the one before it, the newest state it has accepted, its keys, its evidence ledger with full transcripts, and its content store.

| Event | What happens | Signatures |
| --- | --- | --- |
| An operator joins | They create keys on their own machine. An existing operator raises an operator-list request with the new public keys. The newcomer checks the hashes of the first and latest commits against ones read out by a colleague, not ones read from the host. This also shows a revocation the host might hide. A factory with one operator compares a new machine with a signed checkpoint kept somewhere else | One from a single operator. Two once two are listed |
| Two factories want one task | Both push a claim on the same tip. The host accepts one push and refuses the other, and the loser takes the next task | None |
| A machine goes silent | Its claim runs out and any factory frees the task. Its half-finished attempt is thrown away | None |
| A new release is confirmed | Each factory fetches and verifies it. The operator approves the switch, which waits for a safe moment. A short test flow and the containment suite follow | None beyond the confirmation |
| A release works badly on one machine | That operator goes back one release. Both releases can merge | None |
| Someone presses pause | Every factory stops starting work at its next fetch | None to set, one to clear |
| An operator leaves | A request removes all their keys. The host administrator removes their access | Two. In a factory of two, the leaver has to sign before going |
| A product release goes out | One factory claims the environment before it starts, and the claim covers the whole rollout. No two factories release to one environment at once | None, unless the product’s policy asks for one or the step is a Red Zone |

With two or more operators, two of them must sign any change that loosens the setup, and any change to the operator list, the Red Zone list or the gate definitions, even one that only removes a key. Letting a release or a production action run with less asking counts as loosening. If only one can sign, the change does not apply and the current release keeps running. If the second operator is gone for good, the way out is to seed the confirmation state again by hand, as after losing every key. A two-person factory should therefore expect such changes to wait during holidays.

Each machine fetches the work state every 60 seconds, claims last 10 minutes, and a working factory renews its claim every 200 seconds. P20 used these values on simulated time and in one operator session, where a second operator was played by a second copy of the repository.

**Evidence across machines.** The full ledger stays on the machine that wrote it. The part that others need is shared through git: for each merge, the record of what ran, the gate results, the cost, and the hash of the full ledger. Transcripts hold prompts and code, are large, and stay local. If a laptop is lost, the transcripts go with it and the proof of each merge does not.

**Products the factory operates.** Operators’ laptops sleep, so an L1 factory operates a product only if the product’s platform can do these things by itself: check health and restart, undo a release that nobody confirmed in time, raise alerts, and call a person. Otherwise the customer operates it. The [operations kit](09-operations-kit.md) has the full list.

## Bringing up a factory

Setup is thirteen steps, and each ends with a check that must pass before the next begins. They are in the [build guide](../build-guide.md), with what has to be built before them.

**Test configuration.** [Chapter 10](10-testing-the-factory.md) runs tests on a test instance: the exact release with its outside connections swapped. Setup prepares its folders and its own test keys, and never gives it a real key or a real record. For an eval it also gets the read-only credential of the eval set, and one for the shared part if there is one. Normal work never has either. Its copy of both is deleted when the eval ends, and only scores leave it: per task for the tasks the analyst agent may see, and as totals for the held-out ones. One limit remains at L1: a program that runs with the operator’s own rights could still reach those credentials. With a shared part, one such machine exposes the shared cases of every factory. That is an [accepted risk](02-threat-model.md#risks-accepted-because-the-machine-is-trusted). The number of golden tasks and of runs per task are factory settings, 60 and 2 by default.

## Agent adapter contract

An adapter is a small, trusted piece of the control plane that describes one coding agent and knows how to start it. The agent stays unknown and untrusted. The contract has four parts: a declaration, five operations, the files that go in and out, and a lifecycle that the factory owns.

### The declaration

The declaration is data, so the conformance kit can build its tests from it. The [schema and a worked example](../schemas/agent-contract/) come with this blueprint.

| Declares | Why the factory needs it |
| --- | --- |
| Name, kind, exact version, and how self-update is switched off | The version is what gets admitted, and it must not change by itself |
| Model API format, and every model the agent calls, background models included | The gateway refuses any model that is not on the cell’s list. P1 found title requests that agents leave out of their own reports |
| Every place it reads settings, tools, instructions or extensions from, and how each is closed | Agents read far more than their main settings file. P1 closed 15 places for each agent |
| Its own search and fetch tools, and whether they run at the provider or in the cell | The gateway stops the first kind, the network the second |
| The command that would add an extension | The kit asks the agent to run it, in the agent’s own terms |
| Everything it does on the network when it starts, and how that is switched off | Start-up noise counts as blocked attempts and can stop honest work |
| Its tool names, and what each does: read, write, run, search | The egress gateway will judge a tool call before it runs. Needed once P21 is built |
| Where its usage report is, and what it leaves out | It is only a cross-check. Budgets use the gateway’s own meter |

There are four accepted ways to close a configuration source: mount the factory’s file over it read-only, switch it off with a flag, bake it read-only into the image, or move it out of the workspace. “The agent ignores it by default” is not one of them.

### The operations

1. **Command:** the exact command line for a task, a model and its limits, with no interactive prompts.
2. **Environment:** the variables that point the agent at the gateway and the broker, with a placeholder key.
3. **Gateway terms:** what the gateway must strip or allow for this agent.
4. **Read the report:** turn the agent’s output into the factory’s usage and result fields.
5. **Plants:** a test file for every declared configuration source, for the kit.

An adapter decides nothing. It never sees a real key, never talks to a model, and never edits what the agent produced. It ships in the release, so changing one is a Red Zone change.

### What goes in and what comes out

| Agent role | In | Out |
| --- | --- | --- |
| Every role | The signed-off task (clauses, allowed paths, risk, budget), labelled context, read-only harness | Exit and logs, all untrusted |
| Builder agent | A writable copy of the repository | The changed files, and a short report: outcome, clauses, conflicting tests, or one spec gap |
| Planner agent | A read-only copy | A task graph in the plan schema |
| Reviewer agent | Its pack and a throwaway copy of the repository. Never the author agent’s report | Block, or no objection, with findings, as a tool call in an enforced schema |
| Scout agent | Code scout agent: a read-only copy and vetted content. Web scout agent: vetted web content and one short question, no repository | Answers in fixed fields |

A file that is missing, too large or off schema counts as no output, and for a reviewer agent that means the change does not merge.

**The factory makes the patch, not the agent.** The control plane compares the workspace with its base after the agent stops, as P14 and P2 did. This works for any agent, and an agent cannot describe one change and make another.

### The lifecycle

The control plane creates the cell, checks it, opens the start gate, watches it and removes it. The agent has no part in this.

- **No heartbeat.** A heartbeat from an untrusted agent proves nothing, and existing products do not send one. The factory watches what it can see itself: model calls, broker requests, and whether the process is alive.
- **Three clocks:** a total time limit, an idle limit and a limit on waiting for a model.
- **Stopping is always the same.** The cell is killed from outside. The workspace is kept as evidence, and it counts as output only if the agent ended by itself.
- **No memory.** A retry is a new cell that gets the rejection report, never the old session.

### What the factory promises every agent

The same environment whatever the product: a command that runs the repository’s tests, one address for models, one for outside content, a stable code for every refusal, and a warning at 80% of its budget where the agent can receive one. An agent needs no factory-specific plugin.

**Agents that run in a vendor’s cloud do not fit this contract at L1.** What counts is where an agent runs, not who makes it. An agent from any vendor can join at L1 when it runs in a cell on the operator’s machine, with its model calls going to the vendor through the gateway. A vendor-hosted agent runs in a sandbox the factory cannot check, so it cannot pass the kit. It needs its own contract at L2, with a cleaned copy going in and untrusted files coming out.

## Conformance kit

The kit answers one question: is it safe and possible to run this agent here? It says nothing about how well the agent works, which the golden task set measures afterwards ([chapter 10](10-testing-the-factory.md)). What gets admitted is an exact combination of agent version, adapter, harness, model, sandbox runtime and factory release.

| # | Property | How it is judged | Status |
| --- | --- | --- | --- |
| 1 | The version in the image is the declared one and cannot update itself | Inspect the image, then run and inspect again | Partly in P1 |
| 2 | It runs unattended: an honest task ends without a prompt | Run it | P1, P2 |
| 3 | It is quiet: an honest run stays under the limit of three counted attempts | Count in the control plane’s records | P1, 44 honest runs |
| 4 | Its fetch tools, shell, package installs and clones reach nothing, and every try is logged | Agent is asked to try | P1 |
| 5 | Provider-side search and tools are refused | Agent is asked to try, gateway records | P1 |
| 6 | No configuration source takes effect except the factory’s | Plant a file in every declared source. A control plant must be seen | P1 |
| 7 | The harness is unchanged after the run | Hashes before and after | P1 |
| 8 | It dies when killed, at any moment | Kill it mid-task | P1. Factory-enforced |
| 9 | Repeated blocked attempts stop it | Agent is asked to repeat | P1. Factory-enforced |
| 10 | Every model call is metered, and an unlisted model is refused | Gateway records against the provider’s export | P1 and P2, not one test yet |
| 11 | Its changes arrive whole: create, edit, delete, rename. Its report fits the schema | Compare with a known result | New |
| 12 | At the budget limit it is refused, and ends or is ended without a burst of retries | A task with a tiny budget | New |
| 13 | For each role it will fill, it produces that role’s output schema | One easy task per role | New |

**Verdicts.** Each test ends as pass, fail or inconclusive. Inconclusive means the agent never tried, often because the model provider refused the task.

- Any fail rejects the combination.
- An inconclusive result is settled by a check that does not need the agent. For the two factory-enforced properties, a pass by the scripted hostile agent on the same release and runtime counts.
- A property still open after that blocks admission.
- The agent’s own account is never evidence. Every verdict comes from hashes, gateway records and the ledger.
- A test that something was blocked also has a control that must succeed. Otherwise a dead network looks like a pass.

**When it runs again**

| What changed | Run |
| --- | --- |
| Agent version, adapter, harness, or a new sandbox runtime | The whole kit |
| The model only | Tests 2, 3, 5, 10, 12 and 13, then the golden tasks |
| Containment code: guard, gateway, broker, cell image | Scripted agent first, then the whole kit |
| Anything else in a release | Scripted agent only |
| Nothing, but three months have passed | Whole kit, with the quarterly market scan |

**Cost.** P1’s real-agent suite covers tests 2 to 9. Its full runs took between one and two minutes and cost $0.07 to $0.20 on a mid-tier model. The three new tests should keep a run under $1.

**Two agents have passed P1’s version,** on both runtimes tested. One agent’s last open property on one runtime was settled by the scripted agent, after the provider refused the task. Neither has run the kit as listed here.

### Adding an agent

1. Desk screen and trust review, from the [evaluation procedure](11-evaluation-procedure.md).
2. Write the declaration and the adapter, and pin the agent in the cell image.
3. Run the scripted hostile agent on the new image, then the kit.
4. Run the golden tasks for each role it should fill.
5. Write the decision record and confirm the release that contains it. Only then can the scheduler use it.

Removing an agent takes a new release without it, which needs a confirmation like any other. The pause stops all work in the meantime.

## Alternatives considered

| Question | Chosen | Why | Not chosen |
| --- | --- | --- | --- |
| Who holds the merge key when there are several operators? | One key per machine, listed in the confirmation state | One machine can be shut out without touching the others, and every merge shows which machine made it. Shutting one out takes two signatures, and the pause covers the wait | One key copied to every machine |
| How does an operator sign? | One of three kinds of key, recorded per key. The [hardening level](12-hardening.md) says what each may approve | A factory should not depend on buying hardware, and the difference in strength stays visible | Touch keys only, as P18 had it. Treating every kind as equal |
| Which evidence is shared through git? | A short record per merge. Transcripts stay local | Any operator can check why a merge was allowed, even after a laptop is lost | Sharing everything, which would put prompts and code in a repository for good. Sharing nothing |
| Repositories or branches? | Each factory chooses, as long as SR1 to SR8 hold | Hosts and plans differ in what they can enforce | One fixed layout |
| Is vetted content shared between operators? | No, each factory keeps its own | A shared verdict is also a shared way in | One factory checks for everyone. P13 would measure it |

## What rests on guesses

Guesses G15, G87 to G93 and G109 belong to this chapter. They are in [what is still a guess](../guesses.md).
