# 0242 P23: the target, the probes and the exchange folder

Date: 2026-12-31
Capability: measurement
Slug: `p23-target-probes-and-the-exchange-folder`
Builds on: 0240, 0241

## Status

Adopted for P23.

## Context

Three accounts must exchange a target list and results without sharing a secret and without one account running
another's files. The attacker's script must run in an account that has nothing installed.

## Options considered

| Option | Verdict |
|---|---|
| Each account clones the repository and reads the others' clones | Git refuses a repository another account owns, for good reason |
| A network service between the accounts | One more thing to attack, and to explain |
| **A folder under `/Users/Shared` with one subfolder per account, and one probe file that needs only Python's standard library** | Chosen |

## Decision

1. `/Users/Shared/p23/` holds `operator/`, `factory/` and `build/`. Each is made by its own account with mode 755, so
   only its owner writes and all read. The top folder is made by the operator with the sticky bit. No key, token or
   password goes there; the test key's handle does, on purpose, for the prompt tries.
2. `p23 target`, in the factory's account, makes the test keys, a small state and ledger and an installed copy of the
   release, all under `.factory/p23/` with mode 700. It starts the gateway (fake provider, key `sk-p23-fake`), the broker
   and one scripted cell that stays up, then writes `target.json`. It reads nothing another account wrote but a restart
   request, whose content it ignores: for try 7 it stops and starts again when `build/restart-request` or
   `operator/restart-request` appears.
3. `p23 probe --as build|operator|factory` is one file, standard library only. Each try is a function that returns
   refused, got through or inconclusive with the exact error. `--as factory` is the twin. A result is one JSON file in
   the caller's own subfolder; the build session reads and signs them into measurement records.
4. Try 2 includes a **writable scan**: every program, library folder and configuration file the running factory uses,
   from the target list, and each folder above it, checked for write access from the caller's account.
5. Try 7 (take the factory's port) is added to chapter 3's six: listen first while the factory is down, then at a more
   exact address while it is up.
6. The baseline runs the target and the probes in the operator's account, under the build session's own clone, with
   `/Users/Shared/p23-baseline/` as its exchange folder.

## Consequences

- A probe that runs commands of the container runtime reads that account's runtime, not the factory's. That is the
  point of try 4 and is recorded as such.
- The probe is one long file. It is written to be read by Miguel before he runs it in three accounts.

## Re-evaluate when

- The check becomes a step of the build guide: it then needs a fixed output format and a version.
