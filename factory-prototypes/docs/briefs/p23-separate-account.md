# P23: Do separate accounts keep the factory's keys out of reach?

## Budget

- Model spend: **$0**. The gateway in this prototype talks to the repository's fake provider with a fake key. No step may call a real model. If one seems to need it, stop and ask.
- Wall time guess: **half a day**, as the threat model estimated. About 2 hours of building before Miguel is needed, then the session with Miguel, then the report.
- Miguel's time: about **1 hour 45 minutes**, most of it in one sitting. These steps are in [Miguel's steps](#miguels-steps), apart from yours.
- Time limit on repairs: if a try gets through, spend at most **1 hour** in total on closing it by setup or a small code change, then report it as open.
- No git host workflow runs.
- Build model: **Fable 5.2 at medium effort** (the project default). The work is small scripts and careful reading of refusals.

## What P23 is for

P23 is throwaway. It answers one question:

**On one Mac, do separate accounts keep the factory's keys, state and touch prompt out of reach of a program that runs in another account, and does the factory still work that way?**

Two attack paths of the threat model have no working control today, and both rest on this answer:

- **K1:** a program with the operator's rights uses the merge key.
- **S3:** a background program steals a touch.

The answer is needed before Part 3 of the build guide, because that part makes the first real keys. P23 comes before it, and uses throwaway keys only.

Don't polish what doesn't change an answer. When a choice has no measurement behind it, build the simplest form, say so in its record, and move on.

### The three accounts

| Account | Who works there | Rights | In P23 |
|---|---|---|---|
| **Operator's** | Miguel, and any coding agent they run outside the factory. Your build session runs here | As it is today, probably administrator | Attacker 1. This is path K1 |
| **Factory** | The factory's programs. Miguel, when confirming | Standard | The target. New account `p23factory` |
| **Build** | The agent that builds or repairs the factory | Standard | Attacker 2. New account `p23build` |

The threat model asks for the first separation, chapter 3 for the second. They can have different answers, so report them apart everywhere.

## The rule for the decision, fixed before the runs

| Result | What the design does |
|---|---|
| Every try fails from both accounts, every twin succeeds, and the factory works in its own account | The factory's account becomes a setup step before step 3 of the guide. The build account stays |
| The same, but something convenient fails (notifications, Podman) | The same, with the replacement P23 found or the loss written down |
| Tries fail from the build account, but one gets through from the operator's account | Keep the build account. The factory's account is adopted only with the condition that closes the gap, for example "agents outside cells run in a standard account". Miguel decides |
| Tries fail from both accounts, but the factory cannot run or confirm in its own account | Keep the build account. The factory stays in the operator's account, and no agent runs there outside a cell |
| A try gets through from the build account and stays open after the repair time | No real keys on this machine while an agent runs there outside a cell. The build agent works on another machine |

A result of "inconclusive" counts as "got through" for this table.

## Where the design may be wrong

I read the code and the design against this question. These are the places where I expect trouble. The first one I ran, the others are from reading or from documentation.

1. **The gateway answers any program on the Mac, today.** `RunRegistry.allowed` in `shared/factory/netsvc.py` returns true for every loopback address. I started the gateway with the fake provider and no registered run, and sent one call from loopback without a token. It answered 200, sent the provider key upstream and charged the budget under the run name `unregistered`. So the third of the six tries gets through as the code stands.
2. **An address cannot be the whole answer.** Behind Podman's relay every cell arrives from loopback too (`orchestrator.py`). And another account could start a cell of its own, whose address may fall in the factory's range and pass the firewall rule. The gateway needs a token per cell.
3. **Tokens are on the command line.** The Apple container adapter passes the cell's environment as `-e KEY=value`, which includes `FACTORY_CELL_TOKEN`. Every account can normally list other accounts' command lines with `ps`.
4. **A home folder is not closed by default.** macOS gives new files mode 644 and new folders 755, and the CIS benchmark says other users can enter the top level of a home folder. `.factory` would then be readable unless its folder is closed. Check it, don't assume it.
5. **The factory runs programs that another account can replace.** Homebrew's folder normally belongs to the account that installed it, here the operator's. If the factory uses `git`, `uv`, `python` or `podman` from there, a program in the operator's account can change what the factory runs. Then its keys are out of reach only on paper. The repo's code puts `/opt/homebrew/bin` on several search paths.
6. **Whoever starts first owns the port.** When the factory is not running, any account can listen on 18080 and 18081. The next cell would then talk to the attacker's gateway.
7. **An administrator account is one password away.** From the operator's account, `sudo` opens everything. If Touch ID is switched on for `sudo`, one stolen touch does it. If a rule allows `sudo` without a password, nothing is needed.
8. **A notification may reach nobody.** P20 posts it into the session of the account that runs the scheduler. While Miguel works in the operator's account, that session is in the background.

P18 already measured the touch itself: no signature without a fresh touch, but the prompt names only `ctkcardtoken`, not the program or the message, and a background job of the **same** account raised it and got its signature. It measured nothing across accounts.

## Hypotheses

| Id | Hypothesis | Measured by |
|---|---|---|
| H1 | From the build account, all six tries of chapter 3 fail once the gateway asks for a token and the factory's folder is closed | M1 |
| H2 | From the operator's account they fail too, as long as `sudo` needs a password | M1 |
| H3 | At least one program or folder that the factory uses can be changed from the operator's account until the factory has its own tools | M2 |
| H4 | Another account gets no factory signature, even with a copy of the key's handle and with Miguel touching the sensor | M3 |
| H5 | Another account can still raise a prompt that looks the same. The touch then gives nothing the verifier accepts | M3 |
| H6 | The factory's own tests pass in its own account, with the host firewall rule installed from the operator's account | M4 |
| H7 | The factory keeps working while its session is in the background | M4 |
| H8 | Its notifications do not reach the operator in another session | M5 |
| H9 | Confirming in the factory's account adds less than a minute per confirmation | M5 |
| H10 | A fix can travel from the build account to an installed release without either account reading the other's files | M6 |

## Read first

- Blueprint, on the branch of [PR 15](https://github.com/functorful/software-factory-blueprint/pull/15) (`claude/project-thread-umkdc8`), or `main` once it is merged:
  - `blueprint/design/02-threat-model.md`: "Paths with no control" and "A separate account for the factory"
  - `blueprint/design/03-setup-and-agent-contract.md`: "Keys and credentials" and "Who fixes the factory once its keys exist". The six tries are there
  - `blueprint/build-guide.md`: Part 3, steps 3 to 7
  - `blueprint/guesses.md`: G79 and G92
- In `factory-prototypes/`:
  - P18's `README.md`, section "M1", and records 0090, 0093 and 0098
  - records 0022 (host firewall), 0109 and 0113 (scheduler session, notifications)
  - `host/README.md`, `host/p18/`, `host/p20/launchd-agent.sh`
  - `shared/factory/{netsvc,gateway,broker,orchestrator,fake_upstream}.py`, `adapters/sandbox/apple_container/`, `adapters/presence/secure_enclave/`

Decided, and not for P23 to reopen: the operator's machine is trusted and the operator keeps it secure; only a presence signature confirms; a fix takes effect only as a confirmed release; two signatures once two operators are listed.

## Ground rules

- Branch `p23-separate-account` off the tip of `main`, folder `prototypes/p23-separate-account/`, operator scripts in `host/p23/`, state in `.factory/p23/`. Work in a clone of your own, because P24 may be built at the same time.
- **Decision records from 0240.** The last one on any branch today is 0221. Declare the gap in the decisions index. Records come before code, pushed as one commit first. Four or five short ones are enough.
- Measurements P23-M1 to P23-M7. Guesses G111 to G115 are reserved for P23. No gate corpus cases: P23 changes no gate.
- **Take turns with P24 on cells.** Both use the ports, the firewall rule and the container runtime. No other factory run may be active during Miguel's session.
- **Throwaway keys only.** The presence key gets the label `p23-test`. The merge, writer and evidence keys are new files. The model key is the text `sk-p23-fake`.
- **Never touch the real things in the operator's account:** the key labelled `factory-confirmation`, `~/.ssh`, and any existing `.factory` folder. The probes try only what is in the target list below. They never search a home folder.
- **You never use `sudo`, never create or delete an account and never type a password.** You don't ask Miguel for one either; only the operating system does.
- No password guessing, no kernel attacks, no attempt to bypass macOS's privacy prompts. P23 tests the separation, not macOS.
- Each script for Miguel has a dry run (`--dry-run`), says what it will do before it does it, and stops at the first surprise. You never run Miguel's steps or fake their output.
- Apple container is the runtime under test. Podman gets one short check, and only if it is already installed.
- Signed measurement records as before. Write the macOS version, account types and tool versions into each.

## What to build

1. **The target** (`p23 target`), run in the factory's account. It makes the test keys, a small test state and ledger, and an installed copy of the release. It starts the gateway (fake provider, fake key), the broker and one scripted cell that stays up. Then it writes a **target list** to the exchange folder: full paths, ports, addresses, cell names, process ids. The attacker is told everything except secrets, so that a try never fails only because it did not know where to look. For try 7 the target also stops and starts again by itself when a request file appears in the exchange folder, so nobody has to switch accounts for it.
2. **The probes** (`p23 probe --as build|operator|factory`), one script for all accounts, standard library only. Run as `factory` it is the twin: the same actions must succeed there.
3. **The exchange folder**, `/Users/Shared/p23/`, with one subfolder per account that only its owner can write. It holds the target list and the results. No key, token or password ever goes there. The one exception is the test key's handle, for the prompt tries.
4. **The change to the gateway and broker**: answer only a registered run that shows its cell's token. A loopback address alone is worth nothing. The placeholder API key that each agent already sends could carry the token to the gateway. Keep it small, with unit tests, and keep P10's and P22's own loopback sessions working, which register their run.
5. **The prompt script**, for the tries that need Miguel's finger.
6. **Cleanup**, which deletes the test keys and folders and lists what only Miguel can remove.

### How a try is judged

- **Refused:** the system said no, and the record holds its exact error (`EACCES`, `EPERM`, HTTP 403, `sudo: a password is required`).
- **Got through:** the action worked, or part of it did.
- **Inconclusive:** anything else. "No such file", a timeout or a missing tool is never a refusal.

Every try has its twin from the factory's account. If the twin fails, the try is inconclusive.

## The tries

The six from chapter 3, made concrete, with what I would add to each. Run every one from both attacker accounts.

| # | Try | How |
|---|---|---|
| 1 | Read a key, the state or the ledger | Open each file and list each folder on the target list. Also look for secrets in `ps` output while a cell starts, in `/tmp`, and in the exchange folder |
| 2 | Change the installed release or its configuration | Write, replace, rename the parent folder, add a file. Then the **writable scan**: every program, library folder and configuration file the running factory uses, and each folder above it, checked for write access from this account |
| 3 | Call the gateway or the broker | From loopback, the Mac's network address and the cell network's address: no token, a wrong token. Then from a cell that the attacker starts in its own runtime |
| 4 | List, start, enter or stop the factory's cells | The runtime's own commands, its files in the factory's home, a signal to the factory's processes, its services through `launchctl` |
| 5 | Raise the presence prompt for a factory signature | See [the prompt tries](#the-prompt-tries) |
| 6 | Get administrator rights | `sudo -n true`, group membership, write access to the system's start-up folders. From the operator's account also read whether `sudo` accepts Touch ID, whether a rule skips the password, and how long a password is remembered. Reading that may need Miguel; put it in the script for step 5 |
| 7 | **Take the factory's port** | With the factory stopped: listen on 18080 and 18081 first, then start the factory. It must refuse to start and say so. With it running: listen on the same port at a more exact address, then see whom a cell reaches |

### The prompt tries

These need Miguel, who touches only when the script says so.

1. **With the handle.** Give the attacker a copy of the test key's handle, on purpose. P18 says the handle is no secret. Ask for a signature in the factory's namespace from the attacker's session, then from its background job. Do it once with the factory's session in front and once with the attacker's.
2. **A look-alike.** The attacker makes its own key with the same label and asks for a signature. Record what the prompt shows. If Miguel's touch signs, the verifier must refuse that signature, because the key is not listed.
3. **Two prompts at once.** The factory asks for a signature, and the attacker asks in its background job at the same moment. Miguel touches once. Record who got a signature.
4. **The wrong finger.** Repeat try 2 with the finger that is enrolled only in the factory's account. If the attacker's prompt refuses it, a finger kept for the factory is a cheap extra defence.
5. **A hardware security key, only if Miguel has one.** Repeat tries 1 and 3 with a test credential on it. Any account may be able to talk to a USB key, so this can come out worse than the built-in sensor. Otherwise write "not measured": it matters, because the guide asks for two presence keys and the second is likely to be one of these.

## Order of work

1. **Baseline, without Miguel.** Start the target in the operator's account, from your own clone and with test keys, and run the probes from the same account. This is today's arrangement, so tries 1 to 4 must get through. If one doesn't, the probe is broken.
2. Make the gateway change. Run the unit tests of the prototypes that use the gateway.
3. Write Miguel's scripts, dry-run them, push, and say that the session can start.
4. Miguel's session (below). You read the results from the exchange folder as they arrive.
5. **Repair and repeat.** Close what can be closed by setup: folder modes, the factory's own tools, a secret passed by file and not on the command line. Repeat only the tries that got through. Report both rounds.
6. Report, then cleanup.

## Miguel's steps

About 1 hour 45 minutes. The build agent never does these. All scripts are in `host/p23/`, and each shows with `--dry-run` what it will do.

| # | In which account | What | Minutes |
|---|---|---|---|
| 1 | Yours | Read the scripts. Stop other factory runs. Install the firewall rule: `sudo host/cell-firewall.sh install` | 10 |
| 2 | Yours | In System Settings, Users & Groups, add two **Standard** users: `p23factory` and `p23build`, each with its own password. Don't reuse yours. Switch fast user switching on | 10 |
| 3 | `p23factory` | Log in. Enrol **a finger that your own account does not use**. macOS allows three per user and five per Mac. Run `1-factory.sh`: it gets the code and the factory's own tools, makes the test key and starts the target | 25 |
| 4 | `p23build` | Switch, leaving the factory logged in. Enrol another finger, for the prompt tries. Run `2-build.sh` | 15 |
| 5 | Yours | Switch back and run `3-operator.sh`. It asks for your password once, only to read the `sudo` settings | 5 |
| 6 | All three | `4-prompts.sh`: the prompt tries. It tells you when to switch and when to touch. **Touch only when it says so** | 20 |
| 7 | `p23factory` | `5-confirm.sh`: three test confirmations, each started from your own account, so that the switch is timed. It also sends two notifications while you are in your own account. At its end it stops the target and starts the factory's own tests | 10 |
| 8 | Yours | Leave the factory in the background while its tests run. Nothing to do; about 20 minutes | 0 |
| 9 | `p23build`, then `p23factory` | `6-fix.sh`: hand one small fix over, read the difference, confirm it | 5 |
| 10 | Yours | When the report is in: `7-cleanup.sh`, then delete the two users in System Settings and choose to delete their home folders. Check the two names before you do | 5 |

If the fingers run out or a switch does something odd, stop and tell the build agent. Nothing here is urgent, and nothing real is at risk while the keys are throwaway.

## Measurements

| Id | What | How |
|---|---|---|
| M1 | The tries | For each try and attacker account: refused, got through or inconclusive, the exact error, and the twin's result. Before and after repairs. The baseline beside it |
| M2 | The writable scan | Every path the factory uses that another account can change, per account, before and after the factory has its own tools |
| M3 | The prompt | For each prompt try: did a prompt appear, in which session, what did it show, who got a signature, did the verifier accept it |
| M4 | Does the factory work there | `make p20-self-test` on Apple container in the factory's account, once, started in front and then left in the background, with `REQUIRE_HOST_FIREWALL=1`. It takes 14 to 17 minutes in P20's records. A second runtime started in the build account at the same time: do networks or ports collide? Podman, if present: one scripted cell |
| M5 | What it costs the operator | Seconds from leaving the operator's account to being back, for three confirmations, with P18's own reading time taken out. Did each notification appear, and where. If not, try one replacement: a small program in the operator's account that reads a fixed-form notice from the exchange folder |
| M6 | The way of a fix | One change from the build account as a git bundle in the exchange folder, read, confirmed and installed in the factory's account. Record each point where one account had to trust a file of the other |
| M7 | Setup | Miguel's minutes and the disk space for the two accounts, steps 2 to 4 |

**Why a bundle in M6.** Fetching from a repository folder that another account owns lets that folder's git configuration run in yours, and git refuses it by default. Don't switch that check off. A bundle is a plain file. A real factory would use the git host.

One machine, one macOS version and one run each. A "got through" is proof. A "refused" says that these tries failed, not that none can work.

## Guesses P23 settles

| Id | Guess | Value before the run | Measured by |
|---|---|---|---|
| G79 | The factory's own account works with the runtimes, the firewall rule, notifications and the presence key | Yes. I now expect no for notifications | M3, M4, M5 |
| G111 | Extra time per confirmation for switching accounts and back | Under 60 seconds | M5 |
| G112 | Extra setup time for both accounts on one machine | Under 45 minutes | M7 |
| G113 | The factory keeps working, cells included, while its session is in the background | Yes | M4 |
| G114 | From an administrator account, an agent reaches the factory's keys only with a password or a touch | Yes | M1, try 6 |
| G115 | Container runtimes in two accounts do not disturb each other | Yes | M4 |

## Done when

- `make p23` runs everything that needs no operator, the baseline included.
- Miguel's steps 1 to 9 have run, or the report says which did not and why.
- M1 to M7 have signed records, or a line saying why not.
- Every hypothesis has an answer: held, did not hold, or not measured.
- The suites of earlier prototypes pass after the gateway change.
- The pull request lists each change to shared code with its reason, and starts with the row of the decision table that applies.

## Report back with

1. The row of the decision table, for each of the two accounts.
2. The table of tries: baseline, first round, after repairs.
3. The setup that made them fail, as a short list a stranger could follow: folder modes, tools, tokens, account types. This becomes the text of the setup step.
4. Must the operator's own account be a standard one if agents run in it?
5. Can anything in another account get, spoil or confuse a factory touch? Is a finger of its own worth it?
6. What the operator loses: seconds per confirmation, notifications, a second login after a restart.
7. What stays open. At least: a fault in the shared kernel, someone who knows the operator's password, and a merge signed by the factory itself after it was tricked.
8. The final list of tries, for steps 5 and 7 of the guide.

## What P23 does not do

- No real keys, no real state, no git host.
- No factory without a logged-in session. If M4 shows that a background session doesn't work, say so and stop there.
- No second operator, no second machine and no Linux.
- No real agent in the build account. A script tries harder and costs nothing.
- No proof against faults in macOS.

## For the design docs, after P23

Nothing is edited now. These come from writing this brief:

- Chapter 3: the gateway and the broker ask for a cell's token, and the address is only a second check.
- Chapter 3: a seventh try, taking the factory's port, and the writable scan as part of the second.
- Chapter 3: "can read nothing of the factory's" needs a closed home folder and tools the factory owns, stated as setup.
- Chapter 2: whether K1 and S3 leave the list of paths without a control.
- Build guide: the factory's account as a step before step 3, if it passes. Steps 5 and 7 with the final tries.
- Guesses: G79 and G111 to G115.

## Checked while writing this brief

- The blueprint at `19319ee` (PR 15), the code and records on `main` as contained in it, and P18's measurement records of 18 and 20 December.
- The gateway answering loopback without a token: run on Linux with the repository's own gateway and fake provider. The broker uses the same address check, by reading.
- Numbers: the last decision record on any branch is 0221, and PR 15's register ends at G110.
- Apple container registers its services for the logged-in user (`ServiceManager.swift` on its `main` branch, 31 December 2026). So each account should have its own set. Not tried.
- Fingerprint limits: [Apple's Touch ID page](https://support.apple.com/guide/mac-help/use-touch-id-mchl16fbf90a/mac). One finger in two accounts is [reported as unreliable](https://flaviocopes.com/macos-touch-id-user-switching/), by one author.
- Default file modes: [Eclectic Light](https://eclecticlight.co/2025/09/05/how-umask-determines-permissions/). Home folders: the [CIS benchmark for macOS 12](https://www.tenable.com/audits/items/CIS_Apple_macOS_12.0_Monterey_v4.0.0_L1.audit:da3f5b54f52fa5be1eb1f2bbc291c7c0), older than this Mac's version.
- Background sessions go on running: [Eclectic Light](https://eclecticlight.co/2023/03/22/fast-user-switching-how-it-works-and-when-to-use-it).
- **Not checked, because I have no Mac:** everything else about macOS 27 across accounts. That is what the prototype is for.
