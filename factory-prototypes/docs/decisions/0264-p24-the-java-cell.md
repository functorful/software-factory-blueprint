# 0264 P24: the Java cell

Date: 2026-12-31
Capability: sandbox image; Java toolchain
Slug: `p24-the-java-cell`
Builds on: 0019 (reproducible cell image), 0026 (gate cell), 0044 (dependency environments), 0260

## Status

Adopted for P24 alone. It is no decision on a Java ecosystem for the gates.

## Context

The check compiles Java that a hostile author wrote, the list of unexplained lines runs the product's tests many times, and
the builder and reviewer agents need a JDK. None of this may run on the host, and a cell has no network. glacier-backup builds
with Gradle 9.4.0 on JDK 21 and resolves about 200 libraries and plugins.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| Dependencies | A per-repository environment built by Z1 through the mirror (0044) | Right for a gate, and it needs a Maven adapter for the mirror. That is a prototype of its own |
|  | **Fetched once when the image is built, from the public repositories, and listed with their hashes** | Chosen. P24 does not check new dependencies (P12 does) |
| How the tests run | `javac` and the JUnit launcher by hand | Fast, but not what the product's own build does: annotation processors, a generated source, a system property |
|  | **The product's own Gradle build, offline** | Chosen. Slower, and the same as the product's CI |
| JDK | Debian's package | Bookworm has 17 |
|  | **Eclipse Temurin 21, one archive pinned by SHA-256** | Chosen |
| Images | One for everything | The agent cell has the guard and the agents; a cell that only judges needs neither |
|  | **One Containerfile on two bases: the gate cell's base for judging, the factory's agent cell for agents** | Chosen |

## Decision

1. `prototypes/p24-capability-check/cell/Containerfile` adds to a base image: Temurin 21 and Gradle 9.4.0, each pinned by hash;
   glacier-backup at `38f9e94`; and a Gradle home filled by one offline-capable build of that tree. The build context is made
   by a script from the local clone and holds nothing else.
2. In a cell the Gradle home is read-only dependency storage; Gradle's own state goes to a temporary folder. Every Gradle call
   is `--offline`.
3. **Judging cells** (the check, admission, the unexplained lines) run with no network, as gate cells do, start one job, print
   one result line and are removed. Their output is bounded as in 0038.
4. **Free check 2:** the product's unit tests pass in the judging cell. The number that pass is recorded; the brief says 221.
5. The image's digest, the JDK's and Gradle's hashes and the list of fetched files with their hashes go into every record.
6. The Java cell is P24's. It is in no gate set and changes no gate.

## Consequences

- The image is large, and its build needs the network once.
- Libraries arrive without the package path's checks. For a product the factory really builds, that is P12's work.
- The second and third histories compile with plain `javac` and a few jars in the same image, with annotation processing off.

## Re-evaluate when

- Java becomes an ecosystem of the gates: then environments, mirror and test results follow 0044 and 0046.
