"""JWT 认证 — 生成/验证 token，login_required 装饰器"""
import jwt
import datetime
from functools import wraps
from flask import request, jsonify, g
from backend.config import Config

JWT_SECRET = getattr(Config, "JWT_SECRET", "dev-secret-change-in-production")
JWT_EXPIRY_HOURS = 72


def create_token(user_id: int, username: str) -> str:
    """生成 JWT token"""
    payload = {
        "user_id": user_id,
        "username": username,
        "exp": datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=JWT_EXPIRY_HOURS),
        "iat": datetime.datetime.now(datetime.timezone.utc),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def decode_token(token: str) -> dict | None:
    """解析 JWT token，返回 payload 或 None"""
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except (jwt.ExpiredSignatureError, jwt.InvalidTokenError):
        return None


def login_required(f):
    """装饰器：要求请求头携带 `Authorization: Bearer <token>`"""

    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "未登录，请先登录"}), 401

        token = auth_header[7:]
        payload = decode_token(token)
        if payload is None:
            return jsonify({"error": "登录已过期，请重新登录"}), 401

        g.current_user_id = payload["user_id"]
        g.current_username = payload["username"]
        return f(*args, **kwargs)

    return decorated


def optional_login(f):
    """装饰器：尝试解析 token 但不强制要求（用于公开页面数据）"""

    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            payload = decode_token(auth_header[7:])
            if payload:
                g.current_user_id = payload["user_id"]
                g.current_username = payload["username"]
        return f(*args, **kwargs)

    return decorated
