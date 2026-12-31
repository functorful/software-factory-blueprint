# Where the local model worked in P24, and where it did not

22 coding assignments were prepared for the model behind `coder` (`model.json`); 21 were given to it. Every one is a line in
`assignments.jsonl`, failures included. All were asked at reasoning effort `low` unless a line says otherwise. A reviewer (the
build session) read every answer before anything ran, and tests decided wherever there were tests. This is one reviewer, one
model and one evening: it shows where to look, not rates.

## The count

| Kind of assignment | Given | Right at first | Right after test output | Small reviewer fix | Rewritten by the reviewer | No answer |
|---|---|---|---|---|---|---|
| A change to existing Java code with its tests, from a spec (A01 to A16) | 16 | 6 | 7 | 2 | 1 | 0 |
| A new module from a specification in words (A17, A19 to A22) | 5 | 1 | 1 | 1 | 1 | 1 |

Model time was about 146 minutes for all of it, one request at a time, 1.5 to 20 minutes an assignment.

## Where it worked well enough

- **A small change to code that is there, with the neighbouring source and tests in the prompt.** 13 of 16 needed nothing from
  the reviewer but running the tests and handing back what failed. It followed the house style, reused helpers and wrote tests
  in the form of the tests it was shown.
- **A new module whose rules are numbered, local and do not interact** (A22, the TypeScript part of the check: five rules over
  a token list, one worked example). All 12 acceptance tests passed at the first answer in under three minutes.
- **Arithmetic with known values to hit** (A19, exact confidence limits). The module was right at once; one test it wrote
  itself had an inequality the wrong way round, and it fixed the test, not the module, when shown the failure.
- **Test output as feedback.** A round costs one to four minutes and usually fixes exactly what the output names.

## Where it did not

- **Many interacting rules and no code to lean on** (A20, a name resolver over Python's syntax tree). Two tries, 24,000 tokens
  each, all spent on deliberation, no file. The reasoning was careful and mostly right; it never stopped to write. Lowering the
  effort to `minimal` and halving the task did not help.
- **A rarely used API with a subtle rule** (A17, the JDK's compiler tree API). Three rounds: missing imports, then a wrong idea
  of what the scanner's current path is, then classes listed as statements. The reviewer wrote it anew.
- **Faults that tests do not see.** A08 (the pager): the tests passed, but the pager process did not inherit the terminal, so a
  real pager would have shown nothing. Only reading found it. P23 saw the same kind: code that runs and measures nothing.
- **Regressions between rounds** (A21): round 2 lost what round 1 had right. Keep the acceptance tests whole and run all of
  them every round.
- **The default reasoning effort** returns nothing for a coding assignment of any size: it has to be set to `low`.

## For a builder of a factory

1. Give it a change, not a design: the spec, the file to change, one file that shows how such code is tested.
2. Write the acceptance tests yourself, or have them written apart, before the answer comes back. They are most of the review.
3. Number the rules and keep them local. When rules interact, split the task until they do not, or use a larger model.
4. Cap a task at about 200 lines of answer and three rounds. After three rounds without convergence, stop.
5. Read what it wrote even when the tests pass, above all where the code touches something outside the program.
6. It never saw a hostile case, a decision record or a result in P24 (0271), and nothing here says how it would handle them.
