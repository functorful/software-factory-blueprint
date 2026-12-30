# 0216 P22: a signing page that starts with examples

Date: 2026-12-30
Capability: spec intake, check 5
Slug: `p22-a-signing-page-that-starts-with-examples`
Builds on: 0091, 0209

## Status

Adopted for P22, after both of Miguel's chats and before he judged a page. Changes point 1 of 0209 for the six pages.

## Context

Miguel started the six pages and stopped before the first one was shown. He remembered the page from his chats as messy and hard to understand. His first chat's page has 165 lines: 15 are the seven rules, 102 are their 36 examples, mostly HTML, printed between the rules.

Shown a draft with the rules first and the examples last, he found it clearer, and missed something: without an example, the rules "come out of the blue". He asked for examples at the beginning.

## Options considered

| Option | Verdict |
|---|---|
| He judges the page of 0209 | He turned away from it. That is the result for that page |
| Rules only, examples at the end | Clearer, but the rules can't be understood alone |
| All examples under their rule, shortened | The length that hid the rules comes back |
| **What the change is for, one ordinary example for each rule, the rules, then every example in full** | Chosen |

## Decision

1. Order: anything incomplete or unconfirmed; problem and outcome; one ordinary example for each rule; the rules, with removals and what cannot be undone first, then those not in the person's words, open questions, and those in their words; accepted suggestions; what is left out; what the chat says cannot happen; every example in full.
2. Only the examples at the top are shortened. A script drops an HTML attribute if neither the rule nor the input names it or its value, and leaves `...` in its place. The full text is on the same page, so nothing that is signed is hidden.
3. `does not apply` is called "cannot happen", and the kinds of case have plain names. Once confirmed, these lines stand below the rules.
4. The layout was tried on Miguel's first chat and the public ideas. The build session wrote the six pages and so knows what is in them; it did not look at them for this. A test checks that they lose nothing.
5. The answers are stored with the name of the layout. The specs, the chats and the stored results are unchanged.

## Consequences

- H8 is answered for this page only. For the page of 0209 the finding is that its reader gave up on it.
- The page is longer than before, but the part to read first is short.
- The rules keep their WHEN and SHALL wording, which the form script needs.
- **For the design:** the order "not your words first" is not enough. A page needs an example before the rules, and the full examples out of the way.

## Re-evaluate when

- Someone signs a real spec, or a spec has more rules than fit on two screens.
