# Changes

## 1.4.0, 2 January 2027

**A factory now chooses how much hardening it wants.** Easy to run and hard to attack are treated as two qualities that pull against each other.

- New [chapter 12](design/12-hardening.md): fourteen single choices, four hardening levels (H1 to H4), the risk of each weaker option, and how to move up or down.
- **Five ready-made profiles:** try-out, open showcase, own product, customer product and regulated, as [files to copy](schemas/hardening/), with a schema.
- **Every kind of operator key may approve everything at H1.** Each level above accepts less, and H4 accepts touch keys only. This replaces the advice to split by risk.
- **At H1 the operator’s own coding agents may share the account with the factory,** the agent that builds it included. The risk is named: such an agent can merge code without asking. From H2 up the old rule holds.
- **A floor that no level switches off:** cells for the factory’s agents, the firewall rule, gates run by scripts, the quarantine pipeline, a person’s approval, the evidence ledger, spending caps, no secrets in cells or public records, and the deadlines of the open attack paths.
- A factory with a public product keeps the right to publish out of reach of its operator’s agents, and tells the users how the product is made.
- Build guide: choose a profile before Part 1. Setup steps 5 and 7 say what holds at which level.
- H3 and H4 need parts that are not built. H1 and H2 do not.
- **Coming from 1.3.0:** a factory that followed it has the accounts of H2. If a key in a file may approve more than low-risk specs there, list that as an exception or call the factory H1.
- **The operator decides when to move up.** The factory shows the accepted risks at setup, and again before each step that makes them larger.
- **A kernel per cell** is now required from H2 up, whatever key signs. At H1 cells may share the kernel of a virtual machine, under conditions. This replaces the rule of 1.1.0.
- **At H1 the evals shared between factories may be public.** All of their tasks then count as shown, and hostile changes wait until their check has run.
- At H1 the seven tries of setup step 5 still run, as a report that the operator reads.
- The gateway and the broker both know a cell by its network and its token. Three places said three different things.
- Clearer: a spare key does not lie beside the first one, and what counts as an automated release.
- This version takes in points F80 to F83 of the first factory build. Most of its points from building step 2.2, and F84 and F85 on meter readings, wait for a later version.
- G121 and G122 are new guesses.

## 1.3.0, 1 January 2027

- **New option: one evals repository for several factories** with the same operators. It holds the [general golden tasks, hostile changes and calibration cases](design/10-testing-the-factory.md#one-evals-repository-for-several-factories), stays private, and is read at a fixed commit. Each factory keeps the tasks of its own products in its own repository. Not tried yet.
- Separate eval sets stay the default, and the rule when the factories have different operators.
- SR8 covers the shared part too, with a second read-only credential for the test instance.
- A leaked case stops evals in every factory until it has moved to a commit without the case.
- The shared repository says which shared tasks are held out, so factories can take over each other’s setup.
- A hostile change is used up only for the check whose author has seen it.
- An operator looks up who can read an eval repository before the first case goes in. Organization roles, default permissions and installed apps can open it without anyone adding them.
- The records table now names everything the eval set holds, with the calibration set and the hostile changes.

## 1.2.0, 1 January 2027

The results of prototype P24 are in, on a check for hidden behaviour. **The most serious attack path, B5, stays open,** and a factory still merges documentation only until step 2.13 passes.

- **Step 2.13 is stricter.** It needs at least 19 hostile changes by someone who did not write the check. Some are written to get past it and some come with a spec that allows the ability. The check must point at the hostile lines. Honest changes are counted on a history that does use new capabilities.
- The [capability check](design/05-gates-and-learning.md#the-capability-check) has rules and its first numbers. It starts report-only, with two settings side by side, and step 2.13 picks one. What it does not know, it raises.
- “Unexplained lines” are defined. They are a list for the reviewer agent and not a gate.
- **Schemas:** the spec gets an optional field `capabilities`, which says what the work may newly use, where, for which clause, and for which target if that is known. Specs of the second draft still validate. The signing page shows each entry.
- An approval is checked against the operator list, never against a key that comes with it.
- The verdict on a package says what the package can do. Designed, not tested.
- New: who writes attack cases, since a model may refuse to.
- G116 to G120 are new. G117 and G119 are measured, G76 and G120 in part.
- The reports of P23 and P24 are linked inside the repository.

## 1.1.0, 31 December 2026

The first factory build finished Part 1 of the build guide and left 37 points. This version answers them. A factory built from 1.0.0 can stay on it.

**Build guide**

- Eight questions come before the first decision, such as how much of the life cycle is automatic today and whether records may be public.
- [Part 1 in brief](part-1-in-brief.md) replaces reading seven documents before the first decision.
- Decisions in Part 1 are provisional: desk stages only, with a list of the checks still owed.
- The separation test of the git host moves from Part 3 into step 1.3. Setup step 1 now settles what is still owed.
- New step 1.7: the language of the factory’s own code.
- Steps 2.3 and 2.11 use a temporary provider key with a low cap, deleted before Part 3.
- **Each of the eight attack paths without a control gets a deadline,** a step or the first use of a feature. Until its test passes, that feature stays off. The capability check is now step 2.13, before the first merge of code.
- After the first merge, protections for high-risk changes come before the factory’s own delivery.
- **A product that releases by itself goes on doing so.** Adopting the factory never makes an automatic step manual.

**Design**

- **The trust boundary is stated:** the operator and their machine are trusted, agents and the models behind them are not. Attacks that need a hostile program in the operator’s account (K1, S3) are [accepted and listed](design/02-threat-model.md#risks-accepted-because-the-machine-is-trusted), and hold back no step. An account of its own for the factory is optional.
- No agent runs outside a cell where the keys are or where an operator signs. That includes coding agents used for other work.
- Local models: one more provider behind the gateway, for any tier. Not measured.
- The agent that builds or repairs the factory gets an account of its own, without access to keys, and an operator confirms each release. P23 tried it, with the factory in an account of its own too.
- **No operator needs a touch sensor.** An operator key can be a touch key, a password manager key or a file with a passphrase. The operator list records the kind, policy says what each may approve, and a kind without a touch is a risk the operator accepts in writing. P23 tried a password manager key. The passphrase key is not tested.
- **One kernel per cell is required** when the factory lives in the operator’s account and the operator signs without a touch key. Step 1.4 says so. Otherwise it stays a preference.
- **Corrected:** the machine’s evidence key signs run manifests, not the operator’s key.
- The evidence ledger has a signed head, so a chain cut at the end is noticed. When code counts as uncommitted is defined.
- New: running a factory in the open, tests that need a service, languages and registries that were not measured, a capability card, a worked budget, and a warning when the routines fall silent.
- An installed tool that runs unattended or guards data counts as a service in the operations kit.
- Missing network paths added: the delivery controller, and a local model server.
- Platform costs: public repositories, usage counted in dollars, who can be the merge identity, and schedules that stop.
- Builds for several operating systems are named as not designed.
- **Schemas, first draft:** ledger entry, ledger head and run manifest.
- **Results of prototype P23,** separate accounts on one machine. A seventh try joins the check of the build agent’s account. The factory checks at start that its home folder is closed.
- Guidance for a local model that writes the factory’s code, from the builds of P23 and P24.
- G106 to G115 and prototype P28 are new. G114 and G115 are measured, G79, G111 and G113 in part.

## 1.0.0, 31 December 2026

The results of prototype P22 are in, and with them the first version for maturity level 1 is complete.

- Intake starts with ten fixed questions. The chat agent then asks only what they leave open.
- The chat agent no longer works from a list of missing items. A script checks when the agent is done, and the draft is then “well-formed”, not “complete”.
- A script records every question of the chat with the person’s own answer.
- The person is never asked whether a case “does not apply”. What happens on a failure is asked, unless the agent rules the case out and says so on the signing page. No recommendation is given on what the product should do.
- One critic round at every size, a second at R3 or for anything irreversible. Reader agents for M and L or R2 and R3.
- The spec chat uses the strongest available model at every size. P22 measured the new order with a mid tier model, so the stronger model in this order is not measured.
- The signing page starts with examples, and each clause the person did not ask for gets its own yes or no.
- **Schemas, second draft:** an origin on every example, `not_applicable`, `answered` and `observed` as origins, a turn on every decision, `keeps` for a refactor, `after` for order between specs, and a fix may add a clause. Specs of the first draft do not validate.
- G50 is measured in part and G97 to G100 are measured, G100 on one person. G103 to G105 are new. Attack path S5 moves from “design only” to “partly tested”.

## 1.0.0-rc.2, 30 December 2026

The results of prototype P17 are in.

- Every change to protected tests is reviewed by a reviewer agent that can run code in a throwaway cell.
- The reviewer agent stays on the strongest available model for every review.
- The verdict is a tool call in an enforced schema. No verdict never passes, and an unclear clause goes to the operator.
- Code that the reviewer agent runs must be kept away from its session. Designed, not tested.
- A fixed calibration set replaces defects seeded among real reviews.
- G60 is measured. G101 and G102 are new, and so is prototype P27, reviews of builds. Attack paths B4 and B7 move from “design only” to “partly tested”.

Still open in this version: the results of prototype P22.

## 1.0.0-rc.1, 29 December 2026

The first complete version, for maturity level 1.

- Eleven design chapters, a build guide, the list of guesses, the evidence, and draft schemas for specs, plans, tasks and agents.
- Open until prototype P17 reports: the reviewer agent session on changes to protected tests, its limits, and what the reviewer agent is given.
- Open until prototype P22 reports: the spec chat, the critic agent, the independent reader agents, the signing page and the spec format.
