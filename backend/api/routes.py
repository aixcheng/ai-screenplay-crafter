"""REST API 路由 — 共 7 个端点"""
from urllib.parse import quote

from flask import Blueprint, request, jsonify, Response
from backend.models.task import create_task, get_task, save_batch_data, TaskStatus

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

    batch_data = task.get("batch_data") or {}
    result = dict(task)
    result["current_batch"] = batch_data.get("current_batch", 0)
    result["total_batches"] = batch_data.get("total_batches", 0)
    result["batch_status"] = (
        batch_data.get("batch_statuses", [""])[batch_data.get("current_batch", 1) - 1]
        if batch_data.get("batch_statuses") and batch_data.get("current_batch", 0) > 0
        else "none"
    )
    return jsonify(result)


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

    try:
        from neo4j import GraphDatabase
        from backend.config import Config

        driver = GraphDatabase.driver(
            Config.NEO4J_URI, auth=(Config.NEO4J_USER, Config.NEO4J_PASSWORD))

        with driver.session() as session:
            # 查询所有节点
            nodes_result = session.run("""
                MATCH (n)
                OPTIONAL MATCH (n)-[r]->()
                RETURN DISTINCT n, labels(n) AS labels, id(n) AS neo_id
                LIMIT 200
            """)
            nodes = []
            for record in nodes_result:
                n = dict(record["n"])
                node_id = n.get("id") or n.get("name") or str(record["neo_id"])
                nodes.append({
                    "id": node_id,
                    "label": n.get("name") or n.get("id") or node_id,
                    "group": record["labels"][0] if record["labels"] else "Unknown",
                    "role": n.get("role", ""),
                    "traits": n.get("traits", []),
                    "cinematic_weight": n.get("cinematic_weight", 0),
                })

            # 查询所有关系
            edges_result = session.run("""
                MATCH (a)-[r]->(b)
                RETURN id(r) AS edge_id, id(a) AS source_id, id(b) AS target_id,
                       type(r) AS rel_type, a.id AS a_id, a.name AS a_name,
                       b.id AS b_id, b.name AS b_name,
                       r.intimacy AS intimacy, r.strength AS strength
                LIMIT 500
            """)
            edges = []
            seen = set()
            for record in edges_result:
                src = record["a_id"] or record["a_name"] or str(record["source_id"])
                tgt = record["b_id"] or record["b_name"] or str(record["target_id"])
                eid = f"{src}_{tgt}_{record['rel_type']}"
                if eid in seen:
                    continue
                seen.add(eid)
                edges.append({
                    "id": eid,
                    "source": src,
                    "target": tgt,
                    "label": record["rel_type"],
                    "intimacy": record.get("intimacy", 0) or 0,
                    "strength": record.get("strength", 0) or 0,
                })

        driver.close()
        return jsonify({"nodes": nodes, "edges": edges})

    except Exception as e:
        return jsonify({"nodes": [], "edges": [], "error": str(e)})


@api_bp.route("/batch/<task_id>/<int:batch_num>", methods=["GET"])
def get_batch(task_id, batch_num):
    """获取第 N 批的生成结果"""
    task = get_task(task_id)
    if task is None:
        return jsonify({"error": "任务不存在"}), 404

    batch_data = task.get("batch_data")
    if batch_data is None:
        return jsonify({"error": "分批数据尚未生成"}), 400

    batch_results = batch_data.get("batch_results", [])
    batch_idx = batch_num - 1

    if batch_idx < 0 or batch_idx >= len(batch_results):
        return jsonify({"error": f"批次 {batch_num} 不存在（共 {len(batch_results)} 批）"}), 404

    return jsonify({
        "task_id": task_id,
        "batch_num": batch_num,
        "total_batches": batch_data.get("total_batches", 0),
        "status": batch_data.get("batch_statuses", [""])[batch_idx] if batch_idx < len(batch_data.get("batch_statuses", [])) else "unknown",
        "scenes": batch_results[batch_idx].get("scenes", []),
    })


@api_bp.route("/batch/<task_id>/<int:batch_num>", methods=["PUT"])
def update_batch(task_id, batch_num):
    """保存用户编辑后的场景（"确认保存"操作）"""
    task = get_task(task_id)
    if task is None:
        return jsonify({"error": "任务不存在"}), 404

    data = request.get_json()
    if not data or "scenes" not in data:
        return jsonify({"error": "缺少 scenes 字段"}), 400

    batch_data = task.get("batch_data")
    if batch_data is None:
        return jsonify({"error": "分批数据尚未生成"}), 400

    batch_idx = batch_num - 1
    batch_results = batch_data.get("batch_results", [])
    if batch_idx < 0 or batch_idx >= len(batch_results):
        return jsonify({"error": f"批次 {batch_num} 不存在"}), 404

    batch_results[batch_idx] = {"scenes": data["scenes"]}
    batch_data["batch_results"] = batch_results
    batch_data["batch_statuses"][batch_idx] = "user_confirmed"

    save_batch_data(task_id, batch_data)

    all_confirmed = all(
        s in ("user_confirmed", "awaiting_review")
        for s in batch_data.get("batch_statuses", [])
    )
    if all_confirmed:
        from backend.models.task import update_status, TaskStatus
        update_status(task_id, TaskStatus.PHASE2_BATCHES_DONE)

    return jsonify({"status": "ok", "message": f"第 {batch_num} 批已保存"})


@api_bp.route("/batch/<task_id>/<int:batch_num>/regenerate", methods=["POST"])
def regenerate_batch(task_id, batch_num):
    """以用户编辑后的内容为参考，重新生成当前批"""
    task = get_task(task_id)
    if task is None:
        return jsonify({"error": "任务不存在"}), 404

    batch_data = task.get("batch_data")
    if batch_data is None:
        return jsonify({"error": "分批数据尚未生成"}), 400

    batch_idx = batch_num - 1
    if batch_idx < 0 or batch_idx >= batch_data.get("total_batches", 0):
        return jsonify({"error": f"批次 {batch_num} 不存在"}), 404

    data = request.get_json() or {}
    user_edits = data.get("edits", {})

    batch_scene_ids = batch_data.get("batches", [])[batch_idx]
    phase1 = task.get("phase1_output") or {}
    all_scenes = phase1.get("scenes", [])
    batch_scenes = [s for s in all_scenes if s["id"] in batch_scene_ids]

    prev_state = {}
    if batch_idx > 0:
        prev_state = {"completed_arc_events": {}}

    from backend.orchestrator import Orchestrator
    orch = Orchestrator()
    result = orch._run_batch(batch_scenes, phase1, prev_state, user_edits)

    batch_results = batch_data.get("batch_results", [])
    if batch_idx < len(batch_results):
        batch_results[batch_idx] = result
    batch_data["batch_results"] = batch_results
    batch_data["batch_statuses"][batch_idx] = "awaiting_review"
    save_batch_data(task_id, batch_data)

    return jsonify({
        "task_id": task_id,
        "batch_num": batch_num,
        "scenes": result.get("scenes", []),
    })


@api_bp.route("/export/<task_id>", methods=["GET"])
def export_screenplay(task_id):
    """导出剧本 YAML 文件（浏览器弹出保存对话框）"""
    task = get_task(task_id)
    if task is None:
        return jsonify({"error": "任务不存在"}), 404
    if task["status"] != TaskStatus.COMPLETED:
        return jsonify({"error": "任务尚未完成", "status": task["status"]}), 400

    p2 = task.get("phase2_output") or {}
    yaml_str = p2.get("screenplay_yaml", "")
    if not yaml_str:
        return jsonify({"error": "剧本数据为空"}), 404

    title = task.get("title", "剧本")
    safe_title = "".join(c for c in title if c.isalnum() or c in "._- ")
    filename = f"{safe_title}.yaml"

    return Response(
        yaml_str,
        mimetype="application/x-yaml; charset=utf-8",
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{quote(filename)}",
        },
    )


