"""
pytest fixtures — chạy với SQLite in-memory.
Set POSEFIT_TEST_MODE=1 trước khi import app.
"""
import os
os.environ["POSEFIT_TEST_MODE"] = "1"
os.environ.setdefault("POSEFIT_ENV", "test")
# Tắt rate limit trong test (default đã bypass khi TEST_MODE=1, nhưng set tường minh)
os.environ.setdefault("POSEFIT_RATE_LIMIT", "0")

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="session", autouse=True)
def _setup_db():
    """Reset DB và seed data 1 lần cho cả test session."""
    from backend.db import conn as conn_mod
    conn_mod.reset_sqlite()
    from backend.db.seed_test import seed_all
    seed_all()
    yield
    conn_mod.reset_sqlite()


@pytest.fixture(scope="session")
def client():
    """FastAPI TestClient — không cần network."""
    from backend.main import app
    return TestClient(app)


@pytest.fixture(autouse=True)
def _clear_cookies(client):
    """
    Giai đoạn 1 — cookie httpOnly: TestClient persist cookie giữa các request.
    Để test isolation (test 401 không bị cookie từ test login trước đó), clear
    cookies trước mỗi test. Tests sử dụng Authorization: Bearer → vẫn auth được.
    """
    client.cookies.clear()
    yield


@pytest.fixture(scope="session")
def admin_token(client):
    r = client.post("/api/auth/login", json={"email": "admin@posefit.vn", "password": "Admin@123"})
    assert r.status_code == 200, r.text
    # Clear cookie set bởi login để các test khác không bị contaminate
    client.cookies.clear()
    return r.json()["data"]["token"]


@pytest.fixture(scope="session")
def user_token(client):
    r = client.post("/api/auth/login", json={"email": "vana@example.com", "password": "User@123"})
    assert r.status_code == 200, r.text
    client.cookies.clear()
    return r.json()["data"]["token"]


@pytest.fixture
def admin_headers(admin_token):
    return {"Authorization": f"Bearer {admin_token}"}


@pytest.fixture
def user_headers(user_token):
    return {"Authorization": f"Bearer {user_token}"}
