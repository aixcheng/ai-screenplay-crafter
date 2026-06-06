"""用户模型 — SQLite 持久化"""
import sqlite3
import bcrypt
from datetime import datetime, timezone
from backend.models.task import get_db_path


def init_users_table():
    """初始化用户表"""
    conn = sqlite3.connect(str(get_db_path()))
    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def create_user(username: str, password: str) -> dict | None:
    """创建用户，返回用户字典；用户名已存在返回 None"""
    init_users_table()
    password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    now = datetime.now(timezone.utc).isoformat()

    conn = sqlite3.connect(str(get_db_path()))
    try:
        conn.execute(
            "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
            (username, password_hash, now),
        )
        conn.commit()
        user_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        conn.close()
        return {"id": user_id, "username": username, "created_at": now}
    except sqlite3.IntegrityError:
        conn.close()
        return None


def verify_user(username: str, password: str) -> dict | None:
    """验证用户名密码，成功返回用户字典，失败返回 None"""
    init_users_table()
    conn = sqlite3.connect(str(get_db_path()))
    row = conn.execute(
        "SELECT id, username, password_hash, created_at FROM users WHERE username = ?",
        (username,),
    ).fetchone()
    conn.close()

    if row is None:
        return None
    if bcrypt.checkpw(password.encode("utf-8"), row[2].encode("utf-8")):
        return {"id": row[0], "username": row[1], "created_at": row[3]}
    return None


def get_user_by_id(user_id: int) -> dict | None:
    """通过 ID 查询用户"""
    conn = sqlite3.connect(str(get_db_path()))
    row = conn.execute(
        "SELECT id, username, created_at FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    conn.close()
    if row is None:
        return None
    return {"id": row[0], "username": row[1], "created_at": row[2]}
