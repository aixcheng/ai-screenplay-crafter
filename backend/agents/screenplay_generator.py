"""Agent ④: 剧本生成 — 分批接收原文+戏剧节拍，输出饱满对话"""
from backend.agents.base import AgentBase
from backend.config import Config
from backend.utils.batch_context import build_batch_context
import yaml


SCREENPLAY_BATCH_PROMPT = """你是一位职业编剧，擅长将小说改编为剧本。

你的任务：为一批场景生成高质量对话——你拿到的不是摘要，而是每场戏的完整原文段落和戏剧节拍分析。

## 核心铁律（违反任一条即不合格）

### 规则 1: 严禁旁白当台词
从 original_text 中提取实际对话，改编为口语化台词。绝不能把叙述句复制进 line。
- 错误: line: "大姑夫说我是扫把星"
- 正确: 大姑夫: "你们家那个破落户，借了拿什么还？"

### 规则 2: 每场戏至少两个角色对话，dialogue.to 不能为空
- 至少 2 条对话，来自不同角色
- 每条 dialogue 的 to 必须填写在场另一个角色的 ID
- **所有对话的 char 和 to 必须来自 characters_present 列表中的角色**
- 禁止让不在场的角色说话（off_screen 角色也必须先出现在 characters_present 中）

### 规则 3: 台词要有动作意图
利用 dramatic_beat 构建每句台词：
- 角色"想要什么"→"说什么话去得到它"
- 台词包含：要求/拒绝/试探/威胁/恳求/嘲讽/回避
- 禁止解释性台词和信息播报

### 规则 3.5: 利用场景冲突弧线(scene_arc)
每场戏按照 tension→escalation→climax→release 四节拍展开：
- 对话从低紧张度开始，逐步升级到顶点，然后收束
- 同一对角色至少2个回合的深入互动（A→B→A才算互动）
- 每个节拍至少对应1组对话或1个关键动作

### 规则 3.6: 显化暗线对话(implicit_dialogue_opportunities)
原文中用叙述转述的对话空间，必须展开为真实对话：
- "大姑夫说我是扫把星"→ 写出完整的借钱/争执/塞钱对话链
- 标注了对话机会的地方，至少写3组对话覆盖该互动
- 展开时保持角色性格一致，不添加原文没有的剧情转折

### 规则 4: 台词口语化
- 短句为主，每句≤25字
- 用口语词（"啥""咋""吧""啊""嘛"等）

### 规则 5: 场景描述要有画面感
从原文中提取画面细节（烛光、雪、脚步声、气味），不是功能标签。
- 错误: location: "祠堂" / time: "深夜"
- 正确: location: "张家祠堂，烛光昏暗，祖先牌位在阴影中" / atmosphere: "压抑、肃杀"

### 规则 6: 忠实于原文
- 禁止编造原文中不存在的剧情
- 人物名使用输入数据中的真实名称

## 质量要求
- 重场戏（原文>2000字）：至少 6-8 组对话
- 过场戏（原文<1000字）：至少 3-4 组对话
- 每组对话必须包含：char, line（口语化台词）, emotion, action, to, mode

## 输出格式

关键：用统一的 timeline 数组输出，按时间先后顺序排列。对白和动作交错，先发生的先写。

scenes:
  - id: "s3_1"
    location: "张家祠堂。烛光昏暗，祖先牌位在阴影中若隐若现。"
    time: "深夜。大雪落在瓦片上，簌簌有声。"
    atmosphere: "压抑、肃杀"
    timeline:
      - {type: action, description: "张三跪在灵位前，手指在供桌上反复摩挲同一道裂痕"}
      - {type: dialogue, char: "char_001", line: "父亲，我该怎么做？", emotion: "迷茫", action: "低语", to: "", mode: voice_over}
      - {type: action, description: "门外传来急促的脚步声，张三迅速抹了把脸"}
      - {type: dialogue, char: "char_003", line: "三哥！李四的人到镇上了！", emotion: "急切", action: "推门而入，带进一阵冷风", to: "char_001", mode: on_screen}
      - {type: dialogue, char: "char_001", line: "我知道了。", emotion: "沉静", action: "起身，手按在剑柄上", to: "char_003", mode: on_screen}
      - {type: action, description: "张三推开祠堂大门，大雪扑面而来"}
      - {type: transition, description: "从昏暗的祠堂到明亮的雪地，压抑感被冷空气冲散——张三做出了复仇的决定"}

timeline 中每项的 type 必须是 dialogue / action / transition 之一。
dialogue 项包含: char, line, emotion, action, to, mode
action 项包含: description（描述当前发生的动作）
transition 项包含: description（必须含空间变化+氛围变化+因果联系，禁止只写"切至"）

最重要的：timeline 项必须严格按时间先后排列，先发生的事件排在前面。

只输出 YAML，不要 markdown 包裹。"""


class ScreenplayGenerator(AgentBase):
    """Agent ④: 将分析数据 + 原文素材转化为剧本对话"""

    def __init__(self):
        super().__init__("ScreenplayGenerator", 0.5)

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
    """格式化单个场景的输入"""
    beat = scene.get("dramatic_beat", {})
    return f"""
### 场景 {scene.get('id', '')}
- 地点: {scene.get('location', '')}
- 时间: {scene.get('time', '')}
- 出场: {', '.join(scene.get('characters_present', []))}
- 冲突: {scene.get('conflict', {}).get('description', '')}
- 赌注: {scene.get('conflict', {}).get('stakes', '')}

<original_text>
{scene.get('original_text', '')}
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
