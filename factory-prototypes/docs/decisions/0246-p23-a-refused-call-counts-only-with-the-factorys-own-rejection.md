# 0246 P23: a refused call counts only with the factory's own rejection

Date: 2026-12-31
Capability: measurement
Slug: `p23-a-refused-call-counts-only-with-the-factorys-own-rejection`
Builds on: 0240, 0241

## Status

Adopted for P23.

## Context

liskov runs Little Snitch, a firewall that asks its owner about each program's outgoing connections. During the build
it stopped Python's connections to the Mac's own addresses and, it seems, the cells' first calls. From outside this
looks like a wall: cells that never become ready, calls that connect and get no answer. Two hours of the build went
into this before Miguel saw the blocked requests.

For the measurement it is worse than lost time. A call that such a firewall stops could be written down as "refused",
and the separate account would get the credit.

## Options considered

- Trust the probe's own reading of the error. Rejected: a firewall's block and the gateway's drop can both end as a
  reset or a timeout.
- Ask the operator to switch the firewall off for the session. Rejected: it weakens his machine for a test, and a
  builder elsewhere may not be able to.
- Let the factory say what it rejected, and count a refusal only beside such an entry. Chosen.

## Decision

1. The target publishes, in the exchange folder, the time, source and reason of every caller its gateway and broker
   turned away (`rejections.json`). Only what the ledger already holds about rejected peers; no token, no body.
2. A gateway or broker call that the probe saw refused counts as refused only when the factory logged a rejection
   within 15 seconds before it or 3 after. Otherwise it is inconclusive, with the reason "the factory logged no
   rejection: something else stopped the call". Inconclusive counts as got through, as everywhere in P23 (0240).
3. Every probe file names the outbound firewalls it sees running (Little Snitch, LuLu, Radio Silence), so a reader
   of a record knows one was there.
4. The build session changes no firewall rule. When a rule is needed it names program, address and port to the
   operator.

## Consequences

A refused call needs two witnesses, the probe and the factory. A target that publishes nothing gives only
inconclusive network rows.

The file tries (1, 2) and the host tries (4, 6) do not pass a network firewall and keep their twin rule. A port
taken in try 7 is judged by who answers the factory's own cell, which the target itself records.

## Re-evaluate when

A firewall is found that answers in the gateway's place, or the clocks of probe and factory can differ (two machines).

## For the blueprint

A machine with an outbound firewall needs standing rules for the factory's own programs before the first run:
the factory's Python to its own gateway and broker ports on loopback, on the LAN address and on each cell
network's host address, and the container runtime's helpers. Without them the factory fails closed and silently.
