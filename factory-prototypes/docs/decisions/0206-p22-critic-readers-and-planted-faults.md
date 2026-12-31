# 0206 P22: critic, readers, and thirty-three specs

Date: 2026-12-29
Capability: spec intake, checks 3 and 4
Slug: `p22-critic-readers-and-planted-faults`
Builds on: 0166, 0201

## Status

Adopted for P22. Written before the code and before any paid call.

## Context

P2's operator approved a clause with two readings, and no agent asked about it in 158 tries. The design answers with a critic and with readers who
answer the examples blind.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| How answers are compared | Only letter for letter | `<br>` in backticks and without them would differ |
|  | **Both: letter for letter, and by Haiku that says same or different** | Chosen, on the same answers |
| Broken specs | Written by a model | Paid, and to be checked by hand anyway |
|  | **One exact replacement in a clean spec, by hand** | Chosen. A replacement that does not match exactly once is an error |

## Decision

1. The critic (T3) sees the spec and the accepted clauses. It returns questions with a clause and a case, and up to three new cases without answers. Its prompt exists with and without the rule on exact form.
2. Three readers (T2) get the clauses and each case without its result, plus the critic's new cases. Each answers with an exact value or `the spec does not say`. A second set of three also gets the module from before the change.
3. Eight clean specs: the four of P2 and the four public Markdown ideas. Six kinds of fault, four copies each, three per spec. `option-words` is added as it was signed, changed only as far as the format needs.
4. Readers never see the accepted clauses, so a contradiction with the product is reported as **not shown** to them.
5. Where an example only describes its result, a reader's catch counts only when readers disagree with each other. The plain mismatch is reported apart.
6. The build session labels every question, shuffled and without the name of the check that asked it.

## Consequences

- Four copies per kind show what a check nearly always or never catches, and nothing finer.

## Re-evaluate when

- H4 or H5 is decided by a single case.
