# 0217 P22: how the labels were made, and what the records leave out

Date: 2026-12-30
Capability: spec intake, M1 to M5
Slug: `p22-how-the-labels-were-made`
Builds on: 0203, 0206, 0207, 0209

## Status

Adopted for P22. Written after the run and the six pages, and before the records were signed. Changes point 6 of 0206.

## Context

The build session labelled 1,123 questions and 304 quotes by hand. The brief defines a catch; it says little about everything else a check asks. Signed records are public, and four ideas, six pages and one chat are not.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| Order of labelling | All questions shuffled, as 0206 says | Each question needs its spec beside it, and there are 33 |
|  | **By spec, shuffled within each spec, without the name of the check** | Chosen. A reader's flag still shows itself by its wording |
| A planted point asked under another clause | A catch | Looser than the brief's definition |
|  | **A real gap, and counted apart as a near miss** | Chosen |
| Private words in the records | Leave the whole row out | The numbers could not be checked |
|  | **Keep every row and number, leave out the words** | Chosen |

## Decision

1. **Catch:** the right clause and the planted point. Where an example only describes its result, 0206 point 5 still applies.
2. **Real gap:** something else that the spec leaves open. **Noise:** what the clauses or accepted clauses settle, what the product does today and the spec does not touch, and readers who give one result in different words.
3. **Near misses: 7 different questions, not catches.** `deciding-example-gone` in `abbr-glossary` twice, `against-accepted-clause` in `abbr-glossary`, `example-against-sentence` in `superscript-text` and `toc-class`, `example-describes-result` in `autolink-schemes`, `two-clauses-one-input` in `title-tidy`.
4. **A quote supports its clause** when it says, by itself, the main thing the clause asks for. A detail the quote lacks is allowed. 22 of 304 do not. For 15 of those it is a matter of judgement: the quote names only the option or the command, and the clause says what it does. The summary gives M4 both ways.
5. The records keep the words of the eight public ideas. For the four held-out ideas they keep ids, verdicts and counts. For the six pages they leave out Miguel's reasons, because those repeat the pages. A test holds this.

## Consequences

- One reader made all labels, and it also wrote the specs, the faults and the scripts. Nobody checked them.
- "Real gap" is generous: it says the spec is silent, not that a builder would have gone wrong.

## Re-evaluate when

- Someone else labels a sample and disagrees with more than one in ten.
