"""API 端点集成测试"""
import pytest
from unittest.mock import patch
from backend.app import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr("backend.models.task.Config.DATA_DIR", tmp_path)
    monkeypatch.setattr("backend.models.task.get_db_path", lambda: tmp_path / "tasks.db")
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


class TestAPIRoutes:
    def test_ping(self, client):
        resp = client.get("/api/ping")
        assert resp.status_code == 200
        assert resp.get_json()["status"] == "ok"

    @patch("backend.orchestrator.Orchestrator")
    def test_analyze_creates_task(self, mock_orch, client):
        resp = client.post("/api/analyze", json={
            "title": "测试小说",
            "content": "第一章内容...\n\n第二章内容...\n\n第三章内容...",
            "chapter_count": 3,
        })
        assert resp.status_code == 201
        data = resp.get_json()
        assert "id" in data
        assert data["status"] == "PENDING"

    def test_analyze_rejects_empty_content(self, client):
        resp = client.post("/api/analyze", json={"content": ""})
        assert resp.status_code == 400

    def test_analyze_rejects_missing_content(self, client):
        resp = client.post("/api/analyze", json={})
        assert resp.status_code == 400

    @patch("backend.orchestrator.Orchestrator")
    def test_status_returns_task(self, mock_orch, client):
        create_resp = client.post("/api/analyze", json={"title": "测试", "content": "正文内容..."})
        task_id = create_resp.get_json()["id"]
        resp = client.get(f"/api/status/{task_id}")
        assert resp.status_code == 200
        assert resp.get_json()["status"] == "PENDING"

    def test_status_404_for_unknown_task(self, client):
        resp = client.get("/api/status/nonexistent")
        assert resp.status_code == 404

    @patch("backend.orchestrator.Orchestrator")
    def test_screenplay_blocked_when_not_completed(self, mock_orch, client):
        create_resp = client.post("/api/analyze", json={"title": "测试", "content": "正文..."})
        task_id = create_resp.get_json()["id"]
        resp = client.get(f"/api/screenplay/{task_id}")
        assert resp.status_code == 400
