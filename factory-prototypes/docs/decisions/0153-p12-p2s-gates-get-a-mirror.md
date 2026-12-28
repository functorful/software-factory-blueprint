# 0153 P12: P2's gates get a mirror

Date: 2026-12-28
Capability: build cell network, in P2's sessions
Slug: `p12-p2s-gates-get-a-mirror`
Builds on: 0144 (build cells reach the mirror only), 0160 (P2's ports, in turns), 0167 (P2's workers)
Code (planned): `prototypes/p2-end-to-end/src/p2/{bench,session}.py`

## Status

Adopted for P12.

## Context

P2 was built beside P12 and is merged into P12's branch before either is in `main`. Git reports three conflicts, all of
them two additions in one place. A fourth is not reported: P2 makes its environments without an edge, and since 0144
nothing is built without one. On the merged code each of P2's builds ends with `no-route-to-a-mirror`. The host-only
suites don't show it, because they build nothing.

P2 judges in two ways:

- **In a session**, beside a control plane whose broker holds the port that build cells may reach.
- **On a bench alone** (the references, the corpus, the second look). It holds no port, so that it can run beside another
  prototype's cells.

## Options considered

| Option | Verdict |
|---|---|
| Let a build without an edge use an open network again | Refused. It takes back 0144 for everybody |
| A mirror for as long as a bench is open | Works, but a bench then holds the port all the time and can't run beside other cells |
| **In a session, the plane's broker serves the mirror. A bench alone serves one only while it builds** | Chosen |

## Decision

1. A bench has a mirror that knows the names in the locks of P2's two repositories and of the gates' tools, and no others.
2. A session gives that mirror to its control plane and starts the plane before it builds, as P14's session does (0144).
3. A bench alone opens the broker's port for the length of one build and closes it again. With the environments in the
   cache it never opens it. If another process holds the port, the build fails; it doesn't fall back.
4. The merge is a merge and not a rebase: signed records name the commits they were made from, and the history shows that
   records came before code.

## What is run again

No paid run and no operator step. P2 changes neither the package rules nor the mirror nor G0, on which P12's answers rest.
It does change G1 and G3, so a few of M7's "merged" and "stopped by a later gate" could come out differently today; no
answer rests on them. P2's results stay as signed, for the gate set they name.

Free suites on the merged code: the host-only suites, the corpora of P12, P14, P15 and P2, and P2's references and cells.
P12's corpus is signed again, on both runtimes.

## Consequences

- P12's code is part of the gate set, so the gate set has changed since P2's pilot, and the sandbox and the environments
  with it. A further paid run of P2 would have to judge its patches again first. None is planned.
- A session of P2 needs the registries, or a filled cache, when it builds an environment for the first time.

## Re-evaluate when

- P2 or another prototype judges on benches in several processes at once: two builds would then want the same port.
- A factory runs its gates on another machine than its broker.
