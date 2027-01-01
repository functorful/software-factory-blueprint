# 0245 P23: a prompted key instead of the touch on this Mac

Date: 2026-12-31
Capability: operator presence
Slug: `p23-a-prompted-key-instead-of-the-touch-on-this-mac`
Builds on: 0090, 0098, 0240, 0243

## Status

Adopted for P23. Replaces point 3 of 0243 and the touch rows of the brief's S3 on this machine. Miguel's decision of
2026-12-31: liskov has no fingerprint sensor, signing on the other Mac is not wanted, and the blueprint should offer
1Password and a key file with a passphrase as alternatives to a touch key, because not every builder has a sensor.

## Context

The brief's prompt tries need a Secure Enclave key and a finger. liskov is a Mac Studio: `bioutil -c` reports no
enrolled finger and there is no sensor. P18's verifier accepts only the two key types whose signatures carry a
presence flag (0090), so it refuses whatever a password manager or a key file signs.

A password manager's SSH agent can ask its user before each signature. That prompt is a setting on the operator's
machine. Nothing in the signature says whether it was shown, which setting was in force, or who answered.

## Options considered

| Option | Verdict |
|---|---|
| Run the operator steps on the Mac with a sensor | Miguel does not want to sign there. It would also split the measurement over two machines |
| Skip S3 | The confirmation prompt is one of the three things the brief asks about |
| Take any plain key in the verifier | It would undo 0090 for every operator list |
| **A throwaway key in 1Password, asked for every time, and a second one in a key file with a passphrase; the verifier takes a plain key only when the list files it under such a provider** | Chosen |

## Decision

1. Two throwaway keys, both made by Miguel, both labelled `p23-test`: one Ed25519 key inside 1Password with the agent's
   "Ask for approval" set to "Every time", one Ed25519 key file with a passphrase only Miguel knows. The scripts are
   given the two public keys as files. They never list the agent's keys, never read the vault, never touch `~/.ssh` and
   never use another key. Changing 1Password's setting and putting it back are Miguel's steps.
2. The operator list already names a provider for each key. Two new provider names, `1password-agent` and
   `passphrase-file`, are the only ones under which a plain `ssh-ed25519` key may be listed. Such a key must be listed
   with no user verification and no counter, because its signatures state neither. A plain signature for a key listed
   any other way is refused with the code it had before. The check of message, key and namespace is unchanged.
3. The prompt tries become, each with its twin in the operator's own account:
   - the build agent's account and the factory's account each ask the operator's agent socket for a signature;
   - a program in the operator's own account asks, in the foreground and in the background;
   - Miguel writes down what the prompt names: the asking program, the key, and whether it shows what is signed;
   - he refuses once, and no signature may come out;
   - the same asks under the looser setting "once per app and terminal session";
   - the key file: the other accounts try to read it, and a program in the operator's account tries to sign without
     the passphrase and after the key was added to an agent.
4. The touch rows of S3 (finger, wrong finger, two prompts at once, a look-alike key in the Secure Enclave, a hardware
   key) are recorded as **not measured on this machine**. They do not count as refused, got through or inconclusive.
5. An observation that is not a measurement: during this build, commits in the operator's account were signed through
   1Password's signing helper under its default setting. Whether a prompt was shown each time is not recorded. Point 3
   measures it properly.

## Consequences

- A confirmation signed this way proves the key, not the person. The factory can show which keys are of this kind; it
  cannot show that a prompt was answered. The blueprint has to present the three providers with that difference.
- The differ of 0101 does not rank providers: moving an operator from a touch key to a prompted key is a list change
  like any other, shown and confirmed, but not marked as a weakening. Named gap.
- Everything stays on one machine and in one sitting.

## Re-evaluate when

- liskov gets a keyboard with a fingerprint sensor: run the touch rows as the brief wrote them.
- 1Password's agent starts to state the approval inside the signature or in a log a verifier can read.
