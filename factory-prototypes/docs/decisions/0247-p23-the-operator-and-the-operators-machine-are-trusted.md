# 0247 P23: the operator and the operator's machine are trusted

Date: 2026-12-31
Capability: threat model
Slug: `p23-the-operator-and-the-operators-machine-are-trusted`
Builds on: 0240, 0243, 0245, 0246

## Status

Adopted. Miguel's decision of 2026-12-31, after round 1 of P23: "Lets trust the operator machine and the operator,
what isn't trusted are the agents and the models that power them." He accepts the risks listed below and will work
on them later. The measured result of round 1 stands beside this decision, not replaced by it.

## Context

Round 1 measured row 5 of the brief's decision table for the build account, under the rule that an inconclusive try
counts as got through. What got through was not a key, not state and not the confirmation key (see the README).
From the operator's own account more got through: the tools the factory runs can be replaced through Homebrew's
folders, and a program without a window can raise the 1Password prompt, which does not show what is signed.
Closing these means a factory account of its own with its own tools, and that account cost a failed self-test,
lost notifications and an hour and more of setup.

## Options considered

- A second round with repairs, and a factory account with its own copies of every tool. Not now: Miguel judges
  that it makes everything much more difficult for the gain.
- A virtual machine for the factory. Discussed in the project chat; a possible follow-up, not tested.
- Trust the operator and the operator's machine; keep distrusting agents and models. Chosen.

## Decision

1. The operator and the programs of the operator's own account are trusted. Agents and the models behind them are
   not, wherever they run.
2. No second round of P23. The gaps are logged, not repaired.
3. Accepted risks, to be worked on later:
   - programs the factory runs (`container`, `podman` under `/opt/homebrew`) can be replaced from the operator's
     account;
   - a program in the operator's account can raise the confirmation prompt, and the 1Password prompt names the
     asking application, not what is signed;
   - after `sudo` in a Terminal window, another program started from that window has `sudo` without a password.
4. Logged as open, without more runs:
   - the build account can take the factory's ports while the factory is down, and the factory then refuses to
     start;
   - the build account can list the names in a home folder until its owner sets mode 700;
   - four inconclusive rows of round 1 (stopping the cell, killing its launchd jobs, a cell network with the
     factory's subnet, one process that had ended);
   - the factory's self-test did not pass in an account of its own, cause unknown.

## What follows from it (the build session's and the coordinator's reading, not Miguel's words)

- An agent outside a cell is still an untrusted agent on a trusted machine. The build account stays, and the
  results from `p23build` are the ones that count.
- With a trusted operator account the factory can live in the operator's account and needs none of its own. That
  avoids the lost notifications, the account switching and the unexplained self-test failure.
- P23 did not test that layout. What round 1 shows for it: `p23build` was refused the operator's 1Password agent
  socket and the operator's key file (both EACCES), and the gateway and broker refused every caller without the run
  token whatever account it came from, the same account included (baseline). What it does not show: that the
  factory's state folder in the operator's account is closed to the build account. That depends on the folder's
  mode, which the factory has to set to 700 itself and check at start, because macOS home folders are readable.

## Consequences

The design keeps two accounts, operator and build agent, not three. A malicious program that reaches the operator's
account is outside what the factory defends against on this machine, and the documents must say so.

## Re-evaluate when

An agent is to run outside a cell in the operator's account; or the factory moves to a machine that others use; or
the work on the accepted risks starts.
