"""Agent ④ 测试：分批剧本生成"""
import json
import pytest
from unittest.mock import patch, MagicMock
from backend.agents.screenplay_generator import ScreenplayGenerator


MOCK_BATCH_YAML = """
scenes:
  - id: "s1_1"
    location: "张家祠堂。烛光昏暗，祖先牌位在阴影中若隐若现。"
    time: "深夜。大雪落在瓦片上，簌簌有声。"
    atmosphere: "压抑、肃杀"
    timeline:
      - {type: action, description: "张三跪在灵位前"}
      - {type: dialogue, char: "char_001", line: "父亲，我该怎么做？", emotion: "迷茫", action: "跪在灵位前", to: "", mode: on_screen}
      - {type: action, description: "门外传来脚步声"}
      - {type: dialogue, char: "char_003", line: "三哥，李四的人到镇上了。", emotion: "急切", action: "推门而入", to: "char_001", mode: on_screen}
      - {type: dialogue, char: "char_001", line: "我知道了。", emotion: "沉静", action: "起身，掩去脆弱", to: "char_003", mode: on_screen}
      - {type: transition, description: "从昏暗祠堂到明亮雪地，张三做出了决定"}
"""


class TestScreenplayGeneratorBatch:
    @patch("backend.agents.screenplay_generator.ScreenplayGenerator.call")
    def test_generate_batch_produces_scenes(self, mock_call):
        """分批生成应输出场景列表"""
        mock_call.return_value = MOCK_BATCH_YAML

        batch_scenes = [
            {
                "id": "s1_1", "location": "祠堂", "time": "深夜",
                "characters_present": ["张三", "王五"],
                "conflict": {"type": "character_vs_character", "description": "对峙", "stakes": "生死"},
                "original_text": "张三站在祠堂中央...",
                "dramatic_beat": {"want": "获得勇气", "obstacle": "懦弱", "action": "祈祷", "reaction": "掩去脆弱"},
            },
        ]
        phase1 = {
            "characters": [
                {"id": "char_001", "name": "张三", "role": "protagonist",
                 "active_goal": "复仇", "traits": ["勇敢"], "relationships": []},
                {"id": "char_003", "name": "王五", "role": "supporting",
                 "active_goal": "保护张三", "traits": ["忠诚"], "relationships": []},
            ],
            "arcs": {}, "themes": [], "motifs": [], "scenes": [],
        }

        generator = ScreenplayGenerator()
        result = generator.generate_batch(batch_scenes, phase1)

        assert "scenes" in result
        assert len(result["scenes"]) > 0
        assert "timeline" in result["scenes"][0]
        assert len(result["scenes"][0]["timeline"]) > 0

    @patch("backend.agents.screenplay_generator.ScreenplayGenerator.call")
    def test_generate_batch_has_atmosphere(self, mock_call):
        """输出应包含画面感的 atmosphere 字段"""
        mock_call.return_value = MOCK_BATCH_YAML

        generator = ScreenplayGenerator()
        result = generator.generate_batch(
            [{"id": "s1_1", "original_text": "...", "dramatic_beat": {},
              "location": "祠堂", "time": "深夜", "characters_present": ["张三"],
              "conflict": {"description": "", "stakes": ""}}],
            {"characters": [], "arcs": {}, "themes": [], "motifs": [], "scenes": []},
        )

        scene = result["scenes"][0]
        assert "atmosphere" in scene
        assert len(scene["atmosphere"]) > 0

    @patch("backend.agents.screenplay_generator.ScreenplayGenerator.call")
    def test_user_edits_passed_as_reference(self, mock_call):
        """用户编辑应作为参考传入 prompt"""
        mock_call.return_value = MOCK_BATCH_YAML

        batch_scenes = [
            {"id": "s1_1", "original_text": "原文", "dramatic_beat": {},
             "location": "祠堂", "time": "深夜", "characters_present": ["张三"],
             "conflict": {"description": "", "stakes": ""}},
        ]
        phase1 = {"characters": [], "arcs": {}, "themes": [], "motifs": [], "scenes": []}
        user_edits = {"s1_1": {"dialogues": [{"line": "用户修改的台词"}]}}

        generator = ScreenplayGenerator()
        generator.generate_batch(batch_scenes, phase1, user_edits=user_edits)

        call_args = mock_call.call_args[0]
        assert "用户编辑参考" in call_args[1]

    def test_old_generate_raises_not_implemented(self):
        """旧版 generate() 应抛出 NotImplementedError"""
        generator = ScreenplayGenerator()
        with pytest.raises(NotImplementedError):
            generator.generate({"characters": [], "scenes": []}, "test")
