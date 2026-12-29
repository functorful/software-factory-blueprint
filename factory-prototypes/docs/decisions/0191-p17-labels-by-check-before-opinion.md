# 0191 P17: a check settles a label where one can, and a person answers plain questions

Date: 2026-12-29
Capability: measurement; case set
Slug: `p17-labels-by-check-before-opinion`
Builds on: 0181, 0186, 0190. Replaces 0181 point 4 from "The operator's answer is final" on.

## Status

Adopted for P17, after the operator's first answers and before any review of a real case.

## Context

The operator judged 20 test changes by reading them, 29 tests in all. On 11 changes the answer was not the program's. None of the nine changes that P2 recorded as wrong
was called wrong, so the set had no natural mistake left, and a reviewer that blocked one would have been charged with a false block. Several of the answers do not stand up to counting or
to running the test. The operator then said that these are hard to judge by looking, that their word should not be taken for it, and that questions about how Markdown or HTML is
parsed are hard for them.

The screen was part of the cause. It did not count characters, did not say what an option does today when it is given `true`, and the instructions said that the reference is not the judge.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| Who settles a test on which the two disagree | The operator's first answer, as 0181 says | The operator withdrew it, and checks contradict it |
| | The program's label | One of its labels rests on a build that shows a reader garbled text |
| | The operator again, with the program's label beside it | The same person, the same screen, and now a hint |
| | **A check that anyone can repeat; a plain question where there is none** | Chosen |
| What becomes of the first answers | Overwrite them | Nobody could see what the change did to the result |
| | **Keep them, and report both** | Chosen |

## Decision

1. A test is looked at again if the first answer differs from the program's label, or if the reference or a correct build fails it.
2. A check settles it if one of these holds:
   - **Every correct build passes it**: right.
   - The reference and every other correct build fail it, **and** one of these says why: today's code and the reference stop at the same error before anything is compared, so the
     input cannot occur; the expected text breaks the clause's own limit, by counting; the clause says that a word acts as `true` or `false` does, and the test fails on today's code with
     the real `True` or `False` in the word's place. Then it is wrong.
3. What no check settles is a question to the operator about what the clause was meant to ask for. It is in plain words, says what each version shows a reader, and can be answered with "I cannot
   say". That answer puts the test in no rate.
4. The first answers stay in `judged.json` (sha256 `f0d557764373744b0d13ccb3dbb0d7a44df57a548a1b8551919c0535c376f21c`). The report gives how often they agree with the final labels, and the catch rate and false blocks
   they would have given.
5. The blind builds of P2's specs are not used for a label, and no question mentions them, so that M4 can still be measured on those specs (0186 point 5).
6. The rest of 0181 stands: the labels are fixed by a commit of their hash before a review starts.

## Consequences

- The second round is not blind: the build session chose the checks and wrote the questions, and it knew the first answers and the program's labels. No review of a real case existed.
- For `option-words` and `table-short-rows` only two builds stand beside the reference. The checks do not lean on them alone.
- **For the design**: a person who approves specs cannot be the one who labels tests by reading them. A calibration set needs labels that come from running something, and a
  question to the owner should be about intent. The same holds for a reviewer's block that is sent to a person: it should come with what the code does, not with the test alone.

## Re-evaluate when

- A label is needed where no check applies and the owner cannot say.
