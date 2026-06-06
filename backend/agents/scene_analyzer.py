"""Agent ②: 情节拆解 — 场景边界检测 + 冲突标注 + 子情节归属"""
from backend.agents.base import AgentBase
from backend.config import Config

SCENE_ANALYZER_PROMPT = """你是一位专业的剧本分析师。将小说文本拆解为场景序列。

每个场景标注：
- id: "s{章号}_{序号}"
- location: 地点
- time: 时间+氛围
- summary: 核心戏剧冲突（角色想要什么？遇到什么障碍？）
- characters_present: 出场人物名列表
- conflict: {type, description, stakes}
- subplot_id: 子情节ID
- cinematic_weight: 0.1-1.0 视觉冲击力
- **spoken_lines**: 原文中角色实际说出的话 [{speaker: "名字", line: "原话"}, ...]，无对话则 []
- **narration_to_adapt**: 需要被改编为对话的叙述 [{description: "简述", suggested_speakers: ["角色A", "角色B"]}]
- **original_text**: 该场景对应的完整小说原文段落（按自然场景边界摘取，不设字数上限，保留所有对话和叙述细节）
- **dramatic_beat**: 该场景的戏剧节拍分析 {want: "角色想要什么", obstacle: "遇到什么障碍", action: "为此做了什么", reaction: "对方/环境如何反应"}
- **scene_arc**: 场景内冲突弧线 {opening_tension: "开场紧张度描述", escalation: "冲突如何升级", climax: "顶点时刻", release: "如何收束"}

  重场戏(cinematic_weight≥0.7)必须4个节拍齐全；发展戏可合并climax+release；过场戏可省略
- **implicit_dialogue_opportunities**: 原文中一句话带过但暗含对话空间的互动，每项含 {moment: "原文简述", who: ["角色A", "角色B"], what_could_be_said: "可能展开的对话方向", why_not_explicit: "原文为何省略（如：通过叙述转述了）"}

  例如: "大姑夫说我是扫把星"→原文用叙述转述，但实际对话场景中有寒暄/借钱/争执/塞钱的完整互动链

子情节注册：
- id: "sub_001"
- name, type, importance(0-1), status:"kept"

输出严格 JSON：{"scenes": [...], "subplots": [...]}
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

            # 兼容多种输出格式
            if isinstance(result, list):
                result = {"scenes": result, "subplots": []}

            scenes_list = result.get("scenes", [])
            if not isinstance(scenes_list, list):
                scenes_list = []

            for idx, scene in enumerate(scenes_list):
                if not isinstance(scene, dict):
                    continue
                if not scene.get("id", "").startswith("s"):
                    scene["id"] = f"s{ch['number']}_{idx + 1}"
                all_scenes.append(scene)

            subplots_list = result.get("subplots", [])
            if isinstance(subplots_list, list):
                for sub in subplots_list:
                    if isinstance(sub, dict) and sub.get("id") not in all_subplots:
                        all_subplots[sub["id"]] = sub

        return {
            "scenes": all_scenes,
            "subplots": list(all_subplots.values()),
        }
