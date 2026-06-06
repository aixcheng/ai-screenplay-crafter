"""任务状态模型 — SQLite 持久化"""
import sqlite3
import json
import uuid
from datetime import datetime, timezone
from typing import Optional
from pathlib import Path
from backend.config import Config


class TaskStatus:
    PENDING = "PENDING"
    PHASE1_RUNNING = "PHASE1_RUNNING"
    PHASE1_DONE = "PHASE1_DONE"
    PHASE2_RUNNING = "PHASE2_RUNNING"
    PHASE2_DONE = "PHASE2_DONE"
    PHASE2_BATCHES_DONE = "PHASE2_BATCHES_DONE"
    PHASE2_STAGING_RUNNING = "PHASE2_STAGING_RUNNING"
    BATCH_N_RUNNING = "BATCH_N_RUNNING"
    BATCH_N_AWAITING_REVIEW = "BATCH_N_AWAITING_REVIEW"
    PHASE3_RUNNING = "PHASE3_RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


STATUS_TRANSITIONS = {
    TaskStatus.PENDING: [TaskStatus.PHASE1_RUNNING, TaskStatus.FAILED],
    TaskStatus.PHASE1_RUNNING: [TaskStatus.PHASE1_DONE, TaskStatus.FAILED],
    TaskStatus.PHASE1_DONE: [TaskStatus.BATCH_N_RUNNING, TaskStatus.FAILED],
    TaskStatus.BATCH_N_RUNNING: [TaskStatus.BATCH_N_AWAITING_REVIEW, TaskStatus.FAILED],
    TaskStatus.BATCH_N_AWAITING_REVIEW: [TaskStatus.BATCH_N_RUNNING, TaskStatus.PHASE2_BATCHES_DONE, TaskStatus.FAILED],
    TaskStatus.PHASE2_BATCHES_DONE: [TaskStatus.PHASE2_STAGING_RUNNING, TaskStatus.FAILED],
    TaskStatus.PHASE2_STAGING_RUNNING: [TaskStatus.PHASE2_DONE, TaskStatus.FAILED],
    TaskStatus.PHASE2_DONE: [TaskStatus.PHASE3_RUNNING, TaskStatus.FAILED],
    TaskStatus.PHASE3_RUNNING: [TaskStatus.COMPLETED, TaskStatus.FAILED],
    TaskStatus.COMPLETED: [],
    TaskStatus.FAILED: [],
}


def get_db_path() -> Path:
    db_dir = Config.DATA_DIR / "db"
    db_dir.mkdir(parents=True, exist_ok=True)
    return db_dir / "tasks.db"


def init_db():
    """初始化数据库和表"""
    conn = sqlite3.connect(str(get_db_path()))
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            id TEXT PRIMARY KEY,
            status TEXT NOT NULL DEFAULT 'PENDING',
            title TEXT,
            chapter_count INTEGER,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            phase1_output TEXT,
            phase2_output TEXT,
            phase3_output TEXT,
            error_message TEXT,
            batch_data TEXT
        )
    """)
    conn.commit()
    conn.close()


def create_task(title: str, chapter_count: int) -> dict:
    """创建新任务，返回任务字典"""
    task_id = str(uuid.uuid4())[:8]
    now = datetime.now(timezone.utc).isoformat()
    conn = sqlite3.connect(str(get_db_path()))
    conn.execute(
        "INSERT INTO tasks (id, status, title, chapter_count, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (task_id, TaskStatus.PENDING, title, chapter_count, now, now),
    )
    conn.commit()
    conn.close()
    return {"id": task_id, "status": TaskStatus.PENDING, "title": title}


def get_task(task_id: str) -> Optional[dict]:
    """查询任务"""
    conn = sqlite3.connect(str(get_db_path()))
    row = conn.execute(
        "SELECT id, status, title, chapter_count, created_at, updated_at, "
        "phase1_output, phase2_output, phase3_output, error_message, batch_data "
        "FROM tasks WHERE id = ?", (task_id,)
    ).fetchone()
    conn.close()
    if row is None:
        return None
    return {
        "id": row[0], "status": row[1], "title": row[2],
        "chapter_count": row[3], "created_at": row[4], "updated_at": row[5],
        "phase1_output": json.loads(row[6]) if row[6] else None,
        "phase2_output": json.loads(row[7]) if row[7] else None,
        "phase3_output": json.loads(row[8]) if row[8] else None,
        "error_message": row[9],
        "batch_data": json.loads(row[10]) if len(row) > 10 and row[10] else None,
    }


def update_status(task_id: str, new_status: str, error: str = None) -> bool:
    """更新任务状态，校验状态转移合法性"""
    task = get_task(task_id)
    if task is None:
        return False
    if new_status not in STATUS_TRANSITIONS.get(task["status"], []):
        return False
    now = datetime.now(timezone.utc).isoformat()
    conn = sqlite3.connect(str(get_db_path()))
    if error:
        conn.execute(
            "UPDATE tasks SET status=?, updated_at=?, error_message=? WHERE id=?",
            (new_status, now, error, task_id),
        )
    else:
        conn.execute(
            "UPDATE tasks SET status=?, updated_at=? WHERE id=?",
            (new_status, now, task_id),
        )
    conn.commit()
    conn.close()
    return True


def save_phase_output(task_id: str, phase: str, output: dict):
    """保存各阶段输出"""
    column = {"phase1": "phase1_output", "phase2": "phase2_output", "phase3": "phase3_output"}
    now = datetime.now(timezone.utc).isoformat()
    conn = sqlite3.connect(str(get_db_path()))
    conn.execute(
        f"UPDATE tasks SET {column[phase]}=?, updated_at=? WHERE id=?",
        (json.dumps(output, ensure_ascii=False), now, task_id),
    )
    conn.commit()
    conn.close()


def save_batch_data(task_id: str, batch_data: dict):
    """保存分批数据"""
    now = datetime.now(timezone.utc).isoformat()
    conn = sqlite3.connect(str(get_db_path()))
    conn.execute(
        "UPDATE tasks SET batch_data=?, updated_at=? WHERE id=?",
        (json.dumps(batch_data, ensure_ascii=False), now, task_id),
    )
    conn.commit()
    conn.close()
