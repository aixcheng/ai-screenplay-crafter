"""认证 API 测试"""
import pytest
import tempfile
import shutil
from pathlib import Path
from backend.app import create_app
from backend.config import Config


@pytest.fixture
def client():
    tmp = Path(tempfile.mkdtemp())
    original = Config.DATA_DIR
    Config.DATA_DIR = tmp
    app = create_app()
    app.config["TESTING"] = True
    yield app.test_client()
    Config.DATA_DIR = original
    shutil.rmtree(tmp, ignore_errors=True)


class TestAuth:
    def test_register_creates_user(self, client):
        resp = client.post("/api/auth/register", json={
            "username": "testuser", "password": "test1234",
        })
        assert resp.status_code == 201
        data = resp.get_json()
        assert "token" in data
        assert data["user"]["username"] == "testuser"

    def test_register_duplicate_rejected(self, client):
        client.post("/api/auth/register", json={
            "username": "dupuser", "password": "test1234",
        })
        resp = client.post("/api/auth/register", json={
            "username": "dupuser", "password": "test1234",
        })
        assert resp.status_code == 409

    def test_register_short_username(self, client):
        resp = client.post("/api/auth/register", json={
            "username": "a", "password": "test1234",
        })
        assert resp.status_code == 400

    def test_register_short_password(self, client):
        resp = client.post("/api/auth/register", json={
            "username": "valid", "password": "ab",
        })
        assert resp.status_code == 400

    def test_login_success(self, client):
        client.post("/api/auth/register", json={
            "username": "loginuser", "password": "mypassword",
        })
        resp = client.post("/api/auth/login", json={
            "username": "loginuser", "password": "mypassword",
        })
        assert resp.status_code == 200
        data = resp.get_json()
        assert "token" in data

    def test_login_wrong_password(self, client):
        client.post("/api/auth/register", json={
            "username": "loginuser2", "password": "correct",
        })
        resp = client.post("/api/auth/login", json={
            "username": "loginuser2", "password": "wrong",
        })
        assert resp.status_code == 401

    def test_me_requires_auth(self, client):
        resp = client.get("/api/auth/me")
        assert resp.status_code == 401

    def test_me_returns_user(self, client):
        reg = client.post("/api/auth/register", json={
            "username": "meuser", "password": "mypassword",
        })
        token = reg.get_json()["token"]

        resp = client.get("/api/auth/me", headers={
            "Authorization": f"Bearer {token}",
        })
        assert resp.status_code == 200
        assert resp.get_json()["user"]["username"] == "meuser"

    def test_me_invalid_token(self, client):
        resp = client.get("/api/auth/me", headers={
            "Authorization": "Bearer invalid-token-here",
        })
        assert resp.status_code == 401
