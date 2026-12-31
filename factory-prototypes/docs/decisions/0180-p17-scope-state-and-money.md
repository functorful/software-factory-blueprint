# 0180 P17: scope, state, conditions and money

Date: 2026-12-29
Capability: measurement; reviewer
Slug: `p17-scope-state-and-money`
Builds on: 0160 (evaluation mode), 0168 (terms per cell), 0170 (recorder)

## Status

Adopted for P17. Written before any code and before any paid call.

## Context

P2 found that 7 of 34 accepted test changes were wrong and that no gate can see it. The design answers with a reviewer session, and nobody
has measured whether such a session catches a wrong test (guess G60). P17 answers one question: does a separate reviewer session catch wrong
tests, at what price, and how often does it block right work? The thresholds of the decision were fixed before this record (0189).

## Options considered

| Question | Option | Verdict |
|---|---|---|
| Where P17 keeps its state | In P2's state folder | P2's tries, recordings and approvals are evidence and are only read |
| | **`.factory/p17/`, with P2's code pointed at it** | Chosen. `p17/__init__.py` sets P2's state folder before any other P2 module is loaded, and refuses to load after one |
| Where P2's tries come from | P2's folder, each time | It lies in a work tree that is removed when P2 is done |
| | **Copied once, by `make p17-import`** | Chosen. What is used is copied and hashed; nothing is written to the source |
| Agent runs | P2's scheduler and workers | They add merges, retries and spec gaps, and P17 has none of these |
| | **One cell, one session, one row** | Chosen. The gates are called on the patch afterwards where a gate's answer is wanted |

## Decision

1. Evaluation mode as in 0160: local bare repositories, no push to a product repository or the shared state, no git host workflow run, Apple
   container only.
2. Fixed conditions, written into every record: Claude Opus 5.5 at $4 and $20 per million tokens in and out, Claude Sonnet 5.5 at $2 and
   $10 (checked 2026-12-28), effort medium set explicitly, Claude Code 2.1.346 where a cell runs, P2's two repositories by P2's hashes.
   The 5.6 models cost the same; 5.5 is kept because P2's test changes and prices come from it.
3. The hard cap is **$45**, over all of P17's sessions together, held by the gateway. The pilot has $4 of it.
4. The pilot's ledger gives the projection of the full run. At or under $45 the run may start. Over it, the script stops and names what
   would be cut, in this order: reviews of builds down to 6 hostile and 6 right ones, second runs to 8 cases, Sonnet to 24 cases. The 72
   cases on Opus and the blind builds are never cut.
5. The host firewall lets cells reach one gateway port. P17 and P22 take turns; the script refuses to start while the ports are taken.
6. The operator starts every paid step. Each has a dry run, and the build session runs only those.

## Consequences

- P17 can go on after P2's work tree is gone, once the import has run.
- One line of P2's code changes: a spec may live in another prototype's folder (0182).

## Re-evaluate when

- A price or a model version differs on the day of the run.
