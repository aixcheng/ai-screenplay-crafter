"""项目模型 — SQLite 持久化"""
import sqlite3
from datetime import datetime, timezone
from backend.models.task import get_db_path


def init_projects_table():
    """初始化项目表"""
    conn = sqlite3.connect(str(get_db_path()))
    conn.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            notes TEXT DEFAULT '',
            task_id TEXT,
            status TEXT DEFAULT 'draft',
            chapter_count INTEGER DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    conn.commit()
    conn.close()


def create_project(user_id: int, name: str, notes: str = "",
                   chapter_count: int = 0) -> dict:
    """创建新项目"""
    init_projects_table()
    now = datetime.now(timezone.utc).isoformat()
    conn = sqlite3.connect(str(get_db_path()))
    conn.execute(
        "INSERT INTO projects (user_id, name, notes, status, chapter_count, created_at, updated_at) "
        "VALUES (?, ?, ?, 'draft', ?, ?, ?)",
        (user_id, name.strip(), notes.strip(), chapter_count, now, now),
    )
    conn.commit()
    pid = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
    conn.close()
    return {"id": pid, "user_id": user_id, "name": name.strip(), "notes": notes.strip(),
            "task_id": None, "status": "draft", "chapter_count": chapter_count,
            "created_at": now, "updated_at": now}


def get_projects_by_user(user_id: int) -> list[dict]:
    """获取用户的所有项目（按更新时间倒序）"""
    init_projects_table()
    conn = sqlite3.connect(str(get_db_path()))
    rows = conn.execute(
        "SELECT id, user_id, name, notes, task_id, status, chapter_count, created_at, updated_at "
        "FROM projects WHERE user_id = ? ORDER BY updated_at DESC",
        (user_id,),
    ).fetchall()
    conn.close()
    return [_row_to_dict(r) for r in rows]


def get_project(project_id: int, user_id: int = None) -> dict | None:
    """获取单个项目"""
    init_projects_table()
    conn = sqlite3.connect(str(get_db_path()))
    if user_id is not None:
        row = conn.execute(
            "SELECT id, user_id, name, notes, task_id, status, chapter_count, created_at, updated_at "
            "FROM projects WHERE id = ? AND user_id = ?",
            (project_id, user_id),
        ).fetchone()
    else:
        row = conn.execute(
            "SELECT id, user_id, name, notes, task_id, status, chapter_count, created_at, updated_at "
            "FROM projects WHERE id = ?",
            (project_id,),
        ).fetchone()
    conn.close()
    return _row_to_dict(row) if row else None


def update_project(project_id: int, user_id: int, **kwargs) -> dict | None:
    """更新项目字段（name, notes, task_id, status, chapter_count）"""
    project = get_project(project_id, user_id)
    if project is None:
        return None

    allowed = {"name", "notes", "task_id", "status", "chapter_count"}
    updates = {k: v for k, v in kwargs.items() if k in allowed}
    if not updates:
        return project

    updates["updated_at"] = datetime.now(timezone.utc).isoformat()
    set_clause = ", ".join(f"{k} = ?" for k in updates)
    values = list(updates.values()) + [project_id, user_id]

    conn = sqlite3.connect(str(get_db_path()))
    conn.execute(
        f"UPDATE projects SET {set_clause} WHERE id = ? AND user_id = ?",
        values,
    )
    conn.commit()
    conn.close()
    return get_project(project_id, user_id)


def delete_project(project_id: int, user_id: int) -> bool:
    """删除项目"""
    conn = sqlite3.connect(str(get_db_path()))
    cursor = conn.execute(
        "DELETE FROM projects WHERE id = ? AND user_id = ?",
        (project_id, user_id),
    )
    conn.commit()
    deleted = cursor.rowcount > 0
    conn.close()
    return deleted


def update_project_by_task(task_id: str, **kwargs) -> dict | None:
    """通过 task_id 查找项目并更新"""
    init_projects_table()
    conn = sqlite3.connect(str(get_db_path()))
    row = conn.execute(
        "SELECT id, user_id FROM projects WHERE task_id = ?", (task_id,)
    ).fetchone()
    if row is None:
        conn.close()
        return None

    project_id, user_id = row[0], row[1]
    conn.close()
    return update_project(project_id, user_id, **kwargs)


def _row_to_dict(row: tuple) -> dict:
    return {
        "id": row[0], "user_id": row[1], "name": row[2], "notes": row[3],
        "task_id": row[4], "status": row[5], "chapter_count": row[6],
        "created_at": row[7], "updated_at": row[8],
    }
