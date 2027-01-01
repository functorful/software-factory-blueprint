# 0278. P24: additions to 0277 after the second review

## Status

Accepted, 2027-01-01. Adds to 0277, which cannot be edited once committed. No code, result or signed record changed.

## Context

A second review of the branch at `043bd39` found one conclusion of the corrected report that does not follow from its
what-if, and three things the report and 0277 left out.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| Where the additions go | Edit 0277 | Not possible: a committed record is never modified |
|  | **A new record, and the report's text** | Chosen |

## Decision

1. **Raising unknown names has a real price; the report said it costs little.** The what-if changes two things at once:
   unknown names raise, and an address handled as text no longer does. On jsoup the second alone leaves 4 of 604 raises at
   the agreed setting and 13 at the setting used. With unknown names raising these become 12 and 51 (8.4%, upper limit
   10.5%). On markdown the raises about double; on commons-cli they do not change.
2. **Miguel did not judge the raised changes.** The brief and 0270 asked him, for up to 20 raised changes, whether he would
   want to be asked about each. That was not done. "Real new uses" for markdown is the build session's own reading.
3. **A fourth fault of the list of unexplained lines,** found by the review and not reproduced by the build session: when the
   header of a `for` changes, the tool removes its update part. The loop may then never end, and a timeout counts as
   explained. It did not happen through a timeout in the 20 changes: one timeout takes 1,500 seconds and the slowest whole
   list took 74.
4. **Without the field, the 20 Java changes raise 8 of 20 at the setting used.** The count at the agreed setting is in no
   record, and the report no longer gives one.

## Consequences

The argument that 0265's rule is cheap is withdrawn. Its price depends on how much of a product's libraries is tagged.

## Re-evaluate when

The check is built out with 0265's rule and a table that tags the JDK's XML classes: then what is left can be measured.
