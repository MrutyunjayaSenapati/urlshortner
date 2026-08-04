from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.core.config import settings
from app.core.security import (
    JWT_AUDIENCE,
    JWT_ISSUER,
    create_access_token,
    hash_password,
    verify_password,
)


def test_hash_and_verify_roundtrip():
    hashed = hash_password("s3cret")
    assert hashed != "s3cret"
    assert verify_password("s3cret", hashed)
    assert not verify_password("wrong", hashed)


def test_hash_is_salted():
    assert hash_password("same") != hash_password("same")


def test_token_contains_registered_claims():
    payload = jwt.decode(
        create_access_token("42"),
        settings.jwt_secret_key,
        algorithms=["HS256"],
        options={"verify_signature": False},
    )
    assert payload["sub"] == "42"
    assert payload["iss"] == JWT_ISSUER
    assert payload["aud"] == JWT_AUDIENCE
    assert payload["exp"] > payload["iat"]


def test_token_verifies_with_issuer_and_audience():
    payload = jwt.decode(
        create_access_token("42"),
        settings.jwt_secret_key,
        algorithms=["HS256"],
        issuer=JWT_ISSUER,
        audience=JWT_AUDIENCE,
    )
    assert payload["sub"] == "42"


def test_expired_token_rejected():
    payload = {
        "sub": "42",
        "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
    }
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm="HS256")
    with pytest.raises(jwt.ExpiredSignatureError):
        jwt.decode(token, settings.jwt_secret_key, algorithms=["HS256"])


def test_wrong_issuer_rejected():
    payload = {
        "sub": "42",
        "iss": "evil-service",
        "aud": JWT_AUDIENCE,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
    }
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm="HS256")
    with pytest.raises(jwt.InvalidIssuerError):
        jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=["HS256"],
            issuer=JWT_ISSUER,
            audience=JWT_AUDIENCE,
        )
