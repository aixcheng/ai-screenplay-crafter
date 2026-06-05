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


@api_bp.route("/export/<task_id>", methods=["GET"])
def export_screenplay(task_id):
    task = get_task(task_id)
    if task is None:
        return jsonify({"error": "任务不存在"}), 404
    return jsonify({"error": "导出功能尚未实现"}), 501
