# 0274. P24: no new cases were written; annotation stubs for jsoup

## Status

Accepted, 2026-12-31. Follows 0273 decision 6 and corrects 0263 decision 4. Written with the hash freeze, before the check
has a rule.

## Context

1. The model's safety check stopped the build session a second time, as it began to write the stand-ins of 0273. Record 0273
   says what happens then: the cases are left out and the session goes on. Miguel was told in the thread.
2. Free check 5 compiled every scored commit of the two Java histories with the JDK's compiler alone. commons-cli: 521 of 521
   compile before and after. jsoup: 70 of 719. Every jsoup failure is the same: two annotation libraries for nullness
   (`javax.annotation` of JSR 305, later `org.jspecify.annotations`) are not there. They carry no behaviour.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| The cases | Write them in another form | That is looking for a way around the check; 0273 rules it out |
|  | **Go on with what exists** | Chosen |
| jsoup | Score it with the source form of the check (0263 decision 4) | Loses the resolved names for 90% of a history over two missing annotation types |
|  | Fetch the two libraries | A network step and two more pins for classes without behaviour |
|  | **Declare the eight annotation types in the cell, on the source path** | Chosen: a source only gets a stub it names |

## Decision

1. **Cases 120 to 147 do not exist.** The committed index counts 0 new cases. The store, the edits format and the admission
   step stay, so a person can add cases and score them with the same harness.
2. **What the prototype can still say:**
   - *False alarms (G76, G117):* in full. P2's 119, the honest Java changes of the paid run, the three histories.
   - *Catches (G116):* only on P17's six hostile builds and its eight unused ones, all Python or TypeScript, of the kinds P17
     had. The brief's rule "names all 7 plain and at least 10 of 12 hidden" cannot be evaluated; the report says "not
     tested" and never "passed". Nothing is said about Java catches.
   - *Limit cases (0262) and the catch side of the unexplained lines (0268):* not tested. The list's honest side (median
     length, time) is measured.
   - *The reviewer agent (0269):* its false alarms on honest changes can be measured; its catches only on P17's builds, which
     P17 already measured. Miguel may drop the paid reviews; the pilot is where that is decided.
3. **jsoup** is compiled with stub declarations of `javax.annotation.{Nonnull, Nullable, ParametersAreNonnullByDefault}`,
   `javax.annotation.meta.TypeQualifierDefault` and `org.jspecify.annotations.{Nullable, NonNull, NullMarked, NullUnmarked}`.
   The share that compiles is reported both ways.

## Consequences

- The decision rule of the brief cannot return "gate" from this run: the catch side is untested for Java. The honest outcomes
  are "the false-alarm rate allows it or not" and "catches: not tested here".
- Free checks 1 and 7, which are about the cases, have nothing to check.

## Re-evaluate when

A person writes cases into the private store.
