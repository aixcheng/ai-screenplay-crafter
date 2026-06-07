"""认证 API — 注册 / 登录 / 当前用户"""
from flask import Blueprint, request, jsonify, g
from backend.models.user import create_user, verify_user, get_user_by_id
from backend.auth import create_token, login_required
from backend.utils.rate_limit import rate_limit

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/auth/register", methods=["POST"])
@rate_limit(max_calls=3, per_seconds=60)
def register():
    """注册新用户"""
    data = request.get_json()
    if not data:
        return jsonify({"error": "请求体不能为空"}), 400

    username = (data.get("username") or "").strip()
    password = (data.get("password") or "").strip()

    if len(username) < 2:
        return jsonify({"error": "用户名至少2个字符"}), 400
    if len(password) < 4:
        return jsonify({"error": "密码至少4个字符"}), 400

    user = create_user(username, password)
    if user is None:
        return jsonify({"error": "用户名已被注册"}), 409

    token = create_token(user["id"], user["username"])
    return jsonify({"token": token, "user": user}), 201


@auth_bp.route("/auth/login", methods=["POST"])
@rate_limit(max_calls=5, per_seconds=60)
def login():
    """用户登录"""
    data = request.get_json()
    if not data:
        return jsonify({"error": "请求体不能为空"}), 400

    username = (data.get("username") or "").strip()
    password = (data.get("password") or "").strip()

    user = verify_user(username, password)
    if user is None:
        return jsonify({"error": "用户名或密码错误"}), 401

    token = create_token(user["id"], user["username"])
    return jsonify({"token": token, "user": user})


@auth_bp.route("/auth/me", methods=["GET"])
@login_required
def me():
    """获取当前登录用户信息"""
    user = get_user_by_id(g.current_user_id)
    if user is None:
        return jsonify({"error": "用户不存在"}), 404
    return jsonify({"user": user})
