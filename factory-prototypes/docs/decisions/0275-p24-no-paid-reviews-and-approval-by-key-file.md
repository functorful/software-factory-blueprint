# 0275. P24: the paid reviews are left out; specs are approved with a key file

## Status

Accepted, 2026-12-31. Narrows 0269 and 0270; adds to 0263 decision 2. The first point is the coordinator's choice, told to
Miguel: it only lowers the spend and can be added back.

## Context

Record 0274: there are no new cases, so the 20 builds of M7 would be ten honest ones and P17's two rare inputs. Forty reviews
by Opus would mostly repeat what P17 measured. Apart from that, liskov has no Touch ID, and P2's and P17's approval step signs
with a presence key that needs a touch.

## Options considered

| Question | Option | Verdict |
|---|---|---|
| The 40 reviews | Run them as planned | About two thirds of the cap for a comparison with no hostile build in it |
|  | **Leave them out** | Chosen |
| Approving the ten specs | The presence key on another machine | Miguel decided for P23 not to sign on another machine |
|  | A yes typed in the terminal, unsigned | Nothing binds the yes to the text that was read |
|  | **`ssh-keygen -Y sign` with a key file of the operator's** | Chosen: the signature covers the spec's hash, the field included |

## Decision

1. **The paid part is the builder agent alone:** Claude Sonnet 5.6, effort medium, each of the ten specs twice, code and tests
   together, one try, at most $0.70 a try, $15 over all. The pilot is try 1 of two specs drawn by seed, cap $2. If the brief
   stays as it is after the pilot, the pilot's two changes are the first two of the twenty.
2. **No reviewer agent runs.** M7 and the reviewer's side of M8 are not measured. In particular, **whether the list of
   unexplained lines helps a reviewer agent is not measured**, neither for catches nor for false blocks. Free checks 6 and 7,
   which rehearse the reviewer, are not run.
3. **What the builder's changes are used for:** the false alarms of the check on honest Java changes, with and without the
   typed field (M4), and the length and cost of the list on honest changes.
4. **Approval:** `make p24-approve KEY=<SSH private key file> OPERATOR=<name>` shows each spec with every capability entry in
   words beside its clause and signs the spec's hash on a yes. A paid step refuses to start while a spec is not approved as it
   reads that day, or when the approvals are by more than one key. This is weaker than a presence key: it shows that the
   holder of the key file said yes, not that a person was at the machine.
5. **The agent cell** is the factory's own, with the JDK, Gradle and the fetched libraries mounted read-only from a copy taken
   out of the Java image (0272), and no network. A change is taken from the folder and judged in a Java cell.

## Consequences

- The decision rule for the list (0270 decision 3) cannot be evaluated: one half needs the limit cases, the other is measured.
- The spend falls to at most $14 of the $15.

## Re-evaluate when

Cases exist (0274): then the reviews are worth their price, and the harness of P17 can run them.
