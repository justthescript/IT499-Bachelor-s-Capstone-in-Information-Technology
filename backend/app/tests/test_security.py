import pytest
from app.core.security import (
    get_password_hash,
    verify_password,
    create_access_token,
    create_refresh_token,
    verify_token,
    create_foster_form_token,
    verify_foster_form_token,
)


def test_password_hashing():
    """Test password hashing and verification."""
    password = "testpassword123"
    hashed = get_password_hash(password)

    assert hashed != password
    assert verify_password(password, hashed) is True
    assert verify_password("wrongpassword", hashed) is False


def test_jwt_tokens():
    """Test JWT token creation and verification."""
    user_id = 123

    # Test access token
    access_token = create_access_token(user_id)
    assert access_token is not None
    verified_id = verify_token(access_token, "access")
    assert verified_id == str(user_id)

    # Test refresh token
    refresh_token = create_refresh_token(user_id)
    assert refresh_token is not None
    verified_id = verify_token(refresh_token, "refresh")
    assert verified_id == str(user_id)

    # Test wrong token type
    verified_id = verify_token(access_token, "refresh")
    assert verified_id is None


def test_foster_form_token():
    """Test foster form signed token creation and verification."""
    foster_id = 456

    token = create_foster_form_token(foster_id)
    assert token is not None

    verified_id = verify_foster_form_token(token)
    assert verified_id == foster_id

    # Test invalid token
    verified_id = verify_foster_form_token("invalid_token")
    assert verified_id is None
