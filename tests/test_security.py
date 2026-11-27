"""Password hashing and session-token behaviour."""

import pytest

from app.security import (
    decode_session,
    encode_session,
    hash_password,
    verify_password,
)


class TestPasswordHashing:
    def test_roundtrip(self):
        assert verify_password("admin123", hash_password("admin123"))

    def test_wrong_password_fails(self):
        assert not verify_password("admin124", hash_password("admin123"))

    def test_hashes_are_salted(self):
        assert hash_password("same") != hash_password("same")

    def test_hash_is_bcrypt(self):
        assert hash_password("x").startswith("$2b$")

    def test_over_72_bytes_rejected(self):
        # bcrypt truncates silently at 72 bytes; we refuse instead so two
        # different long passwords cannot collide.
        with pytest.raises(ValueError):
            hash_password("a" * 73)

    def test_over_72_bytes_never_verifies(self):
        assert not verify_password("a" * 73, hash_password("a" * 72))

    def test_malformed_hash_is_a_failed_login_not_a_crash(self):
        assert not verify_password("x", "not-a-bcrypt-hash")


class TestSessionToken:
    def test_roundtrip(self):
        payload = {"user_id": 7, "role": "kasir"}
        assert decode_session(encode_session(payload)) == payload

    def test_tampered_token_rejected(self):
        token = encode_session({"user_id": 1})
        assert decode_session(token[:-4] + "AAAA") is None

    def test_expired_token_rejected(self):
        token = encode_session({"user_id": 1})
        assert decode_session(token, max_age=-1) is None

    def test_non_dict_payload_rejected(self):
        assert decode_session(encode_session([1, 2, 3])) is None