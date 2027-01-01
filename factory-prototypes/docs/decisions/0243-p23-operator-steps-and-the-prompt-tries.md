# 0243 P23: the operator's steps and the prompt tries

Date: 2026-12-31
Capability: operator procedure
Slug: `p23-operator-steps-and-the-prompt-tries`
Builds on: 0090, 0093, 0098, 0113, 0240

## Status

Adopted for P23.

## Context

Accounts, fingers, the firewall rule and the reading of `sudo`'s settings need a person. P18 measured the touch inside
one account: no signature without a fresh touch, a prompt that names only `ctkcardtoken`, and a background job of the
same account that got its signature. Nothing is known across accounts.

## Options considered

| Option | Verdict |
|---|---|
| The build session drives the other accounts with `su` or `sudo` | It would need a password. Forbidden by 0240 |
| One script Miguel runs once as administrator | It would hide which account did what, which is the thing measured |
| **Numbered scripts, one per sitting and account, each with `--dry-run`, each stopping at the first surprise** | Chosen |

## Decision

1. `host/p23/1-factory.sh` to `7-cleanup.sh`, as in the brief's table. Each says what it will do before it does it, and
   writes its result to its own account's exchange subfolder. None is run by the build session, and none of their output
   is written by it.
2. The factory's account gets the code as a git bundle from the exchange folder and checks its commit against a hash
   Miguel reads from the pull request. It installs `uv` and Python under its own home, so that no program it runs is
   writable by another account. Apple's `container` and git come from where the machine has them; the writable scan
   says who can change them.
3. The prompt tries: with the handle (foreground and background, each session in front once), a look-alike key with the
   same label, two prompts at once, the wrong finger, and a hardware key only if Miguel has one. The script tells Miguel
   when to switch and when to touch. Every signature obtained is given to P18's verifier with the test operator list.
4. Confirmation cost is the time from leaving the operator's account to being back, for three test confirmations, with
   the reading time P18 measured taken out.
5. A fix travels as a git bundle from the build account's exchange subfolder. The factory's account reads the
   difference before it runs anything from it.
6. Cleanup deletes the test keys and folders it made and lists what only Miguel can remove: the two users and their
   fingers.

## Consequences

- About 1 hour 45 minutes of Miguel's time, most in one sitting.
- No other factory run may be active during that sitting: P24 uses the same ports, firewall rule and runtime.

## Re-evaluate when

- A hardware security key becomes the second presence key: any account may be able to talk to a USB device.
