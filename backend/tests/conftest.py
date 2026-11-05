import os

os.environ["APP_ENV"] = "test"
os.environ["JWT_SECRET"] = "cove-test-jwt-secret-not-a-real-key"
os.environ["DATABASE_URL"] = "postgresql+psycopg://cove:cove@localhost:54329/cove_test"

import psycopg

_admin = psycopg.connect("postgresql://cove:cove@localhost:54329/cove", autocommit=True)
try:
    exists = _admin.execute("SELECT 1 FROM pg_database WHERE datname = 'cove_test'").fetchone()
    if not exists:
        _admin.execute("CREATE DATABASE cove_test")
finally:
    _admin.close()

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.db import get_engine
from app.main import app


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(autouse=True)
def _clean(client):
    with get_engine().begin() as conn:
        conn.execute(text("TRUNCATE TABLE users RESTART IDENTITY CASCADE"))
    yield


def register(client: TestClient, email: str, full_name: str, headline: str | None = None) -> dict:
    response = client.post(
        "/api/auth/register",
        json={"email": email, "password": "password123", "full_name": full_name},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    if headline is not None:
        patched = client.patch(
            "/api/users/me",
            headers={"Authorization": f"Bearer {body['token']}"},
            json={"headline": headline},
        )
        assert patched.status_code == 200, patched.text
    return body


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}
