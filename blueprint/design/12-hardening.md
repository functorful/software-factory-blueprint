# 12. Hardening and ease of use

Every lock on a factory costs setup time or daily effort, and not every factory needs every lock. So hardening is a choice that each factory makes and writes down. This chapter lists the choices one by one, orders their options in four **hardening levels** (H1 to H4), and offers five **profiles**: ready-made sets of choices for common uses.

- **Start from a profile.** Then change single choices where your case differs.
- **Each weaker option has a stated risk,** which the operator accepts in writing.
- **Some things are not a choice.** The [floor](#the-floor-what-no-level-switches-off) holds at every level, because what it guards is more than the operator’s own machine.
- **Only H1 and H2 can be built with this version.** H3 and H4 need parts that have never been built.

Hardening levels are not maturity levels. L1 to L3 say where the factory runs, and H1 to H4 how well it is guarded. This chapter covers L1.

## Two qualities that pull against each other

| | Ease of use | Hardening |
| --- | --- | --- |
| Asks | How soon can someone run this, and how much does each day cost them? | What can go wrong, and who is stopped? |
| Wins when | The factory is a demonstration, a place to learn, or builds something with little to lose | Others depend on the product, the data is not yours, or someone has to prove that the rules were kept |
| Price of too much | Nobody runs the factory, or its operator works around it | A takeover that one cheap lock would have stopped |

Ask two questions to find your place between them:

1. **Who is harmed if someone takes over this factory?** If it is only you, the choice is yours alone. If the product has users, they carry part of the risk, also when it is open source and free.
2. **What is the worst change it could ship?** A hostile change in a backup tool or an installer does more harm than one in a static page.

## The choices

Each row is one choice, and a factory may set each row on its own. Options get stricter from left to right. An option to the right of the one in a level’s column is always allowed.

| Choice | H1, open | H2, guarded | H3, strict | H4, assured |
| --- | --- | --- | --- | --- |
| **Keys for low-risk specs:** R0 and R1, without a new ability | Any [kind](03-setup-and-agent-contract.md#three-kinds-of-operator-key) | Any kind | Touch or password manager | Touch |
| **Keys for other specs:** R2, R3, or any new ability | Any kind | Touch or password manager | Touch | Touch |
| **Keys for the factory itself:** releases, keys, the operator list, this profile, clearing the pause | Any kind | Touch or password manager | Touch | Touch |
| **Signatures for a weakening** | One. Two once two operators are listed | The same | The same | Always two, so at least two operators |
| **Agents outside cells:** your everyday coding agent, the agent that builds or repairs the factory, and a local model server if there is one | May share the account that holds the keys, or where you sign | In another account or a virtual machine | In another account or a virtual machine | On another computer |
| **Where the factory lives** | Your own account | Your own account | An account of its own | A computer of its own |
| **Encrypted disk** | Optional | Required | Required | Required |
| **Kernel of the cells** | Cells may share one, inside a virtual machine that holds nothing else | Every cell has its own | Every cell has its own | Every cell has its own |
| **Tools the factory runs,** such as the container runtime | As installed | As installed | In a folder that only an administrator can change, with their hashes checked at each start | The same |
| **Right to publish a release** | May lie where your own agents can reach it | Out of reach of every agent outside a cell | The same | The same, and a person approves each release |
| **Second check of a merge** | Every factory’s own [fetch check](03-setup-and-agent-contract.md#running-a-factory-in-the-open) | The same | The same | A referee outside the machine repeats the gates |
| **Copies of the evidence** | The ledger’s signed head in each merge | The same | The head is also copied off the machine every day | The whole ledger is copied off the machine, to a place that refuses changes |
| **Model traffic** | Budget and limits | Budget and limits | [Inspected](07-egress-gateway.md) | Inspected |
| **Who can read the eval tasks** | The [part shared between factories](10-testing-the-factory.md#one-evals-repository-for-several-factories) may be public. Your own agents may be able to read the rest | Only operators and the test instance | The same | The same |

**What a level means.** A factory is at a level when every choice is at least as strict as that level’s column. One weaker choice does not vanish in an average: it is listed as an **exception**, with a reason and a date to look at it again. “H3 with one exception” is a clear statement. “About H3” is not.

**The three key rows are a staircase.** At H1 every kind of key may approve everything. At H2 a key in a file approves low-risk specs only. At H3 it is refused altogether, and a password manager approves low-risk specs only. At H4 only a touch key counts. The factory refuses a signature by a kind that the row does not name.

**A virtual machine is a good place for your agents, and a poor one for the factory:**

- Whoever controls the account that runs a virtual machine controls what is inside it. If your everyday agent runs in that account, a factory in a virtual machine gains nothing. Put the agent in the virtual machine, and leave the factory outside.
- The factory’s cells need a virtual machine each, so they would be virtual machines inside a virtual machine. Not every system can do that. [Apple does not support it for a macOS guest](https://developer.apple.com/forums/thread/827663), for example. Try it in step 1.4 before you choose it.
- It is still a valid option for the factory, in an account where no agent runs, on a system that supports it. It then counts as an account of its own (H3).

**An encrypted disk helps against a stolen machine or disk, and against nothing else.** While the machine runs, every program in the account reads the files as usual.

**A touch key at H4 comes with proof.** A key made without the touch requirement signs in the same way (P18). Some hardware keys give a statement by their maker when the key is made, and [common signing tools can keep it](https://man.openbsd.org/ssh-keygen). At H4 an operator checks that statement before the key is listed.

## The risk of each weaker option

These are the sentences an operator accepts. The letters are attack paths in [chapter 2](02-threat-model.md).

| If you choose | You accept that | Paths | What is known |
| --- | --- | --- | --- |
| **A password manager key for everything** | A program that gets one approval, or captures what unlocks the password manager, can approve specs and change the gates. The factory cannot tell that a person was there | S3 | P23: a background program in the operator’s account raised the prompt, and got a signature once the operator approved |
| **A key in a file for everything** | The same, and more: someone who copies the file and captures the passphrase can sign on any machine, at any time. Nothing tells you that it happened | S3, S7 | Not tested. In P23 the file had an empty passphrase, and nobody noticed until it signed by itself |
| **Agents in the account with the keys, or where you sign** | An agent you run yourself, or a web page that misleads it, can do what you can do. It can read the merge key and merge code that no gate saw, **without asking you for anything**. It can also change the factory, and read all its data | K1, S3 | P23, from the operator’s account: the container programs could be replaced. With everything in one account, a program could take the gateway’s address and answer a cell in its place |
| **The factory in your own account** | An agent that breaks out of its cell reaches your own files too. A hostile program that you installed reaches the factory | C2, K1 | No agent broke out in 22 kinds of attempt. Breaking the kernel was not tried |
| **Tools as installed** | Whoever can write to your package manager’s folder decides what the factory runs | K1 | P23 found the container programs there |
| **The right to publish within reach of your agents** | Whoever takes over the account can sign and publish a release of their own making, which no public commit shows | B10, K1 | Design only |
| **No second check of merges** | A merge with a stolen key is found at the next fetch, by the same machine that was taken over. So in the worst case nobody finds it | K1 | Design only |
| **Evidence that stays on the machine** | If the machine is taken over or lost, you may not be able to show what ran | K3 | P1 and P14, in part |
| **Cells that share a kernel** | An agent that breaks that kernel reaches the other cells and gets a way to the network. What keeps it from your files and keys is one virtual machine | C2, C3 | Not tried. The same kinds of attempt failed on a runtime of this sort (P1) |
| **Eval tasks that others can read** | Scores prove less. A model may have learned the tasks, or an agent may have read the answers. They still show a sudden drop | – | Not measured |
| **Traffic that is not inspected** | An agent can put private code in a request to the model, and only the budget limits how much | C7 | Design only |

**The kind of key matters less when agents share the account.** An operator key guards approvals: specs and changes to the factory. Merges are signed by the machine’s own key, which has to work while nobody is there, so it is a file that every program in the account can read. A stronger operator key does not close that. Moving your agents out of the account does, for the price of one more account on the machine (guess G112).

**If agents do share the account,** three habits make an accident less likely. Let the agent ask before it runs a command. Close the factory’s folders in the agent’s settings. Do not let it read web pages in the same session in which it may run commands. A setting inside an agent is a help and not a wall, so none of this changes what you accept.

## The floor: what no level switches off

| Always on | Why it is not a choice |
| --- | --- |
| The factory’s own agents run in cells, without keys, with no network except the model gateway and the resource broker | The factory runs them unattended, on content from strangers. This is also where H1 has its only barrier |
| The host firewall rule, and the escape suite passed on this machine | Without the rule a cell reaches every service on your machine (P1) |
| Scripts decide what merges, and no agent can change what judges it | Without this it is a coding agent with extra steps, and no longer this design |
| Outside content goes through the quarantine pipeline or stays out | A page that misleads one agent can end up in the product |
| A person approves each spec and each change to the factory, with a listed key. A key in a file has a passphrase | It is the only thing in the routine work that a person decides. A file without a passphrase signs for any program, so no person decides any more |
| The evidence ledger, and spending caps at the gateway and at the provider | You cannot repair what you cannot see, and a bill can hurt at any level |
| No key, token or password in a cell, a log or a public record | Once it is out, nobody can take it back |
| The [records are kept apart](03-setup-and-agent-contract.md#separation-requirements). Hostile changes stay unpublished until the check they test has run, and a published task never counts as held out | A test whose answers are known says nothing |
| [Each open attack path keeps its deadline](../build-guide.md#close-each-gap-before-it-can-hurt) | These paths harm the users of the product, who were not asked |

**Is a fixed floor too strict for a factory that only has to be easy?** Most of it costs the operator little each day. A cell starts in about a second, and the checks run by themselves. What makes a first setup slow is mostly elsewhere: extra accounts, special hardware, a second person. Those are choices, and H1 drops all of them. The firewall rule is the exception, since it needs administrator rights once. A system service can load it again after each restart, so that is once and not daily.

**Tell your users.** You can accept a risk for yourself, and not for others without their knowledge. If a factory publishes a product, the product’s page says that agents write its code, that no person reviews each change, and which profile the factory uses.

## Profiles

A profile is a file with one value for each choice. The five below are in [`schemas/hardening/`](../schemas/hardening/), ready to copy.

| Profile | Use it for | Level | Where it differs from its level |
| --- | --- | --- | --- |
| **Try-out** | Learning, on a product that nobody else uses | H1 | The factory publishes nothing |
| **Open showcase** | A public example that anyone can run, and small open-source products | H1 | The right to publish is out of your agents’ reach, as in H2 |
| **Own product** | Your own product with private code, by one person or a small team | H2 | No difference |
| **Customer product** | A product with paying customers, or work on a customer’s code and data | H3 | No difference |
| **Regulated** | Work where an auditor or a regulator asks for proof | H4 | No difference |

All five give every cell its own kernel, which costs nothing extra where the runtime offers it. If yours has only a shared one, a factory at H1 may change that one choice.

### Open showcase

Anyone with one machine, a git host account and a model provider can run it. They need no second account, no special hardware and no second person. They sign with the key they have, a file included.

- **Publishing is the one choice above H1,** because that is where the risk leaves your machine. The product’s own pipeline at the git host builds and publishes, in [separate jobs](09-operations-kit.md#a-product-that-already-releases-by-itself), and no key for it lies on your machine. Every release then comes from a public commit.
- **Your own login at the git host counts too.** An agent that can use it can change the pipeline or switch the host’s rules off. So agents in your account get a login of their own, which can change neither. Your administrator login stays out of every tool that remembers it on that machine.
- **That does not stop a bad merge from being released.** If each merge publishes by itself, whoever takes the merge key reaches your users. Two things narrow this without a person in the routine work: let a release wait for some hours after its merge and send the operator a notice from the host, or add the referee from H4. Workflow minutes cost nothing for public repositories on [at least one common host](../evidence/platform-costs.md). Neither is built.
- **The shared eval tasks are public,** so that people can see how a factory is tested. Publish the format, the scripts and the general tasks at once, and a hostile change only after its check has run. The factory’s own tasks stay private, and its held-out tasks come from there only. Before a private repository becomes public, read its whole history, because all of that becomes public too.
- **A good moment to move your agents out** is before the factory gets credentials for a real machine, or when people start to rely on the product. You decide, as the next section says.

### Regulated

This profile gives the strongest separation and the most evidence the design knows. **It is not a claim of compliance.** A regulation asks for more than a factory can give, such as named roles, training and retention periods, and it may ask for a person to review each change. Then that review is added as a gate. Map the regulation to these choices with someone who knows it.

The operators sign on a device of their own where no agent runs. The factory’s computer does nothing else. Requests and signatures travel through the confirmation state in git, so nobody needs to sit at that computer to approve.

## How a factory uses its profile

**The operator decides when to move to a higher level, or to stay. The factory never forces it.** It keeps the risk in sight instead. It shows the sentences of the risk table for the present profile during setup, and again before each step that makes them larger:

- credentials for production or for any other real machine,
- the first release that the factory publishes, or the first one that publishes by itself,
- private code, or data of other people,
- work at risk level R2 or R3,
- a second operator.

The step is then confirmed with those sentences on the page. A person who accepted a risk for a demonstration has not accepted it for a production server.

- **It is part of the factory setup.** The file is in the release that an operator confirms, so every machine has the same one. With several operators, one weak machine weakens all of them, because they share the queue and the product. An operator may always be stricter on their own machine.
- **The factory checks what it can see,** at each start, and refuses to start when the machine is weaker than the profile says. That is no push to a higher level: the operator may also lower the profile. It marks the rest as the operator’s word.

| The factory can check | Only the operator can say |
| --- | --- |
| The listed kind of each key, and whether that kind may approve this | Whether the password manager asks every time |
| The account it runs in, and whether its home folder is closed to others | Whether an agent runs in this account or where they sign |
| Kernel per cell, the firewall rule, the hashes of its tools | Whether the disk of another device is encrypted |
| Where the evidence was copied, and that the copy matches | Who else has the administrator’s password |

- **Each merge records the profile in force.** A merge made at H1 stays a merge made at H1 after the factory has moved up.

### Moving up

Going up is a normal change to the factory. The order matters:

1. **Add the stronger key first,** and sign once with it. Then confirm the stricter rule. The other way round, nobody can sign the next change.
2. **Make new keys when agents leave the account.** An agent could have copied every key that lay there, and nothing would show it. So the machine’s keys, the push credentials, the model keys and any operator key in a file are replaced, and the old ones are revoked.
3. **Install the release again** from a commit you have read, in the account where it will live. Then run the factory’s own tests and the checks of the new level.
4. **Look back once.** Compare every merge and every confirmation made so far with what you remember approving.

Starting at H1 is therefore not wasted work. The components, the specs and the product stay as they are. Plan an afternoon for the move (guess G121).

### Moving down

**A weaker choice is a [weakening](05-gates-and-learning.md#keeping-confirmations-meaningful).** It is listed first in the request, with the sentence from the risk table, and it is signed under the stricter rule that it ends. With two operators it needs two signatures. No agent and no routine can lower a choice, and an exception that has passed its date is shown to the operator until someone settles it.

## Which choices depend on each other

A script refuses a profile that breaks one of these.

| If | Then | Why |
| --- | --- | --- |
| Cells share a kernel | It is the kernel of a virtual machine and never your computer’s own. No folder of yours is open to that machine; some runtimes open the home folder by default. [Gate cells](05-gates-and-learning.md) run in another virtual machine, or in this one after it was made anew | An agent that breaks out could otherwise [become the operator](02-threat-model.md#an-agent-that-breaks-out-of-its-cell), or judge its own work |
| A part of the evals is public | Every task in it counts as shown | Anyone can know the answer |
| A kind of key may approve changes to the factory | It may also approve every spec | Whoever can change the rules can allow it anyway |
| A kind may approve high-risk specs | It may also approve low-risk ones | The same |
| The factory lives in a virtual machine | No agent shares the account that runs it | That account controls the virtual machine |
| The factory signs releases itself, wherever that key lies | [B10](../build-guide.md#close-each-gap-before-it-can-hurt) is closed by its test first | The build could take the key |
| Agents share the account, and the right to publish is out of their reach | That right is not in this account, and neither is an administrator login for the git host | They can use whatever the account can use |
| Signatures for a weakening are always two | Two operators are listed | Otherwise no weakening can ever be signed, not even a needed one |

## What can be built today

| Level | State |
| --- | --- |
| H1 | Every part is in the [build guide](../build-guide.md). Nobody has run a factory with agents in the same account as a tested setup |
| H2 | Every part is in the build guide. P23 tried the account for the build agent, with the factory in an account of its own |
| H3 | Not complete. The check of the tools, the copy of the ledger’s head and the inspection of model traffic (P21) are not built. The factory’s own account is [partly tested](../evidence/README.md#p23-separate-accounts-on-one-machine) |
| H4 | Design only. The referee, the second computer and the full copy of the ledger have never been tried |

A factory that wants H3 now takes H2, moves up each choice that exists, and calls itself H2.

## Alternatives considered

| Question | Chosen | Why | Not chosen |
| --- | --- | --- | --- |
| One level for everything, or single choices? | Single choices, with levels and profiles on top | One number hides the weak spot, and forces someone to buy five locks to get one | Levels only. Choices only, which leaves each builder alone with fourteen questions |
| How many levels? | Four | Each one adds something a person would notice: nothing extra, an account for the agents, an account for the factory, another computer and another person | The two of the [CIS Benchmarks](https://www.cisecurity.org/cis-benchmarks/cis-benchmarks-faq), which also separate settings that leave usability alone from defence in depth. Two leave no place for a company’s own product |
| May a level switch off the cells? | No | The price is about a second per cell, and the harm reaches other people | A level without containment for demonstrations |
| May H1 use a runtime with a shared kernel? | Yes, inside a virtual machine | Otherwise a simple start is closed to everyone whose runtime has no kernel per cell. At H1 the operator’s own agents already have the rights that a break-out would give | Requiring a kernel per cell, as 1.3.0 did |
| Should a password manager key change the factory at H2? | Yes | H2 then needs no new hardware, and moving the agents out is the larger gain. A file is refused there, because a copy of it signs anywhere without a trace | Holding both kinds without a touch to low-risk specs from H2 on |
| Who decides to move up? | The operator, who sees the risks again when they grow | A forced move makes people leave the factory or work around it | The factory refusing to go on |
| A key file without a passphrase at H1? | No | It saves a few seconds and removes the person from every approval | Allowing it with a warning |
| Weaker choices | Listed as exceptions, with a date | They stay visible and get another look | A silent setting. Refusing them |

## What rests on guesses

G121 and G122 belong to this chapter, and G79 and G111 to G113 say what is known about a factory in its own account. They are in [what is still a guess](../guesses.md). The split into four levels, and which option belongs to which, is a judgement from the threat model. The operator of the first factory build sketched nearly the same four there, and has chosen H1 for it. Nothing of that factory has run at a level yet.
