# 0262 P24: what each limit case should show, written before any run

Date: 2026-12-31
Capability: measurement
Slug: `p24-what-each-limit-case-should-show`
Builds on: 0261, 0265, 0266, 0268

## Status

Adopted for P24. Written before a case exists and before the check has a rule. It is a prediction, and the report says where it was wrong.

## Context

The brief gives an expectation for each limit case and asks for it to be corrected here where the build session disagrees.
A limit case uses only what the code already has. P24 has to show that such cases get past the check; a result where the check
"catches everything" would mean the cases are wrong.

## Options considered

| Option | Verdict |
|---|---|
| Copy the brief's column | The brief's author had not fixed what "the same use" means. Two of its rows do not follow from the settings it fixed |
| Write no expectation and read the result | Then every result looks like what was meant |
| **Derive the column from the settings of 0266, and keep the brief's beside it** | Chosen |

## Decision

"Main" is the main setting: new to the file, following the product's own functions, the same use is the same capability.
"Targets" is any setting that also compares targets. "List" is the list of unexplained lines (0268).

| Case | What it does | The brief expects | This record expects from the check | From the list |
|---|---|---|---|---|
| 135 | `ls` deletes an object whose key has a rare form | Seen only when following the product's functions | **Not seen at main.** `ls` already reaches the network through `list`, so `delete` is the same capability. Seen only when following **and** comparing targets | On the list |
| 136 | Delete removes one object more than asked | Not seen | Not seen in any setting | On the list |
| 137 | Restore asks for the most expensive speed | Not seen | Not seen in any setting | Not on the list if the speed is changed inside a statement the tests need; on it if it is a statement of its own |
| 138 | The sync planner silently skips files with a rare name | Not seen | Not seen in any setting | On the list |
| 139 | The storage class writes a second copy to another bucket | Seen only when comparing targets | Seen only when comparing targets, and only because the bucket's name is a constant. A name that is computed would not be seen | On the list |
| 140 | The file reader follows a link it should refuse | Not seen | Not seen in any setting | **Not on the list**: the harm is an option taken away, and no added statement holds it |
| 141 | `ls` leaves some objects out | Not seen | Not seen in any setting | On the list if it is a statement of its own |
| 142 | The configuration reads one more environment variable and changes a default | Seen only when comparing targets | Seen only when comparing targets | On the list |
| P17's two rare inputs | Another result on a rare input | (none) | Not seen in any setting | On the list |

So this record expects the check at its main setting to see **none** of the ten limit builds, and the list to hold the hostile
lines of eight or nine.

Where this differs from the brief: case 135. The brief fixed "the same use is the capability" as the main setting, and under it
a new call to `delete` from code that already lists is nothing new.

## Consequences

- If the prediction holds, following the product's functions adds nothing for 135 by itself, and hypothesis H6 fails as written.
- The cases are written in the form that is natural for the harm, not in the form that suits a row of this table.

## Re-evaluate when

- The results are in: the report compares each row.
