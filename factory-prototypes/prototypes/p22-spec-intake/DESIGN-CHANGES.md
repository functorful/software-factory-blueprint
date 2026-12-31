# P22: proposed changes to the design docs

**Status: decided on 30 December 2026, 1 and 9 by Miguel and the others by the design session** ([decisions](#decisions)). No design doc has been changed from here. Numbers come from
[the summary](../../docs/measurements/p22-spec-intake/SUMMARY.md) and carry its conditions: twelve small ideas, a small model in the person's place, one author.
All are for the intake doc unless a line says otherwise.

| # | Proposal | Evidence |
|---|---|---|
| 1 | Start with the form's ten questions, then let the chat ask what is still open | They cost almost nothing and gain with a talkative person. **Run as a whole on 31 Dec 2026:** 85 %, twelve of twelve well-formed |
| 2 | The list of missing items is a check, not a guide, and "complete" gets another name | "Complete": strong for this material. The list as a guide: fair |
| 3 | An example the person did not see is marked as such | One real chat, seen clearly |
| 4 | "Does not apply" is never put to the person in those words | Both real chats |
| 5 | One critic round with the rule on exact form, then readers | Fair; the order was not varied |
| 6 | No recommendation where the answer changes what the product does | Weak: one answer in one real chat |
| 7 | "Said" shows its quote beside the clause, and needs a second look when the clause says more | Fair |
| 8 | The signing page starts with examples and sets apart what adds behaviour | One person |
| 9 | A lighter path for XS and S | Strong on cost. **Run on 31 Dec 2026:** $0.29 a spec |
| 10 | Schema changes | From the free checks and the run |

**1 and 2 rest largely on one effect.** The form's 11 points are against the chat with the list. Against T3 without the list the form is ahead by 3 [−4, +11], which is no difference that this run can show.

## Decisions

| # | Decision | What the design will say |
|---|---|---|
| 1 | Accepted by Miguel | The ten questions come first, then the chat asks what is still open. The questions cost almost nothing and gain when a person volunteers more |
| 2 | Accepted | The agent does not see the list while it asks. The script checks when the agent says it is done. The status is "well-formed" |
| 3 | Accepted | Every example has an origin. Those nobody confirmed stand together on the page. "I don't understand" leaves the item open |
| 4 | Accepted, changed | The agent asks about a concrete situation. What it rules out by itself is on the signing page as its own assumption. The question is replaced, not dropped |
| 5 | Accepted | One critic round with the rule on exact form, at every size. A second only at R3 or for something irreversible. Readers for M and L, or R2 and R3, without the code |
| 6 | Accepted, changed | Two concrete results, no recommendation. The person may answer "you choose", and the clause is then marked as proposed. Stays a guess |
| 7 | Accepted | The critic may lower a label from said to proposed and never raise it. Not measured |
| 8 | Accepted | Examples first. Each clause marked as proposed gets its own yes or no, then one signature. The script picks these clauses by their origin |
| 9 | Accepted by Miguel | For XS and S: T2 writes, one critic round, no readers. It changes "a capable agent" |
| 10 | Accepted in part | All but paths in a spec: the component map turns names into paths, so that no chat agent sets a scope. A fix whose behaviour no clause covers may add that clause, shown as proposed |
| From review | Accepted | The script writes a decision, not the agent. It copies the recommendation the person accepted, or the person's own answer |
| 11 | Accepted by Miguel on 31 December 2026 | The script records every answer to a chat question as a decision. The agent does not have to ask for it. Not tried in a run |
| No product spec | Accepted as a guess | Clauses are written area by area from what the code does, marked "observed". Only those a change touches are confirmed |

The sections below are the proposals as they were made, with the numbers corrected after review.

## 1. The form first, then the chat

**Seen.** Ten fixed questions recovered 84 %, the designed chat 74 %, the same chat without the list 81 %. The form did not win by asking better: it brought out 57 % of the facts, the chats 53 % and 63 %.
What speaks for it is that its questions cost almost nothing, and that it brings out 72 % when a broad question earns two facts.
**Proposed.** The first turn of every intake is the ten questions, on one page, with "skip" allowed. The chat then asks only what the answers leave open.
**Against it.** The form left five of twelve specs unfinished by the script's rules, so it does not replace the chat. New behaviour of size M or more was not tested apart.

**Corrected on 31 December 2026, after the order ran as a whole** ([summary, section 11](../../docs/measurements/p22-spec-intake/SUMMARY.md#11-the-new-order-run-as-a-whole)).
- It recovers 85 % [77, 92] with one critic round, and all twelve specs are well-formed. By the rule fixed before the run it is adopted.
- **The gain over the form alone is that specs get finished, not that more is found:** +1 point [−6, +9].
- **The chat adds less than this proposal says.** The form brought out 54 facts, the chat 13, the follow-up 1. For four of twelve ideas the chat asked nothing.
- **It fails the rule on wrong answers** as scored, 8 of 95 where 4 are allowed. Six of the eight are the scorer's. The two real ones are things the agent settled without asking.

## 2. The list is a check

**Seen.** With the list, chats end sooner and recover 2 and 7 points less [−11, +7] and [−14, 0]. This is largely the same effect as the form's lead in proposal 1. 26 % of the requirements were missing or wrong in specs called complete.
**Proposed.** The agent does not see the list while it asks. The script checks when the agent says that it is done. The status is called "well-formed" and not "complete", and at least one critic round is
required at every size.

## 3. Examples the person did not see

**Seen.** Miguel twice did not understand a question. The agent then wrote seven examples itself, and the script's list was empty.
**Proposed.** Every example gets an origin, like a clause. An example that nobody has confirmed stays on the list, or stands on the signing page under "nobody has looked at these".
"I don't understand" is an answer of its own: the item stays open.

## 4. No "does not apply" for the person

**Seen.** The only complaint after both chats. A clean spec of five clauses has about 17 such lines.
**Proposed.** The agent marks these itself, and the critic checks them. The person is asked only where a failure or misuse has a consequence they can picture, as a question about that consequence.

## 5. One critic round, then readers

**Seen.** Round one adds 6 points, round two 2, the readers 5 more. The rule "ask for the exact form when an example only describes it" catches 5 of 5 such faults against 1 of 5 without it.
**Proposed.** Keep the rule. One round, then three readers whose answers a small model compares. No code for the readers. A second round only where the risk is high.
**The answer to P2's question.** Today's design without the rule would have missed `option-words`. With it the critic catches it, and four copies of the fault elsewhere.
**Not solved.** A missing example that decides between two readings was caught in 1 of 4 by the critic, and in 2 of 4 with readers compared by the small model.

## 6. Recommendations

**Seen.** Miguel agreed once with a recommendation that contradicts his card. The easy answer to a recommendation is yes, and only the stand-in checks it against what is wanted.
**Proposed.** Where the answer changes what the product does, the agent shows two concrete results and no recommendation. An accepted recommendation keeps its label "proposed, and accepted" on the page.

## 7. "Said"

**Seen.** 6 of 51 quotes in the designed chat do not support their clause. All are true quotes.
**Proposed.** The page shows the quote beside the clause. The critic gets one more question: does this quote ask for this? If not, the script turns the label into "proposed".

## 8. The signing page

**Seen.** The first layout was given up. In the second, 3 of 4 planted clauses were seen; the one that passed was marked "proposed" and fitted the subject.
**Proposed.** One ordinary example for each rule, then the rules, then all examples. Clauses that add an output or a behaviour not named in the person's words come first, each with its own yes or no.
A single approval for the whole page let one through.

## 9. A lighter path for XS and S

**Seen.** Intake costs $0.86 to $2.17, building the same kind of spec $0.09 to $0.21. T2 writes a spec for 25 to 37 % of T3's price and recovers about as much.

| Size and risk | Checks | About |
|---|---|---|
| XS and S, low risk | The form's questions, a T2 chat that writes the spec, script, one critic round, signature | $0.55 |
| M, or a contract others rely on | The same, then readers | $1.00 |
| High risk, or anything that cannot be undone | The same with a second critic round | $1.45 |

The brief's rule for this result drops the critic at XS and S. H3 asks for it at every size. This table follows H3. Prices are added up from the parts; no such path was run.

**Corrected on 31 December 2026.** The first row was run on twelve ideas, without the signature: **$0.29 a spec** [0.27, 0.31] and not $0.55. The guess was too high because T2 also does the follow-up, where P22 had paid T3.
The rows for M and high risk were not run, and their prices still come from T3's follow-ups: they are likely too high as well. Building the same kind of spec costs $0.09 to $0.21, so intake still costs more than the build.

## After the run of the whole order

Two proposals from 31 December 2026. Miguel accepted 11 the same day; 12 is not decided.

| # | Proposal | Seen |
|---|---|---|
| 11 | The script records every answer to a chat question as a decision, without waiting for the agent to ask for it | No T2 agent recorded one in twelve specs. A rule that depends on the agent's call is then never used, and the signing page has no decisions to show |
| 12 | What the agent settles about a failure is put to the person as a question about that situation, before the spec is well-formed | One of the two real errors. The agent chose what happens on a failure and asked nothing. The person sees the clause as `proposed` on the page, where one of four planted clauses got through. Weak: one case |

## 10. Schemas

| File | Change |
|---|---|
| `spec.schema.json` | `not_applicable` on a clause: case, reason, the turn that confirmed it |
|  | An origin on each example (proposal 3) |
|  | A `fix` without an accepted clause to restore: a way to say which behaviour is meant |
|  | A `refactor` has no clauses: a field for what must stay the same, where scripts look |
|  | Fields for the order between specs and for paths a task may touch |
| `plan.schema.json` | The script fills in the spec's id and hash, the base and the version. An agent never copies them |
| The worked example | It fails the rule that every kind of case has an example or a confirmed "does not apply" |

**What the form script cannot see:** a requirement nobody mentioned, a true quote about something else, an example written only to fill a gap, and two clauses that disagree.

## A code base without a product spec

P2's eight specs show the problem: there was nothing to restore, contradict or protect. Proposed: do not write a whole product spec first. When a spec touches an area, a session writes that area's
accepted clauses from what the code does, checked by running it, and the person confirms only the ones the change touches. The rest stay marked "observed". This was not tried.

## Other design docs

- **Cost model:** G97 to G100 and G50, with values in section 9 of the summary. For small work intake costs more than the build. The prices are those of M8 as signed again (0218).
- **Gates and loop:** nothing. **Planning:** fixed patterns for small work; a planner is still to be measured from size M.
