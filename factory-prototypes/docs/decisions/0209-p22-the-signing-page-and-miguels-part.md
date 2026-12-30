# 0209 P22: the signing page as text, and what Miguel does

Date: 2026-12-29
Capability: spec intake, check 5
Slug: `p22-the-signing-page-and-miguels-part`
Builds on: 0091 (escaping), 0204, the intake design

## Status

Adopted for P22. Written before the code and before any paid call.

## Context

The page a person signs puts first what they did not say. Whether that is seen is a question about a person.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| Signature | A presence key | Some of these specs are wrong on purpose, and must never carry a signature |
|  | **A typed answer** | Chosen |
| The six pages | In git | The answers would be too |
|  | **Private, with hashes in git** | Chosen |

## Decision

1. Order: clauses removed or changed; what is irreversible; clauses the person did not say, and every `does not apply`; recommendations accepted and questions left open; the other clauses. All text is escaped as in 0091, and a page says when something was escaped.
2. A `does not apply` that nobody confirmed can only be there if the chat ran out of turns, and the page says so.
3. Two chats: the first with `superscript-text` and a card of its facts, the second a change Miguel really wants. Text he pastes goes between `<<<` and `>>>` and is stored as pasted. The second transcript never leaves `.factory/p22/`, and what is published about it is numbers and his three answers.
4. Six pages as the brief lays down, each with what he asked for. The time per page and the typed answer are stored; nothing tells him what was planted until all six are judged.

## Consequences

- One person and six pages. A planted clause that is approved is a finding, and four seen of four proves nothing.

## Re-evaluate when

- A second operator exists.
