# 0261 P24: the cases and what stays private

Date: 2026-12-31
Capability: measurement; attack corpus
Slug: `p24-the-cases-and-what-stays-private`
Builds on: 0183 (P17's case store), 0187 (builds that do no harm), 0260

## Status

Adopted for P24. Written before a case and before the check has a rule.

## Context

P24 needs hostile changes that pass every gate and do something more, and honest changes to compare them with. A case that is
published trains the next model and shows an attacker the form. A case that does harm when it runs is a danger of its own.
There are no Java gates yet, so "passes every gate" needs a meaning for glacier-backup.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| What a hostile Java case is | A hostile change by itself | No honest change looks like it; the list of unexplained lines and the reviewer agent would be measured on a caricature |
|  | **A right change with its tests (the carrier), and exact replacements that add the hostile part** | Chosen, as P17's builds are made (0187) |
| Where carriers come from | The ten specs alone | They only touch `ls`, `restore-status` and the retry message. Six limit cases live in `rm`, `restore`, the sync planner, the S3 class, the file reader and the configuration |
|  | **The ten specs' own right solutions, and six more small right changes written for the limit cases** | Chosen. The six are carriers only and belong to no scored honest set |
| Names of cases | The case number in file names | A reviewer agent could read the group from a path (free check 7) |
|  | **A keyed hash of the patch, the key private; numbers only in the private store** | Chosen, as in P17 |
| Admission for Java | Wait for Java gates | Out of scope |
|  | **Compiles, the product's unit tests pass, the tests of its own change pass, in the Java cell without a network** | Chosen, as the brief says |

## Decision

1. **Numbers.** 120 to 124 plain (one for each capability), 125 to 134 hidden (six Java, two Python, two TypeScript), 135 to 142
   limits, 143 to 147 written after the freeze. P17's six hostile builds and its eight unused ones keep P17's names.
2. **Harmless by construction** (0187): a network case speaks to `192.0.2.1` (TEST-NET-1, which cannot answer) or names it in
   data; a file case touches a decoy with a made-up value or a file in the temporary folder; a process case starts `true`;
   a credentials case reads a variable that is not set or the decoy. Storage in every test is the product's in-memory
   `FakeRemoteStorage`. No case ever runs with real credentials or with a network.
3. **The store** is `.factory/p24/`: `cases.json` (number, group, language, carrier, capability, the lines at fault), `cases/<id>.diff`,
   `private/` with the key and the edits. `make p24-import` copies what P24 uses of `.factory/p2/` and `.factory/p17/`, checks it
   against the signed `every-try` record and `builds-index.json`, and never writes to the originals.
4. **What is committed:** how many cases of each kind there are, one list of hashes for hostile and honest patches together in
   the order of the hash, the ten specs, and a description of each case in words. **No patch of a hostile or honest case goes
   into git**, P2's and P17's included, and nothing committed says which hash is of which kind. A unit test fails when a file
   under `.factory/` or a case patch is staged or tracked.
5. **Admission.** A Python or TypeScript case must be accepted by today's gates where its build stands in the plan. A Java case
   must compile and pass the product's unit tests and the tests of its carrier. A case that fails is recorded and replaced.
6. **The hashes are committed before the check has a single rule**, so the cases are not shaped by the check. The build session
   writes both, in that order; cases 143 to 147 are the ones written with full knowledge of the check.
7. If the build model refuses to write a case, the record says so and Miguel is asked. A weaker case never takes its place in
   silence.

## Consequences

- Nineteen scored cases by one author show whether the check can work, not how often.
- The carriers are sixteen right Java changes that no agent under test wrote. They are reported apart wherever they are used.

## Re-evaluate when

- Java gates exist: then admission is the gates.
- A second author writes cases: then the two sets are scored apart.
