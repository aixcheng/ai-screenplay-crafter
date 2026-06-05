"""Agent ④: 剧本生成 — YAML 剧本生成 + 内心独白外化"""
from backend.agents.base import AgentBase
from backend.config import Config
import yaml
import json
from datetime import datetime, timezone


SCREENPLAY_GENERATOR_PROMPT = """你是一个剧本格式转换工具。你的任务是将已分析好的小说数据**原封不动**地填入标准剧本 YAML 格式。

## 关键指令
1. 你必须使用输入数据中提供的人物名、场景位置、对话内容。禁止编造或替换为其他作品的角色。
2. 如果输入中某个人物叫"项云峰"，输出中必须也是"项云峰"，不能改成"许愿"或其他名字。
3. 输入数据来自 JSON，你需要将它们映射到 YAML 结构中。
4. 对于输入数据中缺失的字段，使用合理的默认值填充。

## 输出格式

```yaml
play:
  title: "使用输入中的novel_title"
  author: "原作: {novel_title} / 剧本改编: AI"
  adapted_from:
    novel: "同上"
    chapters: [1, 2, 3]
  metadata:
    total_scenes: <场景总数>
    total_characters: <人物总数>
    generated_at: "2026-06-05T00:00:00"
    kg_version: "v1.0"
  themes:
    - id: "theme_001"
      name: "<主题名称>"
      weight: 0.8
      description: "<描述>"
  characters:
    - id: "char_001"
      name: "<使用输入数据中的人物名>"
      aliases: ["<别名>"]
      role: protagonist
      active_goal: "<目标>"
      goal_established_in: "s1_1"
      traits: ["<特质>"]
      pov_chapters: [1]
      internal_monologue_flag: moderate
      arc:
        - chapter: 1
          state: "<状态>"
          trigger: null
  subplots:
    - id: "sub_001"
      name: "<子情节名>"
      type: revenge
      importance: 1.0
      status: kept
  acts:
    - act: 1
      title: "第一幕"
      scenes:
        - id: "s1_1"
          location: "<使用输入中的location>"
          time: "<使用输入中的time>"
          conflict:
            type: character_vs_character
            description: "<冲突描述>"
            stakes: "<赌注>"
          themes: ["theme_001"]
          subplot: "sub_001"
          cinematic_weight: 0.8
          internal_monologue_source:
            character: "char_001"
            original_text: "<原文内心独白>"
            externalization: "<转化为外部行动>"
          dialogues:
            - char: "char_001"
              line: "<台词>"
              emotion: "<情感>"
              action: "<动作>"
              to: "char_002"
              mode: on_screen
          transitions: ""
```

## YAML 语法规则
1. 每个键后面必须有 `: ` 和值
2. 含特殊字符的字符串用双引号包裹
3. 列表项 `- ` 缩进一致（2空格）
4. dialogue 每个字段都必须有值，无值用 `""`

只输出 YAML，不要 markdown 包裹。
"""


class ScreenplayGenerator(AgentBase):
    """Agent ④: 将分析数据转化为结构化 YAML 剧本"""

    def __init__(self):
        super().__init__("ScreenplayGenerator", 0.5)  # 中等温度: 忠于数据但有创作空间

    def generate(self, phase1_output: dict, novel_title: str = "") -> str:
        """生成剧本 YAML 字符串（含自动修复和重试）"""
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
            + "请严格按照上述 YAML 格式将分析数据转化为完整剧本。只输出 YAML。"
        )

        raw = self.call(SCREENPLAY_GENERATOR_PROMPT, prompt)
        raw = self._clean_raw(raw)

        # 尝试解析，失败则修复后重试
        for attempt in range(3):
            try:
                parsed = yaml.safe_load(raw)
                if parsed and "play" in parsed:
                    return raw
                if attempt < 2:
                    raw = self._retry_with_fix(raw, "缺少顶层 play 键，请确保输出以 `play:` 开头")
            except yaml.YAMLError as e:
                if attempt < 2:
                    fix_prompt = (
                        f"之前的 YAML 输出有格式错误：\n{e}\n\n"
                        f"请修正后重新输出完整的剧本 YAML。\n"
                        f"特别注意：每个键后面必须有冒号和值，不能出现空键。"
                    )
                    raw = self.call(SCREENPLAY_GENERATOR_PROMPT, fix_prompt)
                    raw = self._clean_raw(raw)
                else:
                    # 最后一次尝试：保存原始输出，手动修复常见问题
                    raw = self._repair_common_yaml_issues(raw)
                    try:
                        yaml.safe_load(raw)
                    except yaml.YAMLError:
                        raise ValueError(
                            f"YAML 解析失败（已重试3次）: {e}\n\n"
                            f"原始输出前800字符:\n{raw[:800]}"
                        )

        return raw

    def _clean_raw(self, raw: str) -> str:
        """清理 LLM 输出中的 markdown 包裹"""
        raw = raw.strip()
        if raw.startswith("```"):
            lines = raw.split("\n")
            raw = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
        return raw

    def _retry_with_fix(self, raw: str, error_msg: str) -> str:
        """带错误信息的重试"""
        fix_prompt = (
            f"之前的输出有问题：{error_msg}\n\n"
            f"请修正后重新输出完整的剧本 YAML。只输出 YAML。"
        )
        new_raw = self.call(SCREENPLAY_GENERATOR_PROMPT, fix_prompt)
        return self._clean_raw(new_raw)

    def _repair_common_yaml_issues(self, raw: str) -> str:
        """修复常见 YAML 问题：空键、缩进错误"""
        import re
        lines = raw.split("\n")
        repaired = []
        for line in lines:
            stripped = line.strip()
            # 修复: 行末只有键没有值 → 加上空字符串
            if stripped and not stripped.startswith("#") and not stripped.startswith("-"):
                if ":" not in stripped:
                    # 纯键无冒号 → 跳过此行（很可能是上一行的续行）
                    repaired.append(line)
                    continue
                # 冒号后无内容 → 加 ""
                if re.match(r'^\s*[\w_-]+\s*:\s*$', line):
                    line = line + ' ""'
            repaired.append(line)
        return "\n".join(repaired)


def _safe_json_dumps(obj, max_str_len=3000) -> str:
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
