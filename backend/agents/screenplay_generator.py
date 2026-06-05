"""Agent ④: 剧本生成 — YAML 剧本生成 + 内心独白外化"""
from backend.agents.base import AgentBase
from backend.config import Config
import yaml
import json
from datetime import datetime, timezone


SCREENPLAY_GENERATOR_PROMPT = """你是一位职业编剧，擅长将小说改编为剧本。你的任务是将小说分析数据转化为高质量的剧本场景。

## 核心规则（违反任何一条都是不合格的）

### 规则 1: 严禁旁白当台词
小说原文是叙述，剧本是对话。你绝不能把叙述句直接复制进 dialogue.line。
- 错误: line: "大姑夫说我是个扫把星，还说我们家是破落户"
- 正确: 让角色在场景中真正说出这句话，或通过行动表达出来
  大姑夫: "借什么借！你们家那个破落户，借了拿什么还？"
  项云峰: （低头不语，指甲掐进掌心）

### 规则 2: 每场戏至少两个角色对话，dialogue.to 不能为空
独白不是戏。每场戏的 dialogue 列表中：
- 必须有至少 2 条对话，且来自不同的角色
- 每条 dialogue 的 "to" 字段必须填写在场另一个角色的 ID（如 char_002），禁止留空
- 如果原文只有一个人物，根据上下文合理添加一个对话对象

### 规则 3: 对话要有冲突和推进
每句台词都是角色为了"得到什么"而说的。避免：
- 解释性台词（"我是项云峰，我从小..."）
- 信息播报（"现在我要去潘家园了"）
- 自言自语式叙述
正确的台词应该包含: 要求/拒绝/试探/威胁/恳求/嘲讽/回避

### 规则 4: 台词要口语化
- 短句为主，每句话不超过25字
- 用口语词（"啥""咋""吧""啊""嘛"等）
- 角色说话应该听起来像真人，不像书面文章

### 规则 5: 忠实于输入数据
- 人物名、场景地点必须使用输入数据中的真实名称
- 禁止改用其他作品的人物或情节

## 对话改编示例

输入叙述: "我去大姑家借钱，背地里听到大姑夫说我是扫把星，说我们家是破落户。"

剧本改编:
  dialogues:
    - char: "char_001"
      line: "大姑，奶奶的腿摔了，手术要三千..."
      emotion: "低声下气"
      action: "站在门口没敢进去"
      to: "char_005"
      mode: on_screen
    - char: "char_007"
      line: "又来了？上次借的还没还呢！"
      emotion: "不耐烦"
      action: "从里屋走出来"
      to: "char_001"
      mode: off_screen
    - char: "char_005"
      line: "你少说两句..."
      emotion: "为难"
      action: "掏口袋"
      to: "char_007"
      mode: on_screen
    - char: "char_007"
      line: "我说什么了？他们家就是破落户！扫把星！"
      emotion: "刻薄，大声"
      action: "摔筷子"
      to: "char_001"
      mode: on_screen
    - char: "char_001"
      line: ""
      emotion: "屈辱"
      action: "转身走入雪中，指甲掐进掌心"
      to: ""
      mode: on_screen

## 输出格式

严格按照以下 YAML 结构输出（只输出 YAML，不要 markdown 包裹）：

play:
  title: "<小说标题>"
  author: "原作: <小说名> / 剧本改编: AI"
  adapted_from: {novel: "<小说名>", chapters: [1, 2, 3]}
  metadata: {total_scenes: <N>, total_characters: <N>, generated_at: "2026-06-05T00:00:00", kg_version: "v1.0"}
  themes: [{id: "theme_001", name: "<名称>", weight: 0.8, description: "<描述>"}]
  characters: [{id: "char_001", name: "<真实人物名>", aliases: [], role: protagonist, active_goal: "<目标>", goal_established_in: "s1_1", traits: ["<特质>"], pov_chapters: [1], internal_monologue_flag: moderate, arc: [{chapter: 1, state: "<状态>", trigger: null}]}]
  subplots: [{id: "sub_001", name: "<名称>", type: revenge, importance: 1.0, status: kept}]
  acts:
    - act: 1
      title: "第一幕"
      scenes:
        - id: "s1_1"
          location: "<地点>"
          time: "<时间>"
          conflict: {type: character_vs_character, description: "<冲突>", stakes: "<赌注>"}
          themes: ["theme_001"]
          subplot: "sub_001"
          cinematic_weight: 0.8
          internal_monologue_source: {character: "char_001", original_text: "<原文>", externalization: "<转化为外部行动>"}
          dialogues:
            - {char: "char_001", line: "<口语化台词>", emotion: "<情感>", action: "<动作>", to: "char_002", mode: on_screen}
          transitions: ""

## YAML 语法
- 每个键后必须有 `: ` 和值，不能用空键
- 含特殊字符的字符串用双引号包裹
- dialogue 每个字段都必须有值，无值用 `""`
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
