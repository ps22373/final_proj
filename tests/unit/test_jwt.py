
import pytest
import uuid
import asyncio

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from unittest.mock import patch, MagicMock, AsyncMock

from fastapi import HTTPException
from jose import jwt

from app.auth import jwt as jwt_module
from app.auth.jwt import (
    create_token,
    decode_token,
    get_current_user,
    get_password_hash,
    verify_password,
)
from app.schemas.token import TokenType
from app.models.user import User


# ---------------------------------------------------------------------------
# Helper Function
# ---------------------------------------------------------------------------

def run_async(async_func, *args, **kwargs):
    """Run an async function in a separate thread and event loop."""
    with ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(
            lambda: asyncio.run(async_func(*args, **kwargs))
        )
        return future.result()


# ---------------------------------------------------------------------------
# Password Hashing Tests
# ---------------------------------------------------------------------------

def test_password_hash_and_verify():
    password = "SecurePassword123!"
    hashed = get_password_hash(password)

    assert hashed != password
    assert verify_password(password, hashed) is True


def test_password_verify_wrong_password():
    hashed = get_password_hash("SecurePassword123!")

    assert verify_password("WrongPassword123!", hashed) is False


# ---------------------------------------------------------------------------
# Token Creation Tests
# ---------------------------------------------------------------------------

def test_create_access_token():
    user_id = uuid.uuid4()

    token = create_token(user_id, TokenType.ACCESS)

    payload = jwt.decode(
        token,
        jwt_module.settings.JWT_SECRET_KEY,
        algorithms=[jwt_module.settings.ALGORITHM],
    )

    assert payload["sub"] == str(user_id)
    assert payload["type"] == TokenType.ACCESS.value
    assert payload["jti"]


def test_create_refresh_token():
    user_id = str(uuid.uuid4())

    token = create_token(user_id, TokenType.REFRESH)

    payload = jwt.decode(
        token,
        jwt_module.settings.JWT_REFRESH_SECRET_KEY,
        algorithms=[jwt_module.settings.ALGORITHM],
    )

    assert payload["sub"] == user_id
    assert payload["type"] == TokenType.REFRESH.value


def test_create_token_with_custom_expiration():
    token = create_token(
        "test-user",
        TokenType.ACCESS,
        expires_delta=timedelta(minutes=5),
    )

    payload = jwt.decode(
        token,
        jwt_module.settings.JWT_SECRET_KEY,
        algorithms=[jwt_module.settings.ALGORITHM],
    )

    assert payload["sub"] == "test-user"


def test_create_token_encoding_failure():
    with patch.object(
        jwt_module.jwt,
        "encode",
        side_effect=Exception("encoding failed"),
    ):
        with pytest.raises(HTTPException) as exc_info:
            create_token("test-user", TokenType.ACCESS)

    assert exc_info.value.status_code == 500
    assert "Could not create token" in exc_info.value.detail


# ---------------------------------------------------------------------------
# Token Decoding Tests
# ---------------------------------------------------------------------------

def test_decode_valid_access_token():
    token = create_token("test-user", TokenType.ACCESS)

    with patch(
        "app.auth.jwt.is_blacklisted",
        new_callable=AsyncMock,
        return_value=False,
    ):
        payload = run_async(decode_token, token, TokenType.ACCESS)

    assert payload["sub"] == "test-user"
    assert payload["type"] == TokenType.ACCESS.value


def test_decode_valid_refresh_token():
    token = create_token("test-user", TokenType.REFRESH)

    with patch(
        "app.auth.jwt.is_blacklisted",
        new_callable=AsyncMock,
        return_value=False,
    ):
        payload = run_async(decode_token, token, TokenType.REFRESH)

    assert payload["sub"] == "test-user"
    assert payload["type"] == TokenType.REFRESH.value


def test_decode_token_wrong_type():
    payload = {
        "sub": "test-user",
        "type": TokenType.REFRESH.value,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        "iat": datetime.now(timezone.utc),
        "jti": str(uuid.uuid4()),
    }

    token = jwt.encode(
        payload,
        jwt_module.settings.JWT_SECRET_KEY,
        algorithm=jwt_module.settings.ALGORITHM,
    )

    with pytest.raises(HTTPException) as exc_info:
        run_async(decode_token, token, TokenType.ACCESS)

    assert exc_info.value.status_code == 401


def test_decode_expired_token():
    token = create_token(
        "test-user",
        TokenType.ACCESS,
        expires_delta=timedelta(seconds=-1),
    )

    with pytest.raises(HTTPException) as exc_info:
        run_async(decode_token, token, TokenType.ACCESS)

    assert exc_info.value.status_code == 401
    assert exc_info.value.detail == "Token has expired"


def test_decode_invalid_token():
    with pytest.raises(HTTPException) as exc_info:
        run_async(
            decode_token,
            "this-is-not-a-valid-token",
            TokenType.ACCESS,
        )

    assert exc_info.value.status_code == 401
    assert exc_info.value.detail == "Could not validate credentials"


def test_decode_blacklisted_token():
    token = create_token("test-user", TokenType.ACCESS)

    with patch(
        "app.auth.jwt.is_blacklisted",
        new_callable=AsyncMock,
        return_value=True,
    ):
        with pytest.raises(HTTPException) as exc_info:
            run_async(decode_token, token, TokenType.ACCESS)

    assert exc_info.value.status_code == 401
    assert exc_info.value.detail == "Token has been revoked"


def test_decode_token_without_expiration_verification():
    token = create_token(
        "test-user",
        TokenType.ACCESS,
        expires_delta=timedelta(seconds=-1),
    )

    with patch(
        "app.auth.jwt.is_blacklisted",
        new_callable=AsyncMock,
        return_value=False,
    ):
        payload = run_async(
            decode_token,
            token,
            TokenType.ACCESS,
            verify_exp=False,
        )

    assert payload["sub"] == "test-user"


# ---------------------------------------------------------------------------
# Current User Dependency Tests
# ---------------------------------------------------------------------------

def test_get_current_user_success():
    user = MagicMock(spec=User)
    user.id = "test-user"
    user.is_active = True

    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = user

    with patch(
        "app.auth.jwt.decode_token",
        new_callable=AsyncMock,
        return_value={"sub": "test-user"},
    ):
        result = run_async(
            get_current_user,
            token="valid-token",
            db=db,
        )

    assert result is user


def test_get_current_user_not_found():
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = None

    with patch(
        "app.auth.jwt.decode_token",
        new_callable=AsyncMock,
        return_value={"sub": "missing-user"},
    ):
        with pytest.raises(HTTPException) as exc_info:
            run_async(
                get_current_user,
                token="valid-token",
                db=db,
            )

    assert exc_info.value.status_code == 401
    assert "User not found" in exc_info.value.detail


def test_get_current_user_inactive():
    user = MagicMock(spec=User)
    user.is_active = False

    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = user

    with patch(
        "app.auth.jwt.decode_token",
        new_callable=AsyncMock,
        return_value={"sub": "inactive-user"},
    ):
        with pytest.raises(HTTPException) as exc_info:
            run_async(
                get_current_user,
                token="valid-token",
                db=db,
            )

    assert exc_info.value.status_code == 401
    assert "Inactive user" in exc_info.value.detail


def test_get_current_user_invalid_token():
    db = MagicMock()

    with patch(
        "app.auth.jwt.decode_token",
        new_callable=AsyncMock,
        side_effect=HTTPException(
            status_code=401,
            detail="Invalid token",
        ),
    ):
        with pytest.raises(HTTPException) as exc_info:
            run_async(
                get_current_user,
                token="invalid-token",
                db=db,
            )

    assert exc_info.value.status_code == 401
    assert "Invalid token" in exc_info.value.detail
