# 0276. P24: what the practice sets changed in the check, before it was frozen

## Status

Accepted, 2026-12-31. Corrects 0265, 0266, 0267 decision 3 and 0274 in the points below. Nothing here saw a scored set.

## Context

Freeze (b) of 0270 fixes the check before a scored set is read. Until then the practice sets may change it: the Python
history of markdown before 2015, the sixteen reference changes of glacier-backup, and the oldest 200 commits of
commons-compress.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| A call into the product | Reaches every method with that name and descriptor | Was the first form; 30 of 189 practice commits raised, mostly through `read()` and `close()` of unrelated classes |
|  | **Reaches the owner's class, what it inherits from, and its subtypes** | Chosen: 19 of 189 |
| A followed use and the spec's field | Declared only where the row's own file is declared | An honest `ls --output` raised: the base class that calls every command "newly wrote files" |
|  | **Also declared where the use it reaches is declared** | Chosen |

## Decision

1. **Following in Java** resolves a call by the class hierarchy of the compiled classes (owner, its supertypes, its subtypes),
   not by name alone. A lambda's body counts to the method that holds it.
2. **A followed row carries the file of the use it reaches**, and an entry of the spec declares the row when it covers either
   file. A caller that reaches into a component the spec says nothing about still raises.
3. **Python and TypeScript have no following.** For them the eight "following" settings equal the eight "direct" ones. Only
   Java can answer whether following helps (H6).
4. **On the host only changed files are read** (Python, TypeScript). Java is compiled whole, both trees, in the cell.
5. **Files that are neither code nor plain text of a known kind** (for example a service registration under `META-INF`) give a
   row of their own: `dynamic-code` for registrations, `not-read` otherwise, and `not-read` is never declared.
6. **Histories are compiled with nine stub annotation types** (0274 says eight; `javax.annotation.WillClose` was added). The
   library `com.google.re2j` is not stubbed: commits that need it count as not compiled.
7. **A try of P2 with the outcome "merged" counts as accepted**, which gives the 119.
8. **A new method that calls existing code** which reaches the network is a new use at the unit "method" and not at "file".
   One reference change (`rm --dry-run`) raises for that reason at the main setting. It was left as it is: it is what the
   setting means, and M3 shows its price.

## Consequences

- Practice numbers, never results: markdown before 2015, 10 of 315 raise; commons-compress, 19 of 189 at the main setting
  and 5 of 189 at method/direct/target; the reference changes, 5 of 16 raise without the field and 1 of 16 with it.
- The check takes about 14 seconds for a change to glacier-backup, almost all of it compiling two trees.

## Re-evaluate when

A scored set shows a fault of the check. Then it is reported as a fault and not repaired (0270).
