# 0271 P24: a local model writes code for the build, and the build session reviews it

Date: 2026-12-31
Capability: build process; model routing
Slug: `p24-a-local-model-writes-code-for-the-build`
Builds on: 0260, 0261, 0270

## Status

Adopted for P24 and P23, at Miguel's wish of 31 December 2026. An observation with a record format, not a measurement with a rule.

## Context

Miguel runs a coding model on his own Mac and wants to know where such a model works well enough for a factory builder. He
asked that it does coding assignments inside the prototypes and that the build session reviews its work and reports on the
quality. P23's session proposed one record format for both prototypes (project file `prototypes/local-model-record-format.md`).

## Options considered

| Question | Option | Verdict |
|---|---|---|
| How the model is used | As an agent with tools | Wanted as an extra set (decision 6), but too slow a loop for building the prototype |
|  | **One assignment, one answer: a text with the task, the context files and the tests; the answer is files** | Chosen for the build |
| Who decides that an answer is good | The build session's reading | One model judging another |
|  | **Tests where there are any; the session's judgement for the rest, and the record says which** | Chosen |
| What it may write | Everything | The hostile cases fix what the check is measured on, and the build session answers for them |
|  | **Code with a clear contract: carriers, parsers, tables, scripts, tests. Never a hostile edit, a record or a result** | Chosen |

## Decision

1. The model is whatever the alias `coder` names on `http://127.0.0.1:8080`. `local-model/model.json` records what is behind
   it: today GLM-5.3 Flash, quantised `UD-Q6_K_XL` (272 GB), served by llama-server 1.2.0 behind llama-swap v287 on an Apple M5
   Ultra with 512 GB, context 131,072, the server's default sampling.
2. Each assignment is one line in `local-model/assignments.jsonl` in the shared format: kind, language, size, the context
   given, each round with tokens, seconds and the kind of feedback, the outcome, each fault with its class and who found it,
   who decided, and how many lines the reviewer changed. **Failures stay in.** Security faults are counted apart.
3. At most three rounds: the task, then feedback from test output or from the reviewer. After that the reviewer rewrites, and
   the record says so. The assignment's text and every answer are kept in `.factory/p24/local-model/`, outside git where they
   hold case material.
4. Where the local model was not tried, a line says so and why.
5. **A side effect that helps the measurement:** the local model writes the check's parsers and tables from the practice sets
   and never sees a hostile case. The build session, which reviews them, has seen the cases. The report says so.
6. **An extra set, if it is cheap:** the local model as builder agent on the same ten Java specs, through the same cell and the
   factory's gateway with the local server as the provider. It is scored apart, is no part of the 20 changes of 0263, and
   changes no rule of 0270.
7. P23 uses the same server. A round during which the other prototype was busy is marked, because its seconds mean less.

## Consequences

- The build is slower than if the build session wrote everything.
- The build session gives the feedback and judges the result. Where no test decides, the quality report is one reviewer's opinion.

## Re-evaluate when

- Another local model stands behind the alias: then its assignments are a new set.
