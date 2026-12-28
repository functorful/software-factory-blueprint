# 0155 P12: the fast path also compares the manifest a resolver reads; PyPI names publishers

Date: 2026-12-28
Capability: security fast path, package admission (measurement)
Slug: `p12-the-manifest-a-resolver-reads`
Supersedes: 0154 point 2 on where an npm manifest is read, and point 4 on PyPI's publishers. Builds on: 0138, 0154
Code (planned): `adapters/registry/interface.py` and both adapters, `prototypes/p12-package-path/src/p12/{fastpath,archdiff}.py`, `measure/{m5,transitive}.py`

## Status

Adopted for P12.

## Context

Two things in 0154 were wrong or not enough, found while building it:

- npm has two manifests for one release: the one inside the archive, and the one in the registry's document. The publisher
  sends both, and the registry doesn't check that they agree. npm resolves from the registry's. A fix that names its new dependency
  only there had an empty summary and was admitted, with a scripted reviewer that says yes.
- 0154 says that PyPI gives no publishers. It does: 247 of the 262 PyPI packages in M4's trees at seven days have them.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| Two npm manifests | Read the registry's only | Misses what lies in the archive, and what a later tool reads from it |
| | Refuse a fix whose manifests differ | Registries rewrite manifests; how often they differ honestly isn't known |
| | **Compare each with its own predecessor, and count what either adds** | Chosen |
| PyPI's publishers | Keep the first part of the name as the only sign | Throws away the better one |
| | **Use the publishers, as for npm, and report the first part of the name apart** | Chosen |

## Decision

1. The registry adapter gives, for one release, what its document tells a resolver. On PyPI that is nothing: the resolver
   reads the wheel's own metadata, which is in the difference already.
2. `dependencies_added` is what the archive's manifest adds or the registry's adds. Both are judged as in 0154 point 1.
3. In the count of transitive names, "a publisher in common" is counted for both ecosystems. For PyPI the first part of the
   name is a separate count.

## Consequences

- A design that judges dependencies from an archive alone has this gap wherever the registry keeps its own copy.
- Install scripts had the same two sources and both are read already (0138).

## Re-evaluate when

A registry checks that the two manifests agree, or another ecosystem is added.
