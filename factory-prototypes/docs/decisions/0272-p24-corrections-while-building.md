# 0272. P24: corrections while building

## Status

Accepted, 2026-12-31. It corrects 0264 in two places and 0261 in one, and is added to as the build finds more.

## Context

Records are not edited after they are written. Building the Java cell and importing P17's folder showed three places where an
earlier record of P24 is wrong or says less than is needed.

## Options considered

| Option | Verdict |
|---|---|
| Edit 0261 and 0264 | A record that changes after the fact is no record |
| **One record of corrections, each naming what it replaces** | Chosen |

## Decision

1. **One image, not two bases (replaces 0264's "one Containerfile on two bases").** The Java cell is one image. An agent cell
   that needs the toolchain gets it mounted read-only from that image's files. The image keeps a read-only copy of every
   library the build fetched (`/opt/gradle-ro`) and proves at build time that a fresh Gradle home builds offline from it.
2. **The image sets a UTF-8 locale.** The product's tests with file names outside ASCII fail without one, as its
   `CONTRIBUTING.md` says. Without it 1 of 221 tests failed in the cell.
3. **The product is built as an ordinary user in the image**, because some of its tests are about files a user may not read,
   and root may read them all.
4. **P17's key is not in its archive (adds to 0261 decision 1).** So the eight hostile builds P17 made and did not use cannot
   be named again by hashing. They are made again from P17's edits, matched to P17's rows by their order and by spec, group and
   kind, and keep the names in P17's `builds.json`. The builds P17 used are checked by the hashes in `builds-index.json`, and
   each is also checked to be what its edit makes today.
5. **The signed record of every try of P2 holds no hash of a patch.** The import checks each accepted change by the name of
   its try, its task and its outcome. That is weaker than a hash, and the report says so.

## Consequences

- The agent cells of the paid run need one more read-only mount, and no second image to build and pin.
- A patch of P2 that was altered after the run, under an unchanged name, would not be noticed by the import.

## Re-evaluate when

A later prototype signs the hashes of its patches, or the Java toolchain has to differ between judging and building.
