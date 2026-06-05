"""Agent ②: 情节拆解 — 场景边界检测 + 冲突标注 + 子情节归属"""
from backend.agents.base import AgentBase
from backend.config import Config

SCENE_ANALYZER_PROMPT = """你是一位专业的剧本分析师。你的任务是将小说文本拆解为场景序列。

对每个场景，请标注：
- id: 场景 ID（用 "s{幕号}_{序号}" 格式，如 "s1_1"）
- location: 地点描述
- time: 时间描述
- summary: 场景内容一句话概括
- characters_present: 出场人物姓名列表
- conflict: 冲突标注
    - type: character_vs_character / character_vs_self / character_vs_society / character_vs_nature / character_vs_technology / character_vs_fate
    - description: 冲突简述
    - stakes: 赌注——失败会发生什么
- subplot_id: 子情节 ID（用 "sub_001", "sub_002" 格式）
- cinematic_weight: 视觉冲击力评分 0-1
- key_dialogues: 关键对话行（直接在文本中提取）

此外，请全局注册 subplots：
- id: 如 "sub_001"
- name: 子情节名称
- type: revenge/romance/mystery/political/coming_of_age/redemption/tragedy/other
- importance: 重要性 0-1
- status: 当前标记为 "kept"

输出严格的 JSON：
{
  "scenes": [
    {
      "id": "s1_1",
      "location": "张家老宅 - 祠堂",
      "time": "深夜 · 大雪",
      "summary": "张三在祠堂祈祷，王五带来李四逼近的消息",
      "characters_present": ["张三", "王五"],
      "conflict": {
        "type": "character_vs_character",
        "description": "李四的逼近打破了张三的沉寂",
        "stakes": "张三的家族存亡"
      },
      "subplot_id": "sub_001",
      "cinematic_weight": 0.85,
      "key_dialogues": ["'三哥，李四的人已经到镇上了。'"]
    }
  ],
  "subplots": [
    {"id": "sub_001", "name": "复仇主线", "type": "revenge", "importance": 1.0, "status": "kept"}
  ]
}
"""


class SceneAnalyzer(AgentBase):
    """Agent ②: 拆解情节为场景序列"""

    def __init__(self):
        super().__init__("SceneAnalyzer", Config.LLM_TEMPERATURE_ANALYSIS)

    def analyze(self, novel_text: str, chapters: list[dict]) -> dict:
        """按章节拆解场景"""
        all_scenes = []
        all_subplots = {}

        for ch in chapters:
            prompt = (
                f"第 {ch['number']} 章：{ch['title']}\n\n"
                f"内容：\n{ch['content']}\n\n"
                f"请将本章拆解为场景序列，标注冲突和子情节。"
            )
            raw = self.call(SCENE_ANALYZER_PROMPT, prompt)
            result = self.parse_json_output(raw, self.name)

            for idx, scene in enumerate(result.get("scenes", [])):
                if not scene.get("id", "").startswith("s"):
                    scene["id"] = f"s{ch['number']}_{idx + 1}"
                all_scenes.append(scene)

            for sub in result.get("subplots", []):
                if sub["id"] not in all_subplots:
                    all_subplots[sub["id"]] = sub

        return {
            "scenes": all_scenes,
            "subplots": list(all_subplots.values()),
        }
