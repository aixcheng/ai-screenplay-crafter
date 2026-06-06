"""项目 API 测试"""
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


@pytest.fixture
def auth_header(client):
    client.post("/api/auth/register", json={
        "username": "projectuser", "password": "test1234",
    })
    resp = client.post("/api/auth/login", json={
        "username": "projectuser", "password": "test1234",
    })
    token = resp.get_json()["token"]
    return {"Authorization": f"Bearer {token}"}


class TestProjects:
    def test_create_project(self, client, auth_header):
        resp = client.post("/api/projects", json={
            "name": "测试项目", "notes": "备注内容",
        }, headers=auth_header)
        assert resp.status_code == 201
        p = resp.get_json()["project"]
        assert p["name"] == "测试项目"
        assert p["notes"] == "备注内容"
        assert p["status"] == "draft"

    def test_create_project_requires_auth(self, client):
        resp = client.post("/api/projects", json={"name": "unauthorized"})
        assert resp.status_code == 401

    def test_list_projects(self, client, auth_header):
        r1 = client.post("/api/projects", json={"name": "项目A"}, headers=auth_header)
        r2 = client.post("/api/projects", json={"name": "项目B"}, headers=auth_header)

        resp = client.get("/api/projects", headers=auth_header)
        assert resp.status_code == 200
        projects = resp.get_json()["projects"]
        # 应包括刚创建的项目（可能还有auth_header fixture创建的测试项目）
        pids = {p["id"] for p in projects}
        assert r1.get_json()["project"]["id"] in pids
        assert r2.get_json()["project"]["id"] in pids

    def test_get_single_project(self, client, auth_header):
        r = client.post("/api/projects", json={"name": "详情测试"}, headers=auth_header)
        pid = r.get_json()["project"]["id"]

        resp = client.get(f"/api/projects/{pid}", headers=auth_header)
        assert resp.status_code == 200
        assert resp.get_json()["project"]["name"] == "详情测试"

    def test_get_project_404(self, client, auth_header):
        resp = client.get("/api/projects/99999", headers=auth_header)
        assert resp.status_code == 404

    def test_update_project(self, client, auth_header):
        r = client.post("/api/projects", json={"name": "旧名称"}, headers=auth_header)
        pid = r.get_json()["project"]["id"]

        resp = client.put(f"/api/projects/{pid}", json={
            "name": "新名称", "notes": "新备注", "status": "in_progress",
        }, headers=auth_header)
        assert resp.status_code == 200
        p = resp.get_json()["project"]
        assert p["name"] == "新名称"
        assert p["status"] == "in_progress"

    def test_delete_project(self, client, auth_header):
        r = client.post("/api/projects", json={"name": "待删除"}, headers=auth_header)
        pid = r.get_json()["project"]["id"]

        resp = client.delete(f"/api/projects/{pid}", headers=auth_header)
        assert resp.status_code == 200

        resp2 = client.get(f"/api/projects/{pid}", headers=auth_header)
        assert resp2.status_code == 404

    def test_cannot_access_other_users_project(self, client, auth_header):
        client.post("/api/auth/register", json={
            "username": "otheruser", "password": "test1234",
        })
        resp = client.post("/api/auth/login", json={
            "username": "otheruser", "password": "test1234",
        })
        other_token = resp.get_json()["token"]
        other_header = {"Authorization": f"Bearer {other_token}"}

        r = client.post("/api/projects", json={"name": "other的项目"}, headers=other_header)
        pid = r.get_json()["project"]["id"]

        resp = client.get(f"/api/projects/{pid}", headers=auth_header)
        assert resp.status_code == 404
