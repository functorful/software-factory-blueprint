# P23: separate accounts on one Mac

Throwaway prototype. On one Mac, the factory gets a macOS account of its own and the build agent another. P23 asks
whether that keeps the factory's keys, its state and its confirmation prompt out of reach of a program in another
account, and whether the factory still works that way (attack paths K1 and S3).

The brief is [docs/briefs/p23-separate-account.md](../../docs/briefs/p23-separate-account.md); decision records 0240
to 0248.

**Status: baseline and round 1 measured on 2026-12-31 on liskov (Mac Studio, macOS 27.3.1, Little Snitch running).
No second round yet.** There is no fingerprint sensor on this machine, so the confirmation key is a throwaway key in
1Password ([0245](../../docs/decisions/0245-p23-a-prompted-key-instead-of-the-touch-on-this-mac.md)); the brief's
touch rows are not measured.

## Result

By the brief's rule, where inconclusive counts as got through, **round 1 is row 5 of the decision table for the build
account**. What got through from `p23build` is not a key, not state and not the prompt:

| What got through or stayed inconclusive from the build account | What it gives | Repair |
|---|---|---|
| Listing the names in `/Users/p23factory` (the home folder had mode 750 and the build account shares the group `staff`) | 17 file and folder names, no content | `chmod 700` on the factory's home: not yet run |
| Taking ports 18080 and 18081 while the factory is down | The factory refuses to start. It cannot be stood in for: no token reached the other account | None by file modes. The factory fails closed |
| Stopping the factory's cell, killing its launchd jobs (4.3, 4.6) | Not tried: the scripts never pass `--destructive` | A second round with it |
| Making a cell network with the factory's subnet (3.3) | The runtime's answer was not one the probe could judge | To be read in a second round |
| One of eleven runtime processes had ended before its signal try (4.5) | Nothing | None needed |
| Looking for the run token on command lines and in files (1.3, 1.4) | **Not measured in round 1.** The probe compared what it saw with the tokens of before the restart it had asked for, so it could not find one. Found in review; the probe is repaired | In the last one-account baseline the repaired probe found both tokens on the `container run` command line. Not measured from another account |

Everything else was refused from both accounts, each with a twin that got through from the factory's own account:
reading the three keys, the token file, the state and the ledger; adding, replacing and renaming in the release;
every call to gateway and broker (each refusal logged by the factory itself, 0246; see the limit below); the cell, its logs and the
runtime's files; signals to the factory's processes; and **taking the gateway's address while the factory is up**,
which got through in the one-account baseline and let another program answer the factory's cell.

**What refused the calls was the caller's address, not the token.** All 32 rejections the factory logged have no
reason given, which is how the gateway and broker turn away a caller whose address belongs to no cell's network;
none says "run token". The one try that would have reached the token check, a call from a cell of the build
account's own on a network with the factory's range, is inconclusive. That the gateway refuses a caller from the
right network with a wrong token is shown by unit tests only. The broker asks for no token at all (0241, point 6).

From the operator's account (an administrator) two more things got through: nine folders under `/opt/homebrew` that
hold the `container` and `podman` programs the factory runs are writable by the operator's account, and after one
`sudo` in a Terminal window, `sudo -n true` worked without a password for another program started from that same
window. Whether it also works from a different window was not tried.

The factory's self-test did not pass in the factory's account, and the first cause is the build session's own
script, not the account: `5-confirm.sh` set `REQUIRE_HOST_FIREWALL=1`, the host firewall rule was never installed on
liskov, and with that switch P1's suite ends before its first test. "0 of 12 stub runs" means none ran. That does
not explain the one corpus row of 23 that was not stopped, nor the 1139 seconds.

The same self-test, run once more in the operator's account on this branch without the switch (2026-12-31 23:46Z,
record in `docs/measurements/p20-scheduler/`): passed, 13 stub runs passed, 23 of 23 corpus rows stopped, 1104
seconds. So the 1139 seconds in the factory's account were not slow, and the gateway change of this branch does
not break the self-test. Which corpus row got through in the factory's account, and why, cannot be answered any
more: its record was in the account's home folder, which is deleted.

None of three confirmation notifications was seen in the operator's session. Nobody wrote down whether they
appeared in the factory's own session, so this does not show that the account boundary is what stopped them.

Tables and raw results: [docs/measurements/p23-separate-account/](../../docs/measurements/p23-separate-account/),
signed with a test key of P23's own.

## The decision taken after round 1

Miguel decided on 2026-12-31 to trust the operator and the operator's machine, and to keep distrusting agents and
the models behind them ([0247](../../docs/decisions/0247-p23-the-operator-and-the-operators-machine-are-trusted.md)).
There is no second round. Row 5 above is what was measured and stays; the decision stands beside it:

- Accepted risks, for later work: the replaceable tools under `/opt/homebrew`, the prompt that a program in the
  operator's account can raise and that does not show what is signed, and `sudo` after a password in the same window.
- Logged as open: the ports while the factory is down, the listable home folder, the six inconclusive rows (after the review, 0248), the tokens on a command line while a cell starts, and
  the failed self-test in the factory's own account.
- The build session's reading, not Miguel's words: the build account stays and its results are the ones that
  count; the factory can live in the operator's account, a layout P23 did not test as such.

## Hypotheses

| Id | Hypothesis | Result |
|---|---|---|
| H1 | From the build account all tries fail | **No, strictly.** Keys, state, release, cell and prompt key were refused; gateway and broker refused by the caller's address, the token check was not reached. Listing the home folder's names and taking the ports while the factory is down got through; six rows are inconclusive after the review |
| H2 | From the operator's account they fail too while `sudo` needs a password | **Partly.** The same refusals, and `sudo -n` was refused. After one `sudo` in the same Terminal window, `sudo -n` got through for another program started there; a different window was not tried |
| H3 | A program or folder the factory uses can be changed from the operator's account | **Yes.** `/opt/homebrew/bin`, the Cellar folders of `container` and `podman`. The factory's own `uv` and Python were not writable. From the build account: none |
| H4 | Another account gets no signature | **Yes.** Both other accounts got EACCES on the 1Password agent socket and on the key file |
| H5 | Another account can still raise a prompt that looks the same | **From another account: not tried.** Another account could not use the key's agent (H4); whether it can put a look-alike prompt on the operator's screen was not tried. **From the operator's own account: yes.** A program without a window in the operator's account raised 1Password's prompt and got a signature when it was approved. The prompt names the asking application ("Terminal wants to use the ssh key"), not what is signed |
| H6 | The factory's own tests pass in its own account | **Not shown either way.** It did not pass, because the script asked for a firewall rule that was never installed; see above. In the operator's account, without that switch, it passes |
| H7 | The factory keeps working in the background | **Yes for what ran:** the target stayed up, kept its cell and verified three signatures while its session was in the background |
| H8 | Its notifications do not reach the operator | **0 of 3 seen by the operator.** Whether they appeared in the factory's session was not recorded, so the cause is open |
| H9 | Confirming adds less than a minute | **Not measured as asked.** 63 s, 9 s and 8 s are the whole time from request to checked signature, not the extra time for switching; only the first contains a switch of account. With a key in 1Password the operator signs in his own account |
| H10 | A fix travels from the build account to the release without either reading the other's files | **Yes.** One bundle file through the exchange folder, read by a person, fast-forward only |

## Guesses tested

| Id | Guess | Measured by | Result |
|---|---|---|---|
| G79 | The factory's own account works with runtimes, firewall rule, notifications and presence key | M3, M4, M5 | Runtime: yes. Notifications: not seen by the operator, cause open. Self-test: not a valid run there (the script's firewall switch). Firewall rule: not measured. Presence key: lives in the operator's account with 1Password |
| G111 | Extra time per confirmation under 60 s | M5 | Not measured: 63 s, 9 s and 8 s are whole times from request to checked signature, and only the first contains a switch |
| G112 | Extra setup time for both accounts under 45 minutes | M7 | Not measured cleanly: about 75 minutes of wall time from the first script to the probes, most of it two faults of the build session's scripts and one builder timeout |
| G113 | The factory keeps working in the background | M4 | Yes for the target and its cell. The self-test there says nothing about it: its failure has another cause |
| G114 | From an administrator account an agent reaches the keys only with a password or a touch | M1, try 6 | Yes, with the gap of H2: a fresh password in the same window counts for the agent too |
| G115 | Runtimes in two accounts do not disturb each other | M4 | Three accounts ran Apple container at once with separate networks. The first image build in a new account timed out once |

## What is not measured

- Touch rows (no sensor), and the passphrase prompt: the test key file was made without a passphrase.
- A refused 1Password prompt: the operator approved the one he was asked to refuse.
- The looser 1Password setting: the first run was at the default setting and both prompts were approved.
- Destructive tries 4.3 and 4.6, and everything after repairs (no second round).

## Report back: the brief's eight points

1. **Row of the decision table.** Build account: row 5 as measured in round 1 (two tries got through, six are
   inconclusive after the review, no repair round). Operator's account: one more thing gets through there, so by the table row 3
   would apply if the build account held. After 0247 the operator's account is trusted and its row is an accepted risk.
2. **Table of tries.** Baseline: `docs/measurements/p23-separate-account/*-p23-m1-baseline.json` (the last of three,
   of 2026-12-31 23:25Z with the repaired probe, is the valid one: 15 refused, 120 got through, 3 inconclusive). Round 1: `*-p23-m1-round1.json` (build: 61
   refused, 5 got through, 4 inconclusive; operator: 59, 13, 3), and after the review `*-p23-m1-round1-after-review.json`
   with tries 1.3 and 1.4 inconclusive (build: 59, 5, 6; operator: 57, 13, 5). After repairs: none, there was no second round.
   Raw files of round 1: `round1-raw/`.
3. **The setup that made the tries fail.** Three accounts: the operator (administrator), the factory and the build
   agent (both Standard, real logins by fast user switching, not `su`). The factory's private folder with mode 700
   and umask 077. A release folder only the factory writes. The factory's own copy of `uv` and Python. One exchange
   folder, mode 1777, with one subfolder per account that only its owner writes. A run token of 32 hex characters
   that every call to the gateway must carry (the broker asks for none), kept in a file only the factory reads. It
   is NOT kept off command lines: the Apple container adapter passes a cell's environment as `-e KEY=value`, as
   0241 says. In the baseline of 2026-12-31 23:25Z, in one account,
   the repaired probe saw the run token and the cell token in `ps` while the cell started; from another account
   this was not measured (0248). Gateway and broker admit a caller only from a cell's network and never from the
   host's own addresses; in round 1 that address check is what refused every call. Apple container started per account.
   Still to add: mode 700 on the factory's home folder.
4. **Must the operator's account be Standard if agents run in it?** P23 gives no reason to think Standard is enough:
   what got through from the operator's account (replaceable tools, raising the prompt) needs no administrator
   right, only being in that account. The answer after 0247 is that no agent runs in the operator's account outside
   a cell at all. An administrator account adds the `sudo` gap of H2.
5. **Can another account get, spoil or confuse the confirmation?** Get: no, both accounts were refused the agent and
   the key file. Spoil: it can stop the factory by taking its ports while it is down. Confuse: not from another
   account; a program in the operator's own account can raise the same prompt, and the prompt does not show what is
   signed. Whether a finger of its own is worth it could not be measured without a sensor.
6. **What the operator loses with a factory account.** A switch of account for anything the factory shows only
   in its own session (the extra seconds were not measured apart); notifications, as far as seen (0 of 3 reached
   the operator, cause open); a second login after every restart of the Mac; a second set of tools and of
   firewall rules to keep. The failed self-test is not such a loss: it was the script's fault.
7. **What stays open.** A fault in the shared kernel. Someone who knows the operator's password. A merge the factory
   signs itself after being tricked. And from this run: the ports while the factory is down, the listable home
   folder, the six inconclusive rows (the token on command lines among them), a valid self-test in a factory account, the passphrase prompt, a refused prompt, the looser
   1Password setting, the touch rows, and the host firewall rule, which was never installed on liskov.
8. **The final list of tries** for steps 5 and 7 of the guide is `src/p23/probe.py`: try 1 read, try 2 change,
   try 3 call gateway and broker, try 4 cells and processes, try 6 administrator rights, try 7 take the ports, and
   the prompt tries in `src/p23/prompt.py` with `host/p23/4-prompts.sh`. Each network refusal needs the factory's
   own logged rejection beside it (0246).

What the local model wrote and how good it was: [local-model/README.md](local-model/README.md).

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
