import pytest

from backend.security import hash_password, verify_password


def test_hash_is_not_the_plain_password():
    stored = hash_password("correct horse 42")
    assert "correct horse 42" not in stored
    assert stored.startswith("pbkdf2_sha256$")


def test_correct_password_verifies():
    stored = hash_password("correct horse 42")
    assert verify_password("correct horse 42", stored) is True


def test_wrong_password_fails():
    stored = hash_password("correct horse 42")
    assert verify_password("wrong password", stored) is False


def test_same_password_gives_different_hashes():
    # different random salts mean different stored values
    assert hash_password("same-password") != hash_password("same-password")


def test_malformed_stored_hash_returns_false():
    assert verify_password("anything", "not-a-real-hash") is False
    assert verify_password("anything", "pbkdf2_sha256$abc$zz$11") is False


def test_empty_password_is_rejected():
    with pytest.raises(ValueError):
        hash_password("")