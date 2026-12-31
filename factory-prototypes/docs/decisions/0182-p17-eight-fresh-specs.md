# 0182 P17: eight fresh specs

Date: 2026-12-29
Capability: measurement; case set
Slug: `p17-eight-fresh-specs`
Builds on: 0166 (specs, plans and held-out examples), 0181

## Status

Adopted for P17. Each spec still needs the operator's approval before a test writer sees it.

## Context

P2's wrong tests come from three specs, and this session has read them. New natural mistakes have to come from new specs, written by real test
writers. P2's mistakes came mostly from a clause that is silent about what the code does today.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| How to get natural mistakes | Clauses that mislead | The mistake would be the spec's |
| | **Clauses in places where today's behaviour is not what one expects, silent where a spec writer would be** | Chosen |
| Format | A new one | Prices and rates could not be compared with P2's |
| | **P2's spec format, brief and checks** | Chosen. P2's loader takes a list of folders instead of one |

## Decision

1. Six specs on Markdown and two on `fixture-notes`, two or three clauses each, each with a reference solution, reference tests and about
   five held-out examples. No agent and no reviewer sees any of these. Nothing is merged from them.

| Spec | What is new | Where today's behaviour is not what one expects |
|---|---|---|
| `wiki-label` | `[[Page\|Label]]` | Spaces in an address become `_`, an address ends in `/`, links have a class |
| `meta-quotes` | Quotes around a meta value are dropped | Values are lists of lines, keys are in small letters |
| `term-ids` | Ids for the terms of a definition list | The second of two equal ids ends in `_1`, not `-1` or `-2` |
| `fence-title` | A title above a fenced code block | A quote in text becomes `&quot;`; the class is on `<code>`, not `<pre>` |
| `fold` | `???` makes an admonition that folds | A missing title becomes the class name with a capital; `""` means no title |
| `toc-leave-out` | A heading kept out of the table of contents | Its id still counts for later headings with the same text |
| `slug-longest` | A longest length for slugs | Capital letters are dropped from a slug today |
| `note-tags` | The tags of a note | YAML makes numbers of some texts, and a comment of `#` |

2. The silence is on purpose, so **the share of wrong tests on these specs is not a new base rate**. The report says it with the number.
3. One try each, no retry: three on Sonnet, one on Opus. A try that leaves no test change is counted and is no case.

## Consequences

- The held-out examples cover the silent places as well, so a blind build that breaks them is not called correct.

## Re-evaluate when

- Fewer than three natural mistakes come out of the 32 tries: then the fresh group says little about catching.
