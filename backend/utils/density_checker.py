"""场景密度结构校验 — 纯规则，不调用 LLM"""


def check_scene_density(scene: dict) -> dict:
    """对单个场景做结构密度评估

    Returns:
        {score: 1-10, issues: [...], suggestions: [...]}
    """
    issues = []
    suggestions = []

    cinematic_weight = scene.get("cinematic_weight", 0.5)
    # 支持 timeline 格式和旧格式
    timeline = scene.get("timeline", [])
    if timeline:
        dialogues = [t for t in timeline if t.get("type") == "dialogue"]
        actions = [t for t in timeline if t.get("type") == "action"]
        transitions = [t for t in timeline if t.get("type") == "transition"]
    else:
        dialogues = scene.get("dialogues", [])
        actions = scene.get("actions", [])
        transitions = scene.get("transitions", [])
    timeline_count = len(dialogues) + len(actions) + len(transitions)

    scene_type = _classify_scene(cinematic_weight, timeline_count)

    # ── 按场景类型的数量底线 ──
    mins = {"heavy": 6, "developing": 4, "transitional": 1}
    if timeline_count < mins[scene_type]:
        issues.append({
            "type": "sparse_timeline",
            "detail": f"时间线仅{timeline_count}条（{scene_type}场景建议≥{mins[scene_type]}条）",
            "severity": "high" if scene_type == "heavy" else "medium",
        })

    # ── 对话/动作比 ──
    if len(dialogues) == 0 and len(actions) > 0 and scene_type != "transitional":
        issues.append({
            "type": "no_dialogue",
            "detail": "场景只有动作没有对白（默剧场景）",
            "severity": "high" if scene_type == "heavy" else "medium",
        })
    if len(dialogues) > 0 and len(actions) == 0 and scene_type != "transitional":
        suggestions.append({
            "type": "talking_heads",
            "detail": "场景纯对话无动作（\"说话头\"问题），建议穿插身体行动",
        })

    # ── 说话角色数 ──
    speakers = {d.get("char", "") for d in dialogues if d.get("char")}
    if len(speakers) <= 1 and len(dialogues) >= 2 and scene_type != "transitional":
        issues.append({
            "type": "monologue_scene",
            "detail": f"只有{len(speakers)}个角色在说话，缺少互动对手",
            "severity": "high",
        })

    # ── 回合深度：同一角色对是否有≥2个来回 ──
    if len(speakers) >= 2:
        char_pairs = []
        for d in dialogues:
            a, b = d.get("char", ""), d.get("to", "")
            if a and b:
                char_pairs.append(tuple(sorted([a, b])))
        max_rounds = 0
        for pair in set(char_pairs):
            max_rounds = max(max_rounds, char_pairs.count(pair))
        if max_rounds < 2 and len(dialogues) >= 3 and scene_type != "transitional":
            suggestions.append({
                "type": "shallow_exchange",
                "detail": "同一角色对之间缺少≥2个回合的深入互动",
            })

    # ── 冲突可见性 ──
    dramatic_beat = scene.get("dramatic_beat", {})
    has_want = bool(dramatic_beat.get("want"))
    has_obstacle = bool(dramatic_beat.get("obstacle"))
    if not (has_want and has_obstacle) and scene_type == "heavy":
        issues.append({
            "type": "missing_conflict",
            "detail": "重场戏缺少明确的want+obstacle戏剧节拍",
            "severity": "medium",
        })

    # ── 计算结构分 ──
    score = 10
    for issue in issues:
        if issue.get("severity") == "high":
            score -= 3
        else:
            score -= 1
    score = max(1, score)

    return {
        "score": score,
        "scene_type": scene_type,
        "timeline_count": timeline_count,
        "dialogue_count": len(dialogues),
        "action_count": len(actions),
        "unique_speakers": len(speakers),
        "issues": issues,
        "suggestions": suggestions,
    }


def check_batch_density(scenes: list[dict]) -> dict:
    """对一批场景做密度校验，返回汇总"""
    results = []
    total_score = 0

    for scene in scenes:
        r = check_scene_density(scene)
        results.append({"scene_id": scene.get("id", ""), **r})
        total_score += r["score"]

    avg_score = round(total_score / len(results), 1) if results else 0
    low_scenes = [r for r in results if r["score"] < 5]

    return {
        "average_score": avg_score,
        "total_scenes": len(results),
        "pass": avg_score >= 5 and len(low_scenes) == 0,
        "low_density_scenes": low_scenes,
        "details": results,
    }


def _classify_scene(weight, timeline_count):
    if weight >= 0.7:
        return "heavy"
    if weight <= 0.3 and timeline_count <= 2:
        return "transitional"
    return "developing"
