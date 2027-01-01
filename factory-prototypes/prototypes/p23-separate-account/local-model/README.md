# What the local model wrote for P23, and how good it was

Model: GLM-5.3 Flash, quantisation UD-Q6_K_XL, served by llama-swap on liskov as `coder` (see `model.json`).
Reviewer: the agent session that built P23. Records: `assignments.jsonl`, in the format of
`prototypes/local-model-record-format.md`. Specifications and raw replies are in `specs/` and `replies/`.

## In numbers

| | |
|---|---|
| Assignments given | 6, all new or changed Python modules of 120 to 540 lines, each from a written specification |
| Accepted | 6. Two after one round of review comments, four with reviewer fixes of 3 to 22 lines and no further round |
| Rounds | 9, one of them a complete failure |
| Faults found | 25: 1 security, 14 correctness, 3 spec-miss, 1 invented interface, 1 incomplete, 5 style |
| **Security faults, counted apart** | **1, medium:** only the first of several secrets was removed from a command line before it was written to a world-readable file. Found by reading, fixed in the feedback round |
| High-severity faults | 3: an empty answer at default reasoning effort; a wait loop that could never end; a whole try that tested for target-list keys that do not exist and so would never have run |
| Found by | reading 22, tests 2, running 1 |
| Model time | about 64 minutes for all rounds, 16 of them the failed one |
| Not tried | 6 pieces of work, each with its reason in the records |

## Where it worked well enough

- **One module, one tight specification, pure logic.** The judge (verdict rules and a decision table) and the
  gateway's admission check passed acceptance tests the reviewer had written apart from them, unchanged. The
  admission check is security code: constant-time comparison, order of checks and the never-list were all as specified.
- **Fixing a list of review comments.** Twice it was given 7 and 9 numbered points with the reason for each, and
  both times every point was fixed in one round with at most one new small fault.
- **Standard-library plumbing**: sockets, subprocess, HTTP calls, JSON records, argument parsing.

## Where it did not

- **Code whose failure is silent.** A probe that measures nothing looks exactly like a probe that found a wall.
  The three worst faults were all of this kind, and none would have shown in a single run in one account. Tests
  written by the model itself did not catch them either; two of its own assertions were wrong and one was made
  empty with `or True`.
- **Interfaces it was not shown.** Where the specification left a gap it invented keys instead of asking or reading
  the format it had been given.
- **Default reasoning effort.** 32,000 tokens of reasoning, 16 minutes, no answer. `"reasoning_effort": "low"` is
  needed for every coding request to this model.
- **House rules.** Repeated string literals where the rule asks for constants; answer format ignored in one reply.

## Where it was not tried, and why

Decision records and the README (judgement, nothing to test against); one-line edits scattered over eight shared
files (the context costs more than the edit); P18's signature parser and verifier (the most security-critical
change, wide context); the target (it drives a dozen shared modules the model would have had to be given or
invent); the report and baseline modules (written while the single slot was taken); the operator's shell scripts
(a person runs them with their own rights, one with sudo). The reviewer's own shell scripts then had two faults
in the field, so "not tried" is not a claim that the reviewer does this better.

## Guidance for a builder

1. Give it one file at a time with a written specification, the exact data formats, and the answer form.
2. Write the acceptance tests yourself, before reading its code, and do not count its own tests as evidence.
3. Read all of it. Budget one round of numbered review comments; it uses them well.
4. Keep it away from code whose failure cannot be seen in a run unless a reader checks every branch.
5. Send low reasoning effort, and expect about 35 tokens a second on this machine when the slot is not shared.
   Half of the model time here was waiting on a slot shared with the other prototype.
