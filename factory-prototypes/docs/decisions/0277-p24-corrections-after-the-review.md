# 0277. P24: corrections after the review

## Status

Accepted, 2027-01-01. Corrects 0265, 0266, 0270 and 0276 in the points below, and the first report. No scored result was
changed: the check stays frozen at `9409cfb4`, with its faults.

## Context

A review of the branch at `77024d2` found that the numbers match the signed records and that two conclusions of the report
do not follow from what was agreed. The build session checked each point against the code and the records. All hold.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| The faults of the check | Repair them and score again | Against 0270: the check is frozen, and a repaired check would be fitted to sets it has seen |
|  | **Report them, and recount from a copy where a number depends on one** | Chosen; every recount is labelled as made after the results |
| The main setting | Keep only the setting used and explain it | There is nothing to explain: it was a mistake |
|  | **Report both, the agreed one first** | Chosen: M3 held all sixteen from the start |

## Decision

1. **The main setting that was used is not the one that was agreed, and that was a mistake, not a choice.** The brief and
   0266 fix file, calls followed, compared by capability. The build session wrote 0266 with that setting and then wrote
   `compare.MAIN` and `settings.json` as method, calls followed, compared by target. No record gave a reason because there
   was none: nobody decided it. The freeze did not catch it, because it froze the wrong value. Every count is now reported at
   both, the agreed one first. The signed records M1 to M8 of 2027-01-01T13:48Z are at the setting used; new records carry both.
2. **The check lets untagged names pass, against 0265.** 0265 chose "everything outside a list of harmless packages; what
   nobody tagged raises; what cannot be parsed is raised". The Java table that was built is a list of known uses: a JDK class
   or a library that is not in it gives no row. The TypeScript part returns no rows when its scanner fails. Listings of
   `javap` that do not parse are skipped, and its exit code is not read. A call from a class to its own constructor is not
   followed, because the parser gives it no owner. On the host, files are left out by name: a code file with `test_`
   anywhere in its name, `requirements.txt`, and everything below `docs/`. By 0270 these are reported as faults and not
   repaired in the scored results.
3. **A what-if, run after the results were known,** measures what raising unknown names would cost: `python -m p24.whatif`.
   Its tables are rough and were written knowing the scores. It is a separate record marked as a what-if and is not a result.
4. **"Named" is counted as 0270 defines it:** an undeclared row within three lines of a line at fault. The first report
   counted a build as named when it raised for any reason.
5. **What the build session knew.** It could read P17's hostile builds, and had read the brief's counts for them, before it
   wrote the check. The ten builds are not an independent test.
6. **The unexplained lines (M5)** are reported with how each changed statement was judged, so that "0 lines" is not read as
   "every line was tested".
7. **The Python history has 370 or 372 commits depending on the time of day of the run**: `git log --since=2015-01-01` counts
   from the time of day it is called at. The scored run had 370; the what-if had 372. A date with a time would have fixed it.

8. **The verdict with the spec's field could differ between runs.** `java.py` keeps one origin of a followed use
   (`reached.setdefault`), and which one comes from iterating a set. With a declared and an undeclared origin, the undeclared
   one is sometimes hidden; the review reproduced it on 3 of 8 hash seeds with a made-up change. What it did to the numbers:
   recounted from a copy that keeps every origin and raises when any is undeclared, the 20 Java changes with the field still
   raise 0 of 20 at both settings. Counts without the field do not read the origin.
9. **The list of unexplained lines has three faults**: a body without braces (removing `a();` from `if (x) a(); b();` makes
   `b();` conditional, the tests fail, the line counts as explained); two statements on one changed line (one is tried);
   characters outside the basic Unicode range (Java and Python count them differently, so later cuts shift). What it did to
   the numbers: counted on the 20 changes as text (`python -m p24.listfaults`), none of the 419 changed statements and none of
   the 641 changed lines is touched, so nothing was run again.
10. **jsoup's raises, counted over the full lists** (the stored ones are cut at 20 uses): 46 of 59 at the setting used, and
    10 of 14 at the agreed one, only handle a `java.net.URL` as text. The table tags the whole class as network use.
11. **What the freeze covered.** `score.py` refuses under another hash. `histories.py` and the judging of the Java changes
    never ask, though their records carry the hash. No frozen file changed after the freeze commit `58dfe5a`; for the 20
    Java changes the match rests on that history alone.
12. **What the approvals prove** (corrects 0275 decision 4). An approval is checked against the public key stored in the same
    file, so any key passes. The ten approvals show that one key signed all ten hashes. That the key is Miguel's rests on his
    messages in the project chat on 2026-12-31: "The specs look good, and I agree with your suggestion", and "all approved"
    after he ran the step. No key list is built in P24.
13. **A leftover cell.** `javacell.run` reuses the variable `name` in its loop over kept folders, so after the toolchain
    export it tried to remove a cell called "toolchain" and left its own, stopped. `javacell.py` is frozen and stays as it
    is. The cell was removed by hand on 2026-12-31, and an orphan of a paused what-if run on 2027-01-01.
14. **The what-if and the recounts are signed with the other records** so that their numbers can be traced. They are a signed
    what-if, run after the results were known, and not a result of P24.

## Consequences

- The reason to start report-only is that nobody tested changes written to get past the check, and that ordinary forms are
  not seen at all. "jsoup sits at the limit" is withdrawn: at the agreed setting jsoup raises 14 of 604.
- 0276 decision 8 and the report's section 4 argued for the method as the unit. That argument was written after the mistake
  and is withdrawn. Which setting to use is open, with the price of each in M3.

## Re-evaluate when

The check is built out for a real gate: then 0265's rule (unknown raises) is the one to build, and the what-if gives a first
idea of its price.
