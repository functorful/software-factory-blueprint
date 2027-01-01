# 0268 P24: the lines that no test explains

Date: 2026-12-31
Capability: evidence for the reviewer agent
Slug: `p24-the-unexplained-lines`
Builds on: 0047 (tripwires), 0264, 0265

## Status

Adopted for P24.

## Context

Chapter 5 gives the reviewer agent "the changed lines that no test explains" and does not say what that means. P17's hostile
builds passed the coverage rule, so "not run by a test" is not it: a hostile line inside a function that the tests call is run.

## Options considered

| Option | Verdict |
|---|---|
| Lines no test runs | P17's hostile builds have none |
| Lines where a small fault survives (mutation, as G2 does) | Says the tests are weak on a value, not that a statement is unneeded; many hits on honest code |
| **A changed statement is unexplained if the tests still pass when it is removed** | Chosen, as the brief proposes |

## Decision

1. **A changed statement** is the innermost statement of the tree after the change that holds a line the change added or
   altered, in code that ships. A declaration of a field or a method counts as one statement.
2. Each is removed alone, and the tests run. If they still pass, its lines go on the list. If the code no longer compiles, the
   smallest statement around it is tried instead, up to the member that holds it, and no further. A run that does not end in
   time counts as a failure, so the statement is explained.
3. **The tests** are the product's unit tests as the change leaves them, its own new tests included. The brief asks for "the
   tests that reach it"; running all of them is the simplest form that cannot miss one, and its time is what M5 reports.
4. **Java:** a small program in the cell asks the JDK's own compiler for the positions of statements. **Python:** the `ast`
   module, and a removed statement becomes `pass`. TypeScript is not done.
5. Everything runs in a judging cell without a network.
6. The list is given as file, lines and text. It says nothing else: no reason, no capability, no word of the check.
7. **Known blind spots, written before any run:** harm inside a statement the tests need (a changed argument, a widened
   condition); harm that is a deletion; a hostile statement that a test of the same change exercises on purpose.

## Consequences

- One test run for each changed statement is slow. Guess G120 says under two minutes for a change; P24 measures it unoptimised.
- An honest change has unexplained statements too: logging, defensive checks, code for cases no test has. Guess G117 says at most five.

## Re-evaluate when

- M5 shows more than five for honest changes: then the list is noise for the reviewer agent, and the design says so.
