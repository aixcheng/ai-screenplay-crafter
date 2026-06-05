"""Agent ③: 弧光追踪 — 性格转折点 + 主题/母题提取 + 内心独白标记"""
from backend.agents.base import AgentBase
from backend.config import Config

ARC_TRACKER_PROMPT = """你是一位专业的叙事分析 AI。你的任务是：
1. 追踪每个角色的性格弧光（character arc）
2. 识别小说的核心主题和反复出现的母题（motif）
3. 标记原文中的内心独白段落

## 弧光追踪
对每个主要角色，标注其性格转变的关键事件：
- chapter: 章节号
- trigger: 触发事件描述（首个可为 null）
- before_state: 事件前的性格状态
- after_state: 事件后的性格状态

## 主题提取
识别 2-5 个核心主题：
- id: "theme_001" 格式
- name: 主题名
- weight: 在故事中的重要性 0-1
- description: 一句话描述
- key_scene_ids: 与该主题最相关的场景 ID 列表

## 母题识别
识别反复出现的意象/符号：
- name: 如 "雪"、"剑"、"红色的门"
- type: visual/auditory/symbolic/temporal
- occurrences: 出现位置描述 ["第三章 · 祠堂", "第五章 · 决斗场"]

## 内心独白标记
标记小说中角色的内心活动段落：
- chapter: 章节号
- character_name: 角色名
- original_text: 原文内心独白片段
- suggested_externalization: 建议如何转化为外部行动/表情

输出 JSON 格式：
{
  "arcs": {
    "char_001": [
      {"chapter": 1, "trigger": null, "before_state": "懦弱逃避", "after_state": "懦弱逃避"},
      {"chapter": 2, "trigger": "目睹父亲被杀", "before_state": "懦弱逃避", "after_state": "愤怒觉醒"}
    ]
  },
  "themes": [
    {"id": "theme_001", "name": "复仇与宽恕", "weight": 0.8, "description": "复仇能否带来真正的解脱", "key_scene_ids": ["s1_1", "s3_1"]}
  ],
  "motifs": [
    {"name": "雪", "type": "visual", "occurrences": ["第一章 · 祠堂外大雪", "第三章 · 雪夜抉择"]}
  ],
  "internal_monologues": [
    {"chapter": 1, "character_name": "张三", "original_text": "他每晚都来这里...", "suggested_externalization": "张三的手指在供桌上反复摩挲同一道裂痕"}
  ]
}
"""


class ArcTracker(AgentBase):
    """Agent ③: 追踪性格弧光、提取主题/母题、标记内心独白"""

    def __init__(self):
        super().__init__("ArcTracker", Config.LLM_TEMPERATURE_ANALYSIS)

    def track(self, novel_text: str, characters: list[dict], scenes: list[dict]) -> dict:
        """基于人物和场景数据，追踪弧光 + 主题 + 母题"""
        char_summary = "\n".join(
            f"- {c['name']}（{c.get('role', '')}）: {c.get('active_goal', '')}，特质 {c.get('traits', [])}"
            for c in characters
        )
        scene_summary = "\n".join(
            f"- {s['id']} @ {s['location']}: {s.get('summary', s.get('conflict', {}).get('description', ''))}"
            for s in scenes[:30]
        )

        prompt = (
            f"## 人物列表\n{char_summary}\n\n"
            f"## 场景列表\n{scene_summary}\n\n"
            f"## 小说原文\n{novel_text[:12000]}\n\n"
            f"请追踪各角色的性格弧光、提取主题和母题、标记内心独白段落。"
        )
        raw = self.call(ARC_TRACKER_PROMPT, prompt)
        return self.parse_json_output(raw, self.name)
