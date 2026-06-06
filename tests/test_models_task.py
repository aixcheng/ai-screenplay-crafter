"""测试任务模型的状态机和 CRUD"""
import pytest
from backend.models.task import (
    init_db, create_task, get_task, update_status,
    save_phase_output, save_batch_data, TaskStatus,
)


@pytest.fixture(autouse=True)
def setup_db(tmp_path, monkeypatch):
    monkeypatch.setattr("backend.models.task.Config.DATA_DIR", tmp_path)
    monkeypatch.setattr("backend.models.task.get_db_path", lambda: tmp_path / "tasks.db")
    init_db()


class TestTaskCRUD:
    def test_create_and_get_task(self):
        task = create_task("测试剧本", 3)
        assert task["id"]
        assert task["status"] == TaskStatus.PENDING
        fetched = get_task(task["id"])
        assert fetched["title"] == "测试剧本"

    def test_status_transition_valid(self):
        task = create_task("测试", 3)
        assert update_status(task["id"], TaskStatus.PHASE1_RUNNING)
        assert get_task(task["id"])["status"] == TaskStatus.PHASE1_RUNNING

    def test_status_transition_invalid(self):
        task = create_task("测试", 3)
        assert not update_status(task["id"], TaskStatus.COMPLETED)
        assert get_task(task["id"])["status"] == TaskStatus.PENDING

    def test_save_and_retrieve_phase_output(self):
        task = create_task("测试", 3)
        update_status(task["id"], TaskStatus.PHASE1_RUNNING)
        update_status(task["id"], TaskStatus.PHASE1_DONE)
        save_phase_output(task["id"], "phase1", {"characters": [{"name": "张三"}]})
        fetched = get_task(task["id"])
        assert fetched["phase1_output"] == {"characters": [{"name": "张三"}]}

    def test_error_message_on_failure(self):
        task = create_task("测试", 3)
        update_status(task["id"], TaskStatus.FAILED, error="DeepSeek API 超时")
        fetched = get_task(task["id"])
        assert fetched["status"] == TaskStatus.FAILED
        assert "DeepSeek API" in fetched["error_message"]

    def test_batch_status_transitions(self):
        """验证分批状态转移链路"""
        task = create_task("测试", 3)

        assert update_status(task["id"], TaskStatus.PHASE1_RUNNING)
        assert update_status(task["id"], TaskStatus.PHASE1_DONE)
        assert update_status(task["id"], TaskStatus.BATCH_N_RUNNING)
        assert update_status(task["id"], TaskStatus.BATCH_N_AWAITING_REVIEW)
        # 重新生成：回到 BATCH_N_RUNNING
        assert update_status(task["id"], TaskStatus.BATCH_N_RUNNING)
        assert update_status(task["id"], TaskStatus.BATCH_N_AWAITING_REVIEW)
        # 全部完成
        assert update_status(task["id"], TaskStatus.PHASE2_BATCHES_DONE)

    def test_save_and_retrieve_batch_data(self):
        """batch_data 应可保存和读取"""
        task = create_task("测试", 3)
        update_status(task["id"], TaskStatus.PHASE1_DONE)

        batch_data = {"batches": [["s1_1"]], "current_batch": 1, "total_batches": 3}
        save_batch_data(task["id"], batch_data)

        fetched = get_task(task["id"])
        assert fetched["batch_data"] == batch_data
