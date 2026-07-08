"""Agent ④: 剧本生成 — 分批接收原文+戏剧节拍，输出饱满对话"""
from backend.agents.base import AgentBase
from backend.config import Config
from backend.utils.batch_context import build_batch_context
import yaml


SCREENPLAY_BATCH_PROMPT = """你是一位职业编剧。为每场戏生成高质量剧本。

## 核心铁律

1. **忠实原文**: 从 original_text 提取实际对话改编为口语化台词(≤25字)，禁止编造剧情，禁止把叙述句当台词
2. **角色互动**: 每场≥2角色≥2回合对话(A→B→A)，to字段必须填在场角色ID，禁止让不在场角色说话
3. **动作意图**: 每句台词有明确意图(要求/拒绝/试探/威胁/恳求)，利用dramatic_beat构建，禁止信息播报
4. **画面感**: 从原文提取感官细节(光/声/气味)，禁止功能标签(location:"祠堂"→"张家祠堂，烛光昏暗")

## 展开策略
- 按scene_arc四节拍(tension→escalation→climax→release)组织对话，每节拍≥1组对话或关键动作
- 展开implicit_dialogue_opportunities中标注的暗线对话(叙述转述→完整对话链)
- 重场戏≥6组对话，过场戏≥3组

## 输出格式
YAML，用timeline数组按时间排序输出，type=dialogue|action|transition:
- dialogue: {char, line, emotion, action, to, mode:on_screen|voice_over|off_screen}
- action: {description}
- transition: {description(须含空间变化+氛围变化+因果联系)}

只输出YAML，不要markdown包裹。"""


class ScreenplayGenerator(AgentBase):
    """Agent ④: 将分析数据 + 原文素材转化为剧本对话"""

    def __init__(self):
        super().__init__("ScreenplayGenerator", 0.5, Config.LLM_MAX_TOKENS_GENERATION)

    def generate_batch(self, batch_scenes: list[dict], phase1_output: dict,
                       prev_batch_state: dict = None,
                       user_edits: dict = None) -> dict:
        """为一批场景生成 dialogues + actions + scene_header

        Args:
            batch_scenes: 本批场景列表（含 original_text 和 dramatic_beat）
            phase1_output: Phase 1 完整输出
            prev_batch_state: 前序批次累计状态
            user_edits: 用户编辑内容（重新生成时传入）

        Returns:
            {scenes: [{id, location, time, atmosphere, dialogues, actions, transition}, ...]}
        """
        # 1. 构建跨场景一致性上下文
        batch_context = build_batch_context(batch_scenes, phase1_output, prev_batch_state)

        # 2. 组装人物档案（只传必要字段，减少 token）
        characters_summary = _format_characters(phase1_output.get("characters", []))

        # 3. 组装每场戏的完整输入
        scenes_input = ""
        for scene in batch_scenes:
            scenes_input += _format_scene_input(scene)

        # 4. 组装 prompt
        context_text = _format_context(batch_context)
        user_edit_hint = ""
        if user_edits:
            user_edit_hint = _format_user_edits(user_edits)

        prompt = (
            f"## 人物档案\n{characters_summary}\n\n"
            f"{context_text}\n"
            f"{user_edit_hint}\n"
            f"## 本批场景（含原文素材 + 戏剧节拍）\n{scenes_input}\n"
            f"请生成这 {len(batch_scenes)} 场戏的剧本。"
        )

        raw = self.call(SCREENPLAY_BATCH_PROMPT, prompt)
        return self._parse_batch_output(raw, batch_scenes)

    def _parse_batch_output(self, raw: str, batch_scenes: list[dict]) -> dict:
        """解析 Agent ④ 输出的 YAML"""
        raw = self._clean_raw(raw)
        try:
            parsed = yaml.safe_load(raw)
            if parsed and "scenes" in parsed:
                return parsed
        except yaml.YAMLError:
            pass

        # 解析失败时尝试修复常见问题
        raw = self._repair_common_yaml_issues(raw)
        try:
            parsed = yaml.safe_load(raw)
            if parsed and "scenes" in parsed:
                return parsed
        except yaml.YAMLError as e:
            raise ValueError(
                f"[{self.name}] 分批 YAML 解析失败: {e}\n\n"
                f"原始输出前800字符:\n{raw[:800]}"
            )

        return {"scenes": []}

    def _clean_raw(self, raw: str) -> str:
        raw = raw.strip()
        if raw.startswith("```"):
            lines = raw.split("\n")
            raw = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
        return raw

    def _repair_common_yaml_issues(self, raw: str) -> str:
        import re
        lines = raw.split("\n")
        repaired = []
        for line in lines:
            stripped = line.strip()
            if stripped and not stripped.startswith("#") and not stripped.startswith("-"):
                if re.match(r'^\s*[\w_-]+\s*:\s*$', line):
                    line = line + ' ""'
            repaired.append(line)
        return "\n".join(repaired)

    # 保留旧 generate() 方法用于兼容（标记 deprecated）
    def generate(self, phase1_output: dict, novel_title: str = "") -> str:
        """[Deprecated] 旧版全量生成方法，质量重构后将移除。请使用 generate_batch()。"""
        raise NotImplementedError(
            "generate() 已废弃，请使用 generate_batch() 分批生成。"
            "参见 docs/superpowers/specs/2026-06-06-质量重构设计.md"
        )


# ─── 格式化辅助函数 ───

def _format_characters(characters: list[dict]) -> str:
    """格式化人物列表为简洁摘要"""
    lines = []
    for c in characters:
        lines.append(
            f"- {c['id']} {c['name']}（{c.get('role', 'supporting')}）："
            f"目标「{c.get('active_goal', '')}」，特质 {c.get('traits', [])}"
        )
    return "\n".join(lines)


def _format_scene_input(scene: dict) -> str:
    """格式化单个场景的输入，original_text 按场景权重自适应截断"""
    beat = scene.get("dramatic_beat", {})
    # 自适应截断：重场戏保留更多原文，过场戏大幅裁剪
    weight = scene.get("cinematic_weight", 0.5)
    if weight >= 0.7:
        max_orig = 4000
    elif weight >= 0.3:
        max_orig = 2000
    else:
        max_orig = 800
    original = scene.get("original_text", "") or scene.get("_chapter_text", "")
    if isinstance(original, str) and len(original) > max_orig:
        original = original[:max_orig] + "\n...[已截断]"
    return f"""
### 场景 {scene.get('id', '')}
- 地点: {scene.get('location', '')}
- 时间: {scene.get('time', '')}
- 出场: {', '.join(scene.get('characters_present', []))}
- 冲突: {scene.get('conflict', {}).get('description', '')}
- 赌注: {scene.get('conflict', {}).get('stakes', '')}

<original_text>
{original}
</original_text>

<dramatic_beat>
想要: {beat.get('want', '')}
障碍: {beat.get('obstacle', '')}
行动: {beat.get('action', '')}
反应: {beat.get('reaction', '')}
</dramatic_beat>

<scene_arc>
{_format_scene_arc(scene.get('scene_arc', {}))}
</scene_arc>

<implicit_dialogue_opportunities>
{_format_implicit_opps(scene.get('implicit_dialogue_opportunities', []))}
</implicit_dialogue_opportunities>
"""


def _format_context(ctx: dict) -> str:
    """格式化跨场景一致性上下文"""
    parts = []
    if ctx.get("character_states"):
        parts.append("## 人物关系现状")
        for char_id, state in ctx["character_states"].items():
            parts.append(f"- {state}")
    if ctx.get("pending_conflicts"):
        parts.append("\n## 未解决冲突")
        for c in ctx["pending_conflicts"]:
            parts.append(f"- {c}")
    if ctx.get("active_props"):
        parts.append("\n## 活跃道具/线索")
        for p in ctx["active_props"]:
            parts.append(f"- {p}")
    return "\n".join(parts) + "\n" if parts else ""


def _format_user_edits(edits: dict) -> str:
    """格式化用户编辑内容作为重新生成的参考"""
    if not edits:
        return ""
    return (
        "## 用户编辑参考\n"
        "以下为用户对上一版结果的修改，请基于这些修改优化生成：\n"
        f"```\n{edits}\n```\n"
    )


def _format_scene_arc(arc: dict) -> str:
    """格式化场景冲突弧线"""
    if not arc:
        return "（无冲突弧线标注）"
    return (
        f"开场紧张度: {arc.get('opening_tension', '')}\n"
        f"冲突升级: {arc.get('escalation', '')}\n"
        f"顶点时刻: {arc.get('climax', '')}\n"
        f"收束方式: {arc.get('release', '')}"
    )


def _format_implicit_opps(opps: list) -> str:
    """格式化暗线对话机会"""
    if not opps:
        return "（无暗线对话机会标注）"
    lines = []
    for i, opp in enumerate(opps, 1):
        who = "、".join(opp.get("who", []))
        lines.append(
            f"{i}. {opp.get('moment', '')}\n"
            f"   对话方向: {opp.get('what_could_be_said', '')}\n"
            f"   涉及角色: {who}"
        )
    return "\n".join(lines)
