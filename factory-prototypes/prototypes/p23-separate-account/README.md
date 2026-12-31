# P23: separate accounts on one Mac

Throwaway prototype. On one Mac, the factory gets a macOS account of its own and the build agent another. P23 asks
whether that keeps the factory's keys, its state and its confirmation prompt out of reach of a program in another
account, and whether the factory still works that way (attack paths K1 and S3).

The brief is [docs/briefs/p23-separate-account.md](../../docs/briefs/p23-separate-account.md); decision records 0240
to 0245.

**Status: being built.** No measurement has run yet. On the machine it is built on (liskov, a Mac Studio) there is no
fingerprint sensor, so the confirmation key is a throwaway key in 1Password and one in a key file with a passphrase
([0245](../../docs/decisions/0245-p23-a-prompted-key-instead-of-the-touch-on-this-mac.md)); the brief's touch rows are
not measured on this machine.

## Guesses tested

| Id | Guess | Measured by | Result |
|---|---|---|---|
| H1 | From the build account, all six tries fail once the gateway asks for a token and the factory's folder is closed | M1 | Open |
| H2 | From the operator's account they fail too, as long as `sudo` needs a password | M1 | Open |
| H3 | At least one program or folder the factory uses can be changed from the operator's account until the factory has its own tools | M2 | Open |
| H4 | Another account gets no factory signature, even with a copy of the key's handle | M3 | Open, recast for a prompted key (0245) |
| H5 | Another account can still raise a prompt that looks the same | M3 | Open, recast for a prompted key (0245) |
| H6 | The factory's own tests pass in its own account, with the host firewall rule installed from the operator's account | M4 | Open |
| H7 | The factory keeps working while its session is in the background | M4 | Open |
| H8 | Its notifications do not reach the operator in another session | M5 | Open |
| H9 | Confirming in the factory's account adds less than a minute per confirmation | M5 | Open |
| H10 | A fix can travel from the build account to an installed release without either account reading the other's files | M6 | Open |

G79 and G111 to G115 are the register's guesses; their values come with the measurements.

## How to run

    make p23-unit     # the unit suite: admission by run token, the judge, the prompted key in P18's verifier
    make p23          # everything that needs no operator: the unit suite and the baseline in one account

The baseline starts a target factory with a cell in the account that runs it and tries everything from that same
account; it shows that each try works where nothing separates attacker and factory. It needs Apple container and
programs that may use the local network.

Miguel's steps are the numbered scripts in [host/p23/](../../host/p23/). Each takes `--dry-run`, says what it will do
before it does it, and stops at the first surprise. The build session never runs them.

## Where things are

| What | Where |
|---|---|
| The target: a factory that stays up with one cell, and writes what an attacker may know | `src/p23/target.py` |
| The probes: one file, standard library only, run from any account | `src/p23/probe.py` |
| The judge: attacker result and twin result to a verdict, and the decision table's row | `src/p23/judge.py` |
| What the local model wrote, and how it went | `local-model/assignments.jsonl`, `local-model/model.json` |
