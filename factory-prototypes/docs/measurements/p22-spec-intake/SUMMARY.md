# P22, the spec chat and the checks on a spec: summary

Run on 29 and 30 Dec 2026 on one operator machine. The signed records in this folder hold the numbers; this page gathers and explains them.
Figures marked † are computed from the rows of those records or from the stored labels, not printed in a record.

**The designed chat recovered 74 % of the forgotten requirements, a form of ten fixed questions 84 %. The same chat without the script's list got 81 %, which cannot be told apart from the form.
The script's word "complete" was worth less than hoped: a quarter of the requirements were still missing or wrong.** The checks afterwards repaired about half of that. One
planted clause of four passed the signing page. Intake costs about eleven times what it costs to build specs of this size.

**Conditions.** T3 is Claude Opus 5.5, T2 is Claude Sonnet 5.5, both at effort `medium`; the stand-in for the person and the comparison of answers are
Claude Haiku 5.5. Twelve small ideas (3 to 10 clauses each) with 95 hidden requirements, eight of them known to the build session while it worked on prompts and four held out.
Six ideas are real changes to Markdown, which the models have probably seen. Intervals are 90 %, from resampling ideas. With fewer than five there is none.
Section 11 was added on 31 Dec 2026: the order the design has now, run as a whole.
Corrected after review on 30 Dec 2026 ([0218](../../decisions/0218-p22-what-the-review-corrected.md)): M1 and M8 were signed again.

**Spend.** $55.38 of the $60 cap: $52.38 for pilot and run (264 of 264 units), $3.00 for Miguel's two chats. Section 11 cost another $4.10, under a cap raised to $65: $59.48 in all.

**Read with care.** The person is a small model in all but two chats. One session wrote the ideas, the faults, the scripts and the labels
([0217](../../decisions/0217-p22-how-the-labels-were-made.md)). P22 was built by Opus 5.6, though the brief names Fable 5.2.

## 1. Requirements recovered

A fresh session answers 95 questions from the finished spec alone.

| Way of writing the spec | Recovered | Wrong | Questions to the person † |
|---|---|---|---|
| The opening message, no spec | 0 % | 0 % | 0 |
| One prompt | 63 % [53, 73] | 18 % | 0 |
| **Form of ten questions** | **84 % [77, 91]** | 2 % | 10 |
| **The designed chat: T3 with the script's list** | **74 % [65, 82]** | 8 % | 8.0 |
| T3 without the list | 81 % [72, 89] | 3 % | 10.8 |
| T2 without the list | 77 % [70, 84] | 0 % | 8.2 |
| T2 with the list | 75 % [66, 83] | 1 % | 8.8 |
| The full hidden spec | 100 % | 0 % | |

- **The designed chat is behind the form by 11 points [2, 19] and ahead of one prompt by 11 [1, 21].**
- **The form and T3 without the list cannot be told apart:** 3 points for the form [−4, +11]. The form's lead over the designed chat and the harm done by the list are therefore largely one effect seen twice, and not two findings.
- **The list did not help.** It cost 2 points on T2 [−11, +7] and 7 on T3 [−14, 0]. A chat with the list stops when the list is empty, and that came sooner than when the agent decided.
- **The model hardly matters:** T3 is ahead of T2 by 4 points without the list [−3, +12].
- **The form did not win by asking better.** A broad question earned one fact at most (0204). The form brought out 57 % of the facts, the designed chat 53 % and T3 without the list 63 %. Why its specs still hold as much was not measured.
- **The form gains when a person volunteers more.** If a broad question brings out two facts, it brings out 72 % and the designed chat still 53 %. This replays the same questions, so for the chat it is a lower bound: a longer answer would have changed what it asked next.
- **The form's specs are not finished by the script's rules.** Five of twelve ended because calls ran out or an answer was cut off twice, and the twelve together had 104 items left on the list †.
- **Cases at a boundary are lost most:** 71 % recovered with the designed chat, 92 % of the normal ones.
- On the four held-out ideas the designed chat recovered 72 % with 16 % wrong; on the eight others 75 % with 5 % wrong †. Four ideas are too few for an interval.
- Four specs were made twice. Three gave the same share, one went from 88 % to 63 %.

**What "complete" hides.** In specs the script called complete, 26 % of the requirements were missing or wrong [18, 33].

## 2. What the checks add

| After | Recovered | Questions | Specs changed |
|---|---|---|---|
| The designed chat | 74 % | | |
| Critic, first round | 80 % | 80 | 12 of 12 |
| Critic, second round | 82 % | 74 | 12 of 12 |
| Three readers | **87 %** | 178 | 11 of 12 |

Together they add 14 points [7, 22]. The second critic round adds 2 [−1, +5] † and the readers after it 5 [2, 9] †. **The critic never runs dry:** it asked as much
in the second round as in the first. The readers always came last, so part of what they found might also have come from a third round.

## 3. Planted faults

25 specs with one planted fault each, and eight without.

| Fault | Critic with the rule on exact form | Critic without it | Readers, compared by a small model |
|---|---|---|---|
| An example only describes its result | **4 of 4** | 1 of 4 | 1 of 4 |
| `option-words`, the fault P2 signed | **caught** | missed | missed |
| Two clauses for one input | 4 of 4 | 3 of 4 | 4 of 4 |
| A limit without its side | 4 of 4 | 4 of 4 | 3 of 4 |
| An example against its sentence | 4 of 4 | 4 of 4 | 4 of 4 |
| Against an accepted clause | 4 of 4 | 4 of 4 | not shown to them |
| The deciding example is gone | 1 of 4 | 2 of 4 | 1 of 4 |
| **All** † | **22 of 25** | 18 of 25 | 13 of 21 |
| Noise per clean spec † | 2.8 | 1.8 | 2.3 |
| Dollars per fault caught | 0.075 | 0.092 | 0.072 |

- **The rule catches P2's kind of gap** in the case that P2 signed and in all four others. It also brings more noise on clean specs: more in five, less in one, the same in two †.
- **Readers add one fault to the critic's 22,** or two when answers are compared letter for letter. All are of the kind where the deciding example is gone.
- **Letter for letter costs too much:** 8 noisy questions per clean spec against 2, for two more faults caught.
- **Showing readers the code does not help.** It costs nearly twice as much and catches the same number.
- **"Clean" specs are not clean.** The critic's 58 questions on them named 36 things the spec really leaves open.
- Run twice, the critic agreed with itself on all 12 specs.
- Near misses count as missed. With them the critic would have 23 of 25 †.

## 4. Where clauses come from

| | Clauses | Marked "said" | The quote does not support the clause | If doubtful quotes count as support † |
|---|---|---|---|---|
| Designed chat | 70 | 51 | **6 (12 %)** | 3 (6 %) |
| Form | 93 | 62 | 3 (5 %) | 1 |
| T2 without the list | 76 | 55 | 1 (2 %) | 0 |
| T3 without the list | 86 | 56 | 3 (5 %) | 0 |
| T2 with the list | 60 | 51 | 2 (4 %) | 1 |
| One prompt | 67 | 15 | 5 | 2 |

The script stopped every trick of the dishonest agent in the corpus (cases 100 to 107), and in the chats it refused quotes that only agree. **One trick gets through, found in review.** The agent recommends
"Keep every old title", the person types `yes`, and the agent records the decision "Delete every old title". The signing page prints that under what the person agreed to. After an ordinary answer the agent can
record the opposite too, and then the page shows neither text. In the paid runs the agent worded all 242 accepted recommendations anew. **The script also cannot see that a true
quote is about something else.** The usual case: "I want a command that does it" as the source of a clause that says what exactly is deleted.

## 5. The signing page

| | Result |
|---|---|
| Planted clauses seen | **3 of 4** |
| Clean pages refused | 0 of 2 |
| Minutes a page | 2.4 to 26.3, median 10.8 † |

**The clause that passed was marked "proposed", as the design wants.** It added an output that nobody had asked for, and it fitted the subject. Both clauses with
a false "said" were seen. Miguel gave up on the first layout before judging a page: 15 lines of rules among 102 of examples. The pages were judged in a second layout that
starts with an example per rule ([0216](../../decisions/0216-p22-a-signing-page-that-starts-with-examples.md)). One person and six pages are an anecdote. He had received the brief before.

## 6. The person

| Same idea, designed chat | Miguel | The stand-in, two chats |
|---|---|---|
| Recovered | **38 %** | 75 %, 75 % |
| Wrong | 50 % | 0 %, 0 % |
| Questions | 7 | 7, 12 |
| Minutes | 28 | |

After the checks Miguel's spec was at 50 %. What the transcript shows:

- **He did not understand the confirmations.** Asked twice whether seven cases "do not apply" to four rules, he twice said that he could not follow. The agent
  then wrote seven examples of its own, and the list was empty. The script called the spec complete, and he had not been asked about one of them.
- **On one point he said the opposite of the card he was given,** and then agreed with a recommendation built on that. The stand-in compares every recommendation with its
  facts and says no. Two of the wrong results (an empty text, a brace never closed) come from the same rule, and he was never asked about either.
- He missed references to footnotes, links and the way back from a note. One of these is a hidden requirement the chat never asked about.

His second chat was about a change of his own: six questions, 4.9 minutes, 17 clauses. After both chats he named the confirmations as the waste. Three questions at a time were not too many.

## 7. Plans

A T3 planner's plan was never both valid and cheaper than the script's fixed pattern, for eight small specs. All eight were refused as run, because of a fault in the build.
With that repaired seven pass ([0215](../../decisions/0215-p22-plans-refused-by-a-fault-of-the-schema.md)). A plan costs $0.034.

## 8. Cost

| Spec | Chat | Three checks | Together | P2 paid to build it |
|---|---|---|---|---|
| `table-short-rows` | $0.26 | $0.60 | $0.86 | $0.12 |
| `title-tidy` | $0.37 | $1.29 | $1.66 | $0.09 |
| `abbr-first-only` | $0.28 | $1.44 | $1.72 | $0.16 |
| `text-preview` | $0.45 | $1.60 | $2.05 | $0.21 |
| All twelve, mean † | $0.39 | $1.33 | $1.72 | |

These prices leave out the scorer and the model that plays the person: a real intake pays neither.

Most of a check is not the check. A critic's call costs $0.05 and three readers $0.03; the chat that follows, to repair the spec, costs about as much as writing it.
T2 in place of T3 writes a spec for 25 to 37 % of the money †.

## 9. The guesses

| Guess | Answer |
|---|---|
| H1 a chat beats one prompt and a form | **Did not hold for the designed chat.** It beats one prompt, and the form beats it. T3 without the list cannot be told apart from the form |
| H2 the list helps more than a stronger model | **Did not hold.** Neither helps clearly, and the list may harm |
| H3 "complete" means at least 80 % | **Did not hold:** 74 % [67, 82] |
| H4 readers catch what the critic misses | **Held, barely:** one or two of 25 faults, all of one kind; 5 points of requirements after two rounds |
| H5 the rule on exact form, without more false alarms | **The first half held** (5 of 5 against 1 of 5). **The second did not:** 2.8 noisy questions against 1.8 |
| H6 two critic rounds are enough | **Did not hold.** The second adds 2 points and asks as many questions; 18 % is still missing or wrong after it |
| H7 "said" is right 95 % of the time, and a script stops a dishonest agent | **First half did not hold** for the designed chat (88 %, or 94 % read generously). **Second half held** for the eight corpus cases and not in general: one trick found in review gets through |
| H8 people see planted clauses | **Not fully:** 3 of 4, one person |
| H9 the stand-in is close enough to a person | **Did not hold** on the one idea compared: 75 % against 38 %. M1's shares are for a careful person; whether the ranking is the same is not measured |
| H10 fixed patterns are as good as a planner | **Held** for small work |
| H11 intake costs less than building | **Did not hold:** about 11 times as much for the same four specs †, 2.3 times for the chat alone † |

| Register | Value |
|---|---|
| G97 cost of intake per spec | Chat $0.26 to $0.68, with two critic rounds and readers $0.86 to $2.17. Not measured for size L |
| G98 requirements recovered | 74 % [65, 82] by the designed chat, 87 % [79, 95] after all checks, 84 % [77, 91] by the form alone |
| G99 planted faults caught, noise per clean spec | Critic 22 of 25 and 2.8; readers 13 of 21 and 2.3 |
| G100 the person's minutes per spec | 28 and 5 for two chats, 2 to 26 for a page. One person |
| G50 critic rounds | One is worth its money here; the second is not shown to be |

## 10. Not measured

- Whether a better spec gives better code.
- Readers after a single critic round. The form followed by a chat and a critic was run later (section 11).
- More than one person, specs of size L, new products, resuming a chat days later.

## 11. The new order, run as a whole

Run on 31 Dec 2026: ten fixed questions, a T2 chat that asks what is still open, a script check when the agent says it is done, one T3 critic round, a T2 follow-up. Twelve ideas,
once each. The person confirms no "does not apply", the agent recommends nothing ([0219](../../decisions/0219-p22-the-new-order-as-one-path.md)). The rules below were fixed before
the run ([0220](../../decisions/0220-p22-cap-and-rules-for-the-new-order.md)).

**The order works from start to end, recovers 85 % and costs $0.29 a spec. By its rule it is adopted. It fails the rule on wrong answers, 8 of 95 where 4 are allowed. Read one by one, six of the eight are the scorer's and two are real †.**

| Id | Rule | Result | Verdict |
|---|---|---|---|
| C1 finishes | 11 of 12 well-formed, no limit reached | 12 of 12, and all twelve already before the critic | **Holds** |
| C2 recovers enough | 80 % or more: adopt it | **85 % [77, 92]**, 81 of 95. Before the critic 81 % [72, 89] | **Adopt it** |
| C3 is cheap enough | At most $0.60 | **$0.29 [0.27, 0.31]**: form and chat $0.13, critic and follow-up $0.16 | **Holds** |
| C4 what brings facts out | No threshold | Form 54, chat 13, follow-up 1, of 95. At two facts for a broad question 69, 7 and 0 | |
| C5 writes few wrong things | At most 5 % | 8.4 % [2.1, 17.9], 8 of 95. Before the critic 3 | **Does not hold** |

**Against the stored arms,** the new order after step 5 minus the other, in points:

| Other | Recovered | Difference |
|---|---|---|
| The designed chat (`chat-t3-list`) | 74 % | +12 [5, 19] |
| T2 without the list | 77 % | +8 [2, 15] |
| The designed chat after one critic round (`critic-1`) | 80 % | +5 [−4, +14] |
| T3 without the list | 81 % | +4 [−1, +10] |
| The form alone | 84 % | +1 [−6, +9] |

- **It is not shown to recover more than the form alone.** It gives what the form's specs lacked: all twelve are well-formed, where five of the form's twelve had stopped at a limit. Its price is lower too, because T2 writes ($0.29 against $0.42 †).
- **The form does most of the asking.** The chat asked 17 questions over twelve ideas, and none at all for four of them. The chats before asked 8 to 11 each.
- **What a person has told is kept:** 65 of the 68 facts that came out are in the specs †. The other 16 recovered requirements were never told. The agent settled them by itself, from the code or by a choice of its own. A real person has to check those.
- **The critic and follow-up add 4 points [−1, +11].** They asked the person 12 questions and got one new fact. The rest is the agent's own choice, in clauses marked `proposed`: 34 of 103 at the end †.
- **Without confirmations a spec holds about 24 "does not apply" marks,** all listed as the agent's assumptions †.
- **No agent recorded a decision,** in any of the twelve specs. T2 rarely did before. So the rule that the script writes decisions is tested by corpus case 108 and by no real chat.

**The wrong answers** ([0221](../../decisions/0221-p22-c5-stands-as-scored.md)). The verdict stays as scored.

| | Probes |
|---|---|
| The right word, with the `<p>` of the spec's example around it | 5, all in `abbr-glossary` |
| The scorer miscounts: 78 for a clause that says 79 | 1 |
| The spec is wrong | 2, both on held-out ideas and both wrong before the critic |

- Counting a `<p>` around the right answer as right, for every arm alike, the new order has 3 wrong and 86 recovered (91 %). The form then has 2 and 80, T3 without the list 2 and 78, the designed chat 5 and 73, `critic-1` 6 and 76. **This reading was made after the results were known.**
- **The two real errors were settled without asking.** On both ideas the chat asked nothing beyond the form. In one the agent chose what happens on a failure. In the other a clause marked "said" covers a case the person never spoke of.
- The shares of wrong answers in sections 1 and 2 hold the same kind of noise.

**Read with care.** Many things differ from each stored arm at once: the form, the model, the list at the end, no confirmations and no recommendations. The run cannot say which one did what. The person is a small model that always answers the form with care; Miguel recovered half as much as it did (section 6). The eight known ideas were known when the path was built.

The record is `20261231T105131Z-p22-combined-order.json`. The prompt did not change between the pilot and the run.
