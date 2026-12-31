# 0193 P10's source list keeps its plain-key approval: the gap is accepted, for P10 only

Date: 2026-12-30
Capability: operator approval of the source catalogue (Z0 to Z1), P10 scope
Slug: `p10-plain-key-approval-gap-accepted`
Closes: the open point of 0078 (`p10-approval-shows-consistency-not-presence`), points 3 and 4. Changes nothing else in it.

## Status

Adopted for P10. **Decided by the design review of P17's pull request, not by the operator.** Miguel can reverse it.

## Context

P10's operator signed the hash of the source list with a plain key that any process running as the operator can use. 0078 says what that shows: the list did not change after it was signed. It does not show that a person
approved it. 0078 also left a test that fails once P18's verifier is in the checkout, until the approval becomes a presence signature or a new record accepts the gap. P18 is on `main`, so `make test` has failed since.

## Options considered

| Option | Verdict |
|---|---|
| Move P10's approval to a P18 confirmation with a presence signature | A signature made now says nothing about the fetch of 18 Dec, which is the only one there was |
| Delete the test | The gap would be forgotten, which is what the test is there to prevent |
| **Accept the gap for P10, and tie the test to this record** | Chosen |

## Decision

1. The gap of 0078 is accepted for P10's source list and for nothing else. P10 is finished, its list was fetched once, and it will not fetch again.
2. The test passes only while this record exists and `catalogue.APPROVAL_KEY_KIND` is still the plain operator key. It fails if either changes.
3. **A real factory's source list needs a presence signature.** Changing that list is a change of the factory's setup, and a person confirms it with a key that needs their touch (P18). This record is no precedent for a plain key there.

## Consequences

- `make test` no longer fails on this point, on this branch and on `main` once it is merged.
- Nothing stops `make p10-fetch` from running. That P10 will not fetch again is a decision, not a control.
- To reverse this, write a record that replaces it and change the test with it: committed records are not edited, so this file stays and would keep the test passing.

## Re-evaluate when

- Anyone wants to fetch P10's list again, or to reuse P10's approval code outside P10.
