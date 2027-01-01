# 0241 P23: the gateway answers a registered run that shows its token

Date: 2026-12-31
Capability: model gateway, resource broker
Slug: `p23-gateway-and-broker-ask-for-a-run-token`
Builds on: 0006, 0009, 0168

## Status

Adopted for P23. A change to shared code (`shared/factory/netsvc.py`, `gateway.py`, `orchestrator.py`, the agent
adapters and the scripted agents). Supersedes the sentence of `netsvc.py` that serves loopback "for host-side tests".

## Context

`RunRegistry.allowed` returns true for every loopback address. The brief's author sent one call from loopback with no
registered run and no token: the gateway answered 200, sent the provider key upstream and charged the run
`unregistered`. So any program of any account on the Mac can spend the factory's money. An address cannot be the whole
answer either: a host process that connects to the cell network's host address arrives from inside the registered
subnet, and another account may start a cell of its own in that range.

## Options considered

| Option | Verdict |
|---|---|
| Only stop serving unregistered loopback | Leaves the host's own address on the cell network, and a foreign cell in the range |
| A Unix socket with file permissions | Cells are virtual machines and reach the host over a network only |
| Mutual TLS per cell | A certificate authority and client configuration for every agent: too much for the question |
| **A random token per run, carried as the placeholder API key every agent already sends** | Chosen |

## Decision

1. The registry admits a peer only inside a registered run's network. Loopback alone is worth nothing. A host-side
   session that wants loopback registers it, as P10, P11, P12 and P22 already do.
2. A registration can name addresses inside its network that are never a cell, and the control plane names the host's
   own address on the cell network. A host process that connects to that address is refused at the connection.
3. Each run gets a **run token**, 32 random hex characters, apart from the guard's cell token of 0021. The guard's token
   stays hidden from the agent; the run token is the agent's to send. It reaches the agent as `ANTHROPIC_API_KEY`
   through `CellEndpoints.api_key`, and the scripted agents read the same variable.
4. For a run registered with a token, the gateway takes it from `x-api-key` or a bearer `Authorization` header and
   compares in constant time. Without it the call ends with HTTP 403 before any body is parsed, nothing goes upstream,
   nothing is charged, and the ledger gets `peer-rejected` with the reason `run-token`.
5. A run registered with no token is served by address, as before. This is for the host-side sessions of 1, which hold
   a real key only in an operator's shell. The record names it as a gap, and P23 does not close it.
6. The broker gets 1 and 2. Its package and git routes cannot carry a header without changing every package manager's
   configuration in the cell image, so its token check stays with the guard's events (0021). What a foreign caller
   reaches at the broker is measured by try 3 and reported.

## Consequences

- The token is in the cell's environment, which the Apple container adapter passes on the command line (`-e`). Other
  accounts may read command lines. Try 1 measures this, and a repair passes the environment by file.
- An agent can read its own run token. It gives the agent nothing it does not have: its cell's own calls.
- The cell image changes (a scripted agent reads the variable), so its tag changes and the image is built again.
- Unit suites that called the gateway from an unregistered loopback address would now fail; none does.

## Re-evaluate when

- Cells run behind a relay again in a real factory (Podman): every cell then arrives from loopback, and the token is the
  only thing that tells runs apart.
- The broker serves anything that costs money or leaves the machine on a caller's word.
