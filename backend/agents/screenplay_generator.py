"""Agent ④: 剧本生成 — YAML 剧本生成 + 内心独白外化"""
from backend.agents.base import AgentBase
from backend.config import Config
import yaml
import json
from datetime import datetime, timezone


SCREENPLAY_GENERATOR_PROMPT = """你是一位经验丰富的职业编剧。你的任务是将小说的分析数据转化为标准剧本。

## 输入数据
你会收到：人物档案、场景序列、弧光事件、主题、母题、内心独白标记。

## 输出要求
严格按以下 YAML Schema 生成剧本（只输出 YAML，不要 markdown 代码块）：

每个场景 (scene) 必须包含：
- id, location, time
- conflict: {type: 冲突类型, description: 冲突描述, stakes: 赌注}
- themes: [主题ID列表]
- subplot: 子情节ID
- cinematic_weight: 0-1 视觉冲击力
- dialogues: [{char, line, emotion, action, to, mode: "on_screen"|"voice_over"|"off_screen"}]
- transitions: 转场方式

## 关键规则
1. **内心独白外化**: 如果小说原文有内心活动，不要直接作为画外音！将它转化为：
   - 角色的外部动作（颤抖的手指、躲闪的眼神、突然的沉默）
   - 道具的使用（反复擦拭某物、盯着照片）
   - 环境的呼应（雷声、雨势、烛光摇曳）
   在 internal_monologue_source.externalization 字段中记录你的转化策略。

2. **用对话推进冲突**: 每句台词都应该服务于冲突，而非解释冲突。角色说话是为了"得到什么"，而非"告诉观众什么"。

3. **视觉化思维**: 每场戏问自己"摄影机看到了什么？"而不是"角色在想什么？"

输出必须是完整的 YAML，包含 play 顶层键。
"""


class ScreenplayGenerator(AgentBase):
    """Agent ④: 将分析数据转化为结构化 YAML 剧本"""

    def __init__(self):
        super().__init__("ScreenplayGenerator", Config.LLM_TEMPERATURE_GENERATION)

    def generate(self, phase1_output: dict, novel_title: str = "") -> str:
        """生成剧本 YAML 字符串"""
        input_data = {
            "novel_title": novel_title,
            "characters": phase1_output.get("characters", []),
            "scenes": phase1_output.get("scenes", []),
            "subplots": phase1_output.get("subplots", []),
            "arcs": phase1_output.get("arcs", {}),
            "themes": phase1_output.get("themes", []),
            "motifs": phase1_output.get("motifs", []),
            "internal_monologues": phase1_output.get("internal_monologues", []),
        }

        prompt = (
            "## 分析数据\n```json\n"
            + _safe_json_dumps(input_data)
            + "\n```\n\n"
            + "请将以上分析数据转化为完整的剧本 YAML。\n"
            + "重要：只输出 YAML 内容，不要用 ```yaml 包裹。"
        )

        raw = self.call(SCREENPLAY_GENERATOR_PROMPT, prompt)
        raw = raw.strip()
        if raw.startswith("```"):
            lines = raw.split("\n")
            raw = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])

        # 验证 YAML 可解析
        try:
            parsed = yaml.safe_load(raw)
            if not parsed or "play" not in parsed:
                raise ValueError("生成的 YAML 缺少顶层 play 键")
        except yaml.YAMLError as e:
            raise ValueError(f"剧本 YAML 解析失败: {e}\n\n原始输出前500字符:\n{raw[:500]}")

        return raw


def _safe_json_dumps(obj, max_str_len=500) -> str:
    """安全序列化，截断过长的字符串"""
    def truncate_strings(o):
        if isinstance(o, str) and len(o) > max_str_len:
            return o[:max_str_len] + "...[truncated]"
        if isinstance(o, dict):
            return {k: truncate_strings(v) for k, v in o.items()}
        if isinstance(o, list):
            return [truncate_strings(item) for item in o]
        return o
    return json.dumps(truncate_strings(obj), ensure_ascii=False, indent=2)
