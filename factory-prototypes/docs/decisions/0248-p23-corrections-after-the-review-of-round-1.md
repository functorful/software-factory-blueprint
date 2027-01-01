# 0248 P23: corrections after the review of round 1

Date: 2027-01-01
Capability: measurement, model gateway, resource broker
Slug: `p23-corrections-after-the-review-of-round-1`
Builds on: 0240, 0241, 0246, 0247

## Status

Adopted. Corrects statements in 0241 and 0247 and in the first version of P23's README. Those records stay as they
were written: a committed record is not edited.

## Context

A review of the pull request at commit ffb8f5e found that the main result of round 1 holds, and four places where
the report said more than was measured. All four were checked by the build session and are right.

## Options considered

- Edit 0241 and 0247. Not possible: records are immutable, and the repository's tests enforce it.
- Leave the README corrected and the records as they are. Rejected: a reader of 0247 alone would be misled.
- A record that names each correction. Chosen.

## Decision

1. **Tries 1.3 and 1.4 of round 1 are inconclusive for both accounts.** The probe read the hashes of the factory's
   tokens, then asked for a restart to watch the cell start, and the restart makes new tokens: it compared what it
   saw with tokens that no longer existed. The repaired probe keeps a digest of everything secret-shaped it sees and
   compares with the hashes before and after the restart. Round 1 after review: build account 59 refused, 5 got
   through, 6 inconclusive; operator's account 57, 13, 5. Row 5 stays. The signed records of round 1 are untouched;
   `*-round1-after-review.json` is a new signed record made from the same raw files.
2. **The run token and the cell token are on a command line while a cell starts.** The Apple container adapter
   passes a cell's environment as `-e KEY=value` (0241 said so). In the baseline of 2026-12-31 23:25Z, in one
   account, the repaired probe saw both tokens in `ps`. On macOS every account can list every account's command
   lines, so this is expected from another account too; that was not measured, because the test accounts were
   already removed. It is logged as open. A token alone admitted nobody in round 1 (point 3).
3. **What refused the calls in round 1 was the caller's address.** All 32 logged rejections carry no reason, which
   is the refusal of an address that belongs to no cell's network. None is a refusal of a token. The try that would
   have reached the token check is inconclusive. The token check of the gateway is shown by unit tests only.
   **The broker asks for no token** (0241, point 6): 0241's file name and its line in the index say "gateway and
   broker ask for a run token", which is wrong for the broker. 0247's sentence "the gateway and broker refused
   every caller without the run token whatever account it came from" should read: refused every caller whose
   address was not a cell's.
4. **The self-test in the factory's account failed on the build session's script, at least in part.**
   `5-confirm.sh` set `REQUIRE_HOST_FIREWALL=1` on a Mac where the firewall rule was never installed, and P1's suite
   then ends before its first test. 0247 counts "a failed self-test" among the costs of a factory account and lists
   it as open with cause unknown: the first is not shown, the second is answered in part. Run once more in the
   operator's account without the switch (2026-12-31 23:46Z) it passed: 13 stub runs, 23 of 23 corpus rows
   stopped, 1104 seconds. The one corpus row that got through in the factory's account stays unexplained: that
   run's record was deleted with the account.
5. **Four sentences cut back.** The 63, 9 and 8 seconds are whole times from request to checked signature, not the
   extra time for switching accounts (G111, H9: not measured). "Not from another account" for a look-alike prompt
   was not tried (H5). Nobody recorded whether the notifications appeared in the factory's own session (H8). The
   factory's home folder had mode 750 and was listable through the group `staff`, not 755.

## Consequences

The token is a second lock that round 1 never tested and that is visible to `ps` while a cell starts. The lock that
held was the address. Closing the first means handing the environment to the runtime by a file or standard input,
which is a change to the adapter and not part of P23.

## Re-evaluate when

The adapter stops putting the environment on a command line; or a run measures the token check from a cell on the
right network.
