"""项目管理 API"""
from flask import Blueprint, request, jsonify, g
from backend.auth import login_required
from backend.models.project import (
    create_project, get_projects_by_user, get_project,
    update_project, delete_project,
)

project_bp = Blueprint("projects", __name__)


@project_bp.route("/projects", methods=["GET"])
@login_required
def list_projects():
    """获取当前用户的所有项目"""
    projects = get_projects_by_user(g.current_user_id)
    return jsonify({"projects": projects})


@project_bp.route("/projects", methods=["POST"])
@login_required
def new_project():
    """创建新项目"""
    data = request.get_json()
    if not data or "name" not in data:
        return jsonify({"error": "缺少项目名称"}), 400

    name = (data.get("name") or "").strip()
    if len(name) < 1:
        return jsonify({"error": "项目名称不能为空"}), 400

    project = create_project(
        user_id=g.current_user_id,
        name=name,
        notes=data.get("notes", ""),
        chapter_count=data.get("chapter_count", 0),
    )
    return jsonify({"project": project}), 201


@project_bp.route("/projects/<int:project_id>", methods=["GET"])
@login_required
def get_single_project(project_id):
    """获取单个项目详情"""
    project = get_project(project_id, g.current_user_id)
    if project is None:
        return jsonify({"error": "项目不存在"}), 404
    return jsonify({"project": project})


@project_bp.route("/projects/<int:project_id>", methods=["PUT"])
@login_required
def edit_project(project_id):
    """更新项目信息"""
    data = request.get_json()
    if not data:
        return jsonify({"error": "请求体不能为空"}), 400

    project = update_project(project_id, g.current_user_id, **data)
    if project is None:
        return jsonify({"error": "项目不存在"}), 404
    return jsonify({"project": project})


@project_bp.route("/projects/<int:project_id>", methods=["DELETE"])
@login_required
def remove_project(project_id):
    """删除项目"""
    ok = delete_project(project_id, g.current_user_id)
    if not ok:
        return jsonify({"error": "项目不存在"}), 404
    return jsonify({"status": "ok", "message": "项目已删除"})
