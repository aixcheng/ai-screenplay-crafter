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
    PHASE3_RUNNING = "PHASE3_RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


STATUS_TRANSITIONS = {
    TaskStatus.PENDING: [TaskStatus.PHASE1_RUNNING, TaskStatus.FAILED],
    TaskStatus.PHASE1_RUNNING: [TaskStatus.PHASE1_DONE, TaskStatus.FAILED],
    TaskStatus.PHASE1_DONE: [TaskStatus.PHASE2_RUNNING, TaskStatus.FAILED],
    TaskStatus.PHASE2_RUNNING: [TaskStatus.PHASE2_DONE, TaskStatus.FAILED],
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
            error_message TEXT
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
        "phase1_output, phase2_output, phase3_output, error_message "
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
