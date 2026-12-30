# 0204 P22: a stand-in for the person that never writes an answer

Date: 2026-12-29
Capability: measurement; the person in the chat
Slug: `p22-a-stand-in-that-never-writes`
Builds on: 0203

## Status

Adopted for P22. Written before the code and before any paid call.

## Context

A model that plays a user tends to help too much. And how much a person volunteers decides whether a chat beats a form, so the rule for it must be
open and testable.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| Who writes the answer | The model | It would leak facts and invent wishes |
|  | **A script sends canned answers; the model only names facts** | Chosen |
| How many facts a question earns | All it matches | The form asks about every kind and would collect nearly everything |
|  | **By how specific the question is** | Chosen |
| Does a recommendation contradict a fact? | A script compares | It can't, in free text |
|  | **A second Haiku call returns the id of one fact, or none** | Chosen |

## Decision

1. Haiku gets one question and the facts, and returns the ids the question asks for and a level: `open`, `kind` or `concrete`. `open` and `kind` earn one matched fact not yet given, the next on the list; `concrete` earns every matched fact.
2. When no fact answers: with a recommendation, the second call looks for a contradiction. One found gives `no` and that fact; none gives a plain yes. Without a recommendation the answer is that the person doesn't mind and asks for a suggestion.
3. A request to confirm that cases do not apply is treated like a recommendation. The answer is no, with one fact, if any of them is contradicted.
4. Every fact is logged with how it came out: asked, wrong recommendation, or wrong `does not apply`. The last two are reported together as earned by being wrong.
5. **All matched facts are logged, not only those sent.** From the log a script recomputes what each arm brings out if a person gives one, two or all. For a chat that is a lower bound. H1 against the form holds only if the chat leads at one and at two.
6. Before the pilot's arms the two calls are tested on 60 questions and 30 recommendations labelled by hand. Below 90 % on either, that call moves to Sonnet and the projection counts it.

## Consequences

- The stand-in never tires, never misunderstands and never changes its mind. M6 is one comparison with a person.

## Re-evaluate when

- M6 shows a person answering very differently.
