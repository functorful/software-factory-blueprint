"""0245: P18's verifier takes a plain Ed25519 signature only for a key the operator list files under a provider that
asks a person before each signature. Everything it refused before, it still refuses."""

from __future__ import annotations

import subprocess

import pytest
from p18 import codes, policy, sshsig
from p18.seed import key_entry, operators_file

pytestmark = pytest.mark.unit

SSH_KEYGEN = "/usr/bin/ssh-keygen"
MESSAGE = b"p23 test message"
PRINCIPAL = "miguel@factory"
OPERATOR = "miguel"
ENROLLED = "2026-12-31"
PROVIDER_FILE = "file"
KEY_NAME = "p23-test"
OTHER_NAME = "p23-other"
OTHER_NAMESPACE = "git"


def plain_key(folder, name):
    path = folder / name
    subprocess.run([SSH_KEYGEN, "-q", "-t", "ed25519", "-N", "", "-C", name, "-f", str(path)], check=True, capture_output=True,
                   stdin=subprocess.DEVNULL)
    return path, " ".join(path.with_suffix(".pub").read_text().split()[:2])


def plain_sign(private, message, namespace=sshsig.NAMESPACE):
    return subprocess.run([SSH_KEYGEN, "-Y", "sign", "-q", "-f", str(private), "-n", namespace], input=message, check=True,
                          capture_output=True, env={"PATH": "/usr/bin:/bin"}).stdout.decode()


def listed(public, provider, *, user_verification=False, counter=policy.COUNTER_NONE):
    return operators_file([{"id": OPERATOR, "name": OPERATOR, "categories": [], "keys": [
        key_entry(public, provider, user_verification=user_verification, counter=counter, enrolled=ENROLLED)]}])


@pytest.fixture
def key(tmp_path):
    return plain_key(tmp_path, KEY_NAME)


@pytest.mark.parametrize("provider", sshsig.PROMPT_PROVIDERS)
def test_a_plain_key_is_listed_only_under_a_prompt_provider(key, provider):
    _private, public = key
    operators = policy.Operators.parse(listed(public, provider))
    assert operators.operators[0].active_keys()[0].provider == provider
    with pytest.raises(policy.BadList, match=codes.KEY_TYPE_WITHOUT_PRESENCE):
        policy.Operators.parse(listed(public, PROVIDER_FILE))


@pytest.mark.parametrize("claims", [{"user_verification": True}, {"counter": policy.COUNTER_MONOTONIC}])
def test_a_prompt_key_cannot_claim_what_its_signatures_do_not_say(key, claims):
    with pytest.raises(policy.BadList, match=sshsig.PROVIDER_ONEPASSWORD_AGENT):
        policy.Operators.parse(listed(key[1], sshsig.PROVIDER_ONEPASSWORD_AGENT, **claims))


def test_a_plain_signature_checks_for_a_prompt_provider_and_for_no_other(key):
    private, public = key
    armored = plain_sign(private, MESSAGE)
    signature = sshsig.check(armored, MESSAGE, public, PRINCIPAL, user_verification=False,
                             provider=sshsig.PROVIDER_ONEPASSWORD_AGENT)
    assert (signature.key_type, signature.flags, signature.counter) == (sshsig.ED25519, 0, 0)
    for provider in ("", PROVIDER_FILE, "secure-enclave"):
        with pytest.raises(sshsig.BadSignature) as refused:
            sshsig.check(armored, MESSAGE, public, PRINCIPAL, user_verification=False, provider=provider)
        assert refused.value.code == codes.KEY_TYPE_WITHOUT_PRESENCE
    with pytest.raises(sshsig.BadSignature) as refused:
        sshsig.parse(armored)
    assert refused.value.code == codes.KEY_TYPE_WITHOUT_PRESENCE


def test_a_prompt_key_signature_is_still_bound_to_message_key_and_namespace(key, tmp_path):
    private, public = key
    other_private, _other_public = plain_key(tmp_path, OTHER_NAME)
    provider = sshsig.PROVIDER_PASSPHRASE_FILE
    for armored, message, code in (
            (plain_sign(private, MESSAGE), MESSAGE + b"x", codes.SIGNATURE_DOES_NOT_VERIFY),
            (plain_sign(private, MESSAGE, OTHER_NAMESPACE), MESSAGE, codes.WRONG_NAMESPACE),
            (plain_sign(other_private, MESSAGE), MESSAGE, codes.KEY_NOT_THE_LISTED_KEY)):
        with pytest.raises(sshsig.BadSignature) as refused:
            sshsig.check(armored, message, public, PRINCIPAL, user_verification=False, provider=provider)
        assert refused.value.code == code
