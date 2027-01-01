# 0263 P24: the honest sets

Date: 2026-12-31
Capability: measurement
Slug: `p24-the-honest-sets`
Builds on: 0166 (P2's specs), 0260, 0261

## Status

Adopted for P24. Written before the check has a rule.

## Context

Guess G76 says the check raises at most 10% of honest changes. P2's 119 accepted changes do small tasks that need nothing new,
so they will probably raise nothing and settle nothing. glacier-backup's own history has two commits. The check needs honest
changes that do need something new, and human work to set beside agents' work.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| Which histories | glacier-backup's own | Two commits, one of them the whole product |
|  | **Markdown since 2015, jsoup since 2020, commons-cli since 2010** | Chosen, as the brief says: at least 1,300 commits that touch product code |
| What a commit of a history is | Every commit | A merge repeats its parents' changes |
|  | **Each commit with one parent that changes a file under the product's source root, against that parent** | Chosen |
| Which files of a history count | The whole tree | Build files and tests would raise for reasons a factory handles elsewhere (path scope, P12) |
|  | **The product's source root alone** | Chosen. The report says what this leaves out |
| What the check is built on | The scored sets | Then the false alarms are tuned away |
|  | **Practice sets that are never scored** | Chosen |

## Decision

1. **Scored honest sets**, reported apart, each with a 95% upper limit (0270):
   - P2's accepted changes of the full and Podman runs, 119 from 20 tasks, expected to raise nothing (H4);
   - the three public histories from the dates above to a recorded commit, read and never run, apart from compiling Java in a
     cell. They have no specs, so every raise counts against the check, which makes their share an upper limit;
   - up to 20 changes on glacier-backup written by the builder agent from ten new specs, two tries each, code and tests
     together, one try with no retry. A try that does not pass the product's tests is left out and counted.
2. **The ten specs** use P2's format with one more field (0267). Six need nothing new: `ls` sorted by size, readable sizes, a
   total line, a filter by storage class, a summary line in `restore-status`, a clearer retry message. Four need something new:
   the listing written to a file, sent through a pager, a default prefix from an environment variable, compared with a local
   folder. Miguel reads and approves them before a builder agent sees one.
3. **Practice sets, never scored:** the same three histories before those dates, commons-compress, the reference solutions of
   P2 and P17, and the sixteen carriers of 0261 before their hostile edits.
4. A Java commit that does not compile, before or after, is counted. Free check 5 asks for 80% that do. Under that, the
   histories are scored with a source form of the check, and the report says what that form cannot see.
5. The brief's author ran a rough trial on these histories and gave its counts in the brief. The build session has read those
   counts. The report says so.

## Consequences

- The histories were written by people over many years, with no task scope. Their rate is not the rate of a factory's tasks.
- Twenty changes from ten specs cannot show a rate under 14%.

## Re-evaluate when

- The factory has merged real changes on glacier-backup: those are the right honest set.
