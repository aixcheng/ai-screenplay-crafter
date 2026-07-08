"""跨场景一致性上下文 — 零 I/O，纯内存计算"""
from typing import Optional


def build_batch_context(
    batch_scenes: list[dict],
    phase1_output: dict,
    prev_batch_state: Optional[dict] = None,
) -> dict:
    """从 Phase 1 分析结果中计算本批场景的跨场景一致性上下文

    Args:
        batch_scenes: 本批要生成的场景列表
        phase1_output: Phase 1 完整输出 {characters, scenes, arcs, themes, motifs}
        prev_batch_state: 前序批次累计状态，首次调用为 None

    Returns:
        context dict 包含:
          - character_states: 每人截至本批前的 arc 状态
          - pending_conflicts: 未解决的冲突队列
          - active_props: 已登场未回收的道具/线索
          - relationship_tension: 人物间关系当前紧张度
    """
    characters = phase1_output.get("characters", [])
    arcs = phase1_output.get("arcs", {})
    all_scenes = phase1_output.get("scenes", [])
    motifs = phase1_output.get("motifs", [])

    # 1. 计算每人截至本批第一场之前的 arc 状态
    character_states = {}
    completed_events = {}
    if prev_batch_state:
        completed_events = prev_batch_state.get("completed_arc_events", {})

    for char in characters:
        char_id = char["id"]
        char_arcs = arcs.get(char_id, [])
        last_event = None
        for i, event in enumerate(char_arcs):
            if i <= completed_events.get(char_id, 0):
                last_event = event

        if last_event:
            trigger = last_event.get('trigger', '')
            character_states[char_id] = (
                f"[{char['name']}] {last_event.get('after_state', '')}"
                + (f" ∵{trigger}" if trigger else "")
            )
        elif char_arcs:
            character_states[char_id] = (
                f"[{char['name']}] {char_arcs[0].get('before_state', '')}"
            )
        else:
            character_states[char_id] = f"[{char['name']}] {char.get('active_goal', '')}"

    # 2. 未解决冲突（仅保留有赌注的）
    pending_conflicts = []
    batch_scene_ids = {s["id"] for s in batch_scenes}
    for scene in all_scenes:
        if scene["id"] in batch_scene_ids:
            continue
        conflict = scene.get("conflict", {})
        stakes = conflict.get("stakes", "")
        if stakes:
            pending_conflicts.append(
                f"[{scene['id']}] {conflict.get('description', '')} |{stakes}"
            )

    # 3. 活跃道具/线索
    active_props = []
    for motif in motifs:
        active_props.append(
            f"{motif.get('name', '')}: {', '.join(motif.get('occurrences', []))}"
        )

    # 4. 人物关系紧张度
    relationship_tension = {}
    for char in characters:
        for rel in char.get("relationships", []):
            key = f"{char['id']}->{rel.get('target', '')}"
            relationship_tension[key] = {
                "type": rel.get("type", ""),
                "intimacy": rel.get("intimacy", 5),
            }

    return {
        "character_states": character_states,
        "pending_conflicts": pending_conflicts[:5],
        "active_props": active_props[:5],
        "relationship_tension": relationship_tension,
    }
