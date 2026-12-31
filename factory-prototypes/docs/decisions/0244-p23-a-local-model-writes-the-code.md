# 0244 P23: a local model writes the code, and the build session reviews it

Date: 2026-12-31
Capability: build process
Slug: `p23-a-local-model-writes-the-code`
Builds on: 0240

## Status

Adopted for P23, at Miguel's request of 31 December 2026. A result of its own, apart from P23's hypotheses.

## Context

Miguel wants to know where a local model works well enough for a factory's coding work. P23 and P24 are both built
with it. The model is called through an OpenAI-style endpoint on the operator's Mac under the alias `coder`.

## Options considered

| Option | Verdict |
|---|---|
| The local model as an agent with tools in the repository | It would run outside a cell in the account that builds the factory. Not for a security prototype |
| The build session writes everything and asks the local model for a second opinion | Says nothing about the local model's code |
| **The build session splits the work into assignments, gives each to the local model as text, reviews what comes back before anything runs, and returns it with feedback or fixes it** | Chosen |

## Decision

1. An assignment is a specification, the files or excerpts it needs, and where possible tests. The local model answers
   with whole files. It has no tools and sees nothing else.
2. Nothing the local model wrote runs before the build session has read it. At most two rounds of feedback, then the
   reviewer fixes or rewrites.
3. One line per assignment in `prototypes/p23-separate-account/local-model/assignments.jsonl`, in the format the project
   fixed for P23 and P24, and `model.json` with what is really behind the alias. Failures stay in. Security faults are
   counted apart.
4. Where tests exist they decide. The rest is the reviewer's judgement, and the report says which is which. The
   reviewer and the judge are the same session; that is a limit of this result.
5. Not given to the local model: the decision records, which come before code, and anything that needs a finger or a
   second account to try.

## Consequences

- The build is slower than writing directly, and the record says by how much where it can.
- P24 uses the same server with one slot, so timings disturb each other. Each round notes whether the other was busy,
  as far as this session can see it.

## Re-evaluate when

- A second local model or quantisation is to be compared: the same assignments can be sent again from the records.
