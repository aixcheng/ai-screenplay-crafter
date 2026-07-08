"""Agent ①: 人物提取 — 识别所有角色及其属性、关系"""
from backend.agents.base import AgentBase
from backend.config import Config

CHARACTER_EXTRACTOR_PROMPT = """你是一位专业的文学分析 AI。你的任务是从小说文本中提取所有人物信息。

对于每个人物，请提取以下字段：
- id: 唯一标识（用 "char_001", "char_002" 格式）
- name: 人物姓名
- aliases: 别名列表（绰号、化名、尊称等）
- role: 角色类型，必须是 protagonist/antagonist/supporting/cameo 之一
- active_goal: 人物的主动目标（他想达成什么？）
- goal_established_in: 目标首次明确的章节号
- traits: 性格标签列表（3-5 个形容词或短语）
- pov_chapters: 该角色作为叙事视角出现的章节号列表
- internal_monologue_flag: 内心独白密度，heavy/moderate/light/none
- relationships: 与其他角色的关系列表，每条包含:
    - target: 对方角色 ID
    - type: 关系类型（父子/夫妻/师徒/仇敌/朋友/暗恋...）
    - intimacy: 亲密度 1-10（10=生死之交）

输出格式要求：严格的 JSON，结构如下：
{
  "characters": [
    {
      "id": "char_001",
      "name": "张三",
      "aliases": ["三哥"],
      "role": "protagonist",
      "active_goal": "为父报仇",
      "goal_established_in": 1,
      "traits": ["懦弱", "孝顺", "内心敏感"],
      "pov_chapters": [1, 3],
      "internal_monologue_flag": "heavy",
      "relationships": [
        {"target": "char_002", "type": "仇敌", "intimacy": 1},
        {"target": "char_003", "type": "生死兄弟", "intimacy": 9}
      ]
    }
  ]
}
"""


class CharacterExtractor(AgentBase):
    """Agent ①: 从小说中提取人物档案和关系网络"""

    def __init__(self):
        super().__init__("CharacterExtractor", Config.LLM_TEMPERATURE_ANALYSIS)

    def extract(self, novel_text: str) -> dict:
        """从小说文本中提取所有人物信息"""
        chunks = self._chunk_text(novel_text, chunk_size=8000)

        all_characters = {}
        for i, chunk in enumerate(chunks):
            if i == 0:
                system_prompt = CHARACTER_EXTRACTOR_PROMPT
            else:
                # 后续 chunk 用精简 prompt，省 ~900 tokens/chunk
                system_prompt = (
                    "继续提取人物。输出 JSON: {\"characters\": [{"
                    "\"id\":\"char_NNN\",\"name\":\"\",\"aliases\":[],"
                    "\"role\":\"protagonist|antagonist|supporting|cameo\","
                    "\"active_goal\":\"\",\"goal_established_in\":0,"
                    "\"traits\":[],\"pov_chapters\":[],"
                    "\"internal_monologue_flag\":\"heavy|moderate|light|none\","
                    "\"relationships\":[{\"target\":\"\",\"type\":\"\",\"intimacy\":0}]}]}"
                )
            chunk_prompt = f"第 {i+1}/{len(chunks)} 段：\n\n{chunk}"
            raw = self.call(system_prompt, chunk_prompt)
            result = self.parse_json_output(raw, self.name)

            for char in result.get("characters", []):
                key = char["id"]
                if key in all_characters:
                    existing = all_characters[key]
                    existing["aliases"] = list(set(
                        existing["aliases"] + char.get("aliases", [])
                    ))
                    existing["traits"] = list(set(
                        existing["traits"] + char.get("traits", [])
                    ))
                    existing["pov_chapters"] = list(set(
                        existing["pov_chapters"] + char.get("pov_chapters", [])
                    ))
                    existing_rels = {
                        (r["target"], r["type"])
                        for r in existing.get("relationships", [])
                    }
                    for rel in char.get("relationships", []):
                        if (rel["target"], rel["type"]) not in existing_rels:
                            existing.setdefault("relationships", []).append(rel)
                            existing_rels.add((rel["target"], rel["type"]))
                else:
                    all_characters[key] = char

        return {"characters": list(all_characters.values())}
