import os

os.environ["DATABASE_URL"] = (
    "mysql+pymysql://root:SYSTEM@localhost:3306/urlshort_test"
)
os.environ["RATE_LIMIT_ENABLED"] = "false"
os.environ["JWT_SECRET_KEY"] = "test-only-secret-key-1234567890-abcdef"

import pytest
import sqlalchemy as sa
from fastapi.testclient import TestClient

from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.main import app


@pytest.fixture(scope="session", autouse=True)
def _create_schema():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(autouse=True)
def _clean_tables(_create_schema):
    yield
    db = SessionLocal()
    db.execute(sa.text("DELETE FROM urls"))
    db.execute(sa.text("DELETE FROM users"))
    db.commit()
    db.close()


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def make_user_headers(client):
    def _make(email: str) -> dict:
        payload = {"email": email, "password": "password123"}
        client.post("/api/v1/users/register", json=payload)
        token = client.post("/api/v1/users/login", json=payload).json()[
            "access_token"
        ]
        return {"Authorization": f"Bearer {token}"}

    return _make


@pytest.fixture()
def auth_headers(make_user_headers):
    return make_user_headers("tester@example.com")
