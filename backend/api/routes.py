"""REST API 路由 — 共 7 个端点"""
from flask import Blueprint, request, jsonify
from backend.models.task import create_task, get_task

api_bp = Blueprint("api", __name__)


@api_bp.route("/ping", methods=["GET"])
def ping():
    return jsonify({"status": "ok", "service": "AI小说转剧本工具"})


@api_bp.route("/analyze", methods=["POST"])
def analyze():
    data = request.get_json()
    if not data or "content" not in data:
        return jsonify({"error": "缺少 content 字段"}), 400
    if not data["content"].strip():
        return jsonify({"error": "content 不能为空"}), 400

    chapter_count = data.get("chapter_count", 3)
    title = data.get("title", "未命名改编")

    task = create_task(title, chapter_count)

    # 异步启动 Pipeline
    from backend.orchestrator import Orchestrator
    orch = Orchestrator()
    orch.run_async(task["id"], data["content"])

    return jsonify(task), 201


@api_bp.route("/status/<task_id>", methods=["GET"])
def task_status(task_id):
    task = get_task(task_id)
    if task is None:
        return jsonify({"error": "任务不存在"}), 404
    return jsonify(task)


@api_bp.route("/screenplay/<task_id>", methods=["GET"])
def get_screenplay(task_id):
    task = get_task(task_id)
    if task is None:
        return jsonify({"error": "任务不存在"}), 404
    if task["status"] != "COMPLETED":
        return jsonify({"error": "任务尚未完成", "status": task["status"]}), 400
    if task["phase2_output"] is None:
        return jsonify({"error": "剧本数据不存在"}), 404
    return jsonify(task["phase2_output"])


@api_bp.route("/review/<task_id>", methods=["PUT"])
def update_review(task_id):
    task = get_task(task_id)
    if task is None:
        return jsonify({"error": "任务不存在"}), 404
    return jsonify({"status": "ok", "message": "修正已接收"})


@api_bp.route("/report/<task_id>", methods=["GET"])
def get_report(task_id):
    task = get_task(task_id)
    if task is None:
        return jsonify({"error": "任务不存在"}), 404
    if task["phase3_output"] is None:
        return jsonify({"error": "评估报告尚未生成"}), 404
    return jsonify(task["phase3_output"])


@api_bp.route("/kg/<task_id>", methods=["GET"])
def get_kg(task_id):
    task = get_task(task_id)
    if task is None:
        return jsonify({"error": "任务不存在"}), 404
    return jsonify({"nodes": [], "edges": []})


@api_bp.route("/export/<task_id>", methods=["GET"])
def export_screenplay(task_id):
    task = get_task(task_id)
    if task is None:
        return jsonify({"error": "任务不存在"}), 404
    return jsonify({"error": "导出功能尚未实现"}), 501
