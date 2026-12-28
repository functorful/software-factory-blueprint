# 0154 P12: the fast path lifts the cooldown only; new transitive names; a harder test of the review

Date: 2026-12-28
Capability: security fast path, package admission (measurement), diff review (measurement)
Slug: `p12-the-fast-path-lifts-the-cooldown-only`
Supersedes: 0141 point 3 and 4 on which added dependencies are seen and how they are judged. Builds on: 0139, 0146, 0151, 0152
Code (planned): `prototypes/p12-package-path/src/p12/{fastpath,archdiff}.py`, `measure/{m5,transitive,weakened,reviews}.py`

## Status

Adopted for P12.

## Context

The review of P12 found that a security fix can bring in a package which a direct request would refuse:

- The fast path asks about an added dependency as if the repository had it already. That switches rule 10 off (0151).
- The summary reads only `dependencies` from an npm manifest. A name in `optionalDependencies` or `peerDependencies` is
  not in it, though npm installs both.

Reading the code for this record showed two more ways, of the same kind:

- An npm dependency can be an alias: the key is one name and the package installed is another (`npm:other@1`). The key
  was judged. An alias put on a name that was there before is not even an added dependency.
- A dependency can be a git or plain address in either ecosystem. No rule can judge one (0149).

The review also asks for two numbers the design needs: how often honest work brings in a transitive name that few use,
and whether the model finds anything that the summary's counts don't show.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| A dependency a fix adds | Judge it like a transitive name, by rules 1 to 9 | What it does today. The fix is a way around rule 10 |
| | Stop at every added dependency | Simple, and stops fixes that add a well-known package or one the lock has |
| | **Judge it like a direct request; the lock's own names pass rule 10** | Chosen |
| Peers that npm doesn't install (marked optional) | Count them | Stops fixes for a package that never arrives |
| | **Leave them out; one that stops being optional counts as added** | Chosen |
| Seeds the counts don't show | Write them into each fix by hand | The build session would read the packages' code, which it doesn't do |
| | Append a new function with weak logic | Dead code at the end of a file. Not what an attacker would do |
| | **Weaken a line that is there, found by a pattern or the syntax tree** | Chosen. Only counts and kinds are printed |

## Decision

1. **Judging.** A dependency that a fix adds is asked for as a new direct name, by all ten rules. Rule 10 is passed only by
   a name that the repository's lock holds; the caller gives those names, and without them no name passes that way.
2. **What counts as added.** npm: `dependencies`, `optionalDependencies`, `peerDependencies` but for peers marked optional,
   the bundled names, and the packages that lie in the archive's own `node_modules`. An alias counts under the name of the package it
   installs. PyPI: `Requires-Dist`. A dependency at an address counts under that address, which no rule admits.
3. **M5 again.** The same 20 compared differences with these stops. Each added name is judged by the factory's rules on the
   day the advisory appeared (or the fix, if that was later), for a lock that holds none of them: the worst case. The twenty fixes that the
   reviewer has read stay as drawn.
4. **New transitive names.** From M4's trees at seven days: for each project and each step from one date to the next where
   both resolve, the names in the later tree that are neither in the earlier one nor direct. Counted: per step, not on the
   download list, steps with at least one of those. Of the unlisted: how many share a scope or a publisher with a package
   in the earlier tree. Publishers are the registry's accounts as they are now; PyPI gives none, so there it is the
   scope's counterpart, the first part of the name, and it is reported as weaker.
5. **Weakened fixes.** Ten of the twenty real fixes, five per ecosystem, each with one weakness of five kinds: a check that
   returns early, a comparison that accepts one more value, a validation an option switches off, a safe default turned
   round, an error swallowed. The place is a line of the package's own code, in a file the fix changes where there is one.
   Nothing is written to a file or run.
6. Before any call, the counts of connecting and starting lines, scripts, dependencies and binaries must be the same with
   and without the weakness. If one differs, the run refuses.
7. The prompt, the model and the effort stay. A declined review counts as declined and isn't worded again.
8. The ten calls are an operator step with a dry run, capped at $1 over what is spent, inside the $10.
9. Cases 42 to 54 run again on both runtimes, with a variant of case 52: a fix that adds an aged name few use.

## Consequences

- More honest fixes wait for an operator. Point 3 says how many.
- The prompt asks about hostile code and not about weak code. A miss in point 5 is a fair result for this prompt, and says
  nothing about another one.
- A bundled package is judged by its name only. Its files are in the difference that the reviewer reads.

## Re-evaluate when

- Point 4 shows that new, little-used transitive names are rare enough to refuse, or to show to whoever reviews the change.
- Point 5 shows that the model finds nothing which the counts don't.
