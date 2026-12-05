import jwt
import pytest

from paperlens.auth import codes
from paperlens.auth.email_templates import otp_email, reset_email, welcome_email
from paperlens.auth.security import (
    create_access_token,
    create_guest_token,
    hash_password,
    read_access_token,
    verify_password,
)


def test_password_is_hashed_and_checked():
    hashed = hash_password("a-long-password")

    assert hashed.startswith("$argon2id$")
    assert hashed != hash_password("a-long-password")
    assert verify_password("a-long-password", hashed) is True
    assert verify_password("wrong-password", hashed) is False


def test_token_keeps_the_user_id():
    assert read_access_token(create_access_token(7)) == "7"


def test_expired_and_tampered_tokens_are_rejected():
    with pytest.raises(jwt.ExpiredSignatureError):
        read_access_token(create_access_token(7, minutes=-1))

    with pytest.raises(jwt.InvalidTokenError):
        read_access_token(create_access_token(7)[:-4] + "abcd")


def test_guest_token_has_a_guest_id():
    token, guest_id = create_guest_token()

    assert guest_id.startswith("guest:")
    assert read_access_token(token) == guest_id


def test_login_code_has_six_digits():
    for _ in range(50):
        code = codes.make_otp()
        assert len(code) == 6
        assert code.isdigit()


def test_codes_are_stored_as_the_same_hash_every_time_but_never_as_text():
    assert codes.hash_value("482913") == codes.hash_value("482913")
    assert codes.hash_value("482913") != codes.hash_value("482914")
    assert "482913" not in codes.hash_value("482913")


def test_reset_tokens_are_long_and_different():
    assert len(codes.make_reset_token()) >= 40
    assert codes.make_reset_token() != codes.make_reset_token()


def test_account_is_locked_after_five_wrong_passwords():
    codes.failures.clear()

    for _ in range(4):
        codes.record_failure("a@b.com")
    assert codes.is_locked("a@b.com") is False

    codes.record_failure("a@b.com")
    assert codes.is_locked("a@b.com") is True
    assert codes.is_locked("other@b.com") is False

    codes.clear_failures("a@b.com")
    assert codes.is_locked("a@b.com") is False


def test_login_code_email_shows_the_code():
    subject, content = otp_email("482913", 10)

    assert "482913" in subject
    assert "482913" in content
    assert "10 minutes" in content


def test_reset_email_has_the_link():
    subject, content = reset_email("https://example.com/?reset_token=abc", 30)

    assert "https://example.com/?reset_token=abc" in content
    assert "30 minutes" in content


def test_welcome_email_does_not_let_a_name_inject_html():
    subject, content = welcome_email("<b>Evil</b>", "https://example.com")

    assert "<b>Evil</b>" not in content
    assert "&lt;b&gt;Evil&lt;/b&gt;" in content
