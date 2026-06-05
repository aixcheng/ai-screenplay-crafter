"""Agent ④ 测试：剧本生成"""
from unittest.mock import patch
from backend.agents.screenplay_generator import ScreenplayGenerator, _safe_json_dumps


VALID_SCREENPLAY_YAML = """play:
  title: 测试剧本
  author: "原作: 测试小说 / 剧本改编: AI"
  adapted_from:
    novel: 测试小说
    chapters:
    - 1
  metadata:
    total_scenes: 1
    total_characters: 1
    generated_at: '2026-06-05T00:00:00'
    kg_version: v1.0
  themes:
  - id: theme_001
    name: 复仇
    weight: 0.8
    description: 复仇主题
  characters:
  - id: char_001
    name: 张三
    aliases:
    - 三哥
    role: protagonist
    active_goal: 复仇
    goal_established_in: s1_1
    traits:
    - 勇敢
    pov_chapters:
    - 1
    internal_monologue_flag: moderate
    arc:
    - chapter: 1
      state: 觉醒
      trigger: null
  subplots:
  - id: sub_001
    name: 复仇主线
    type: revenge
    importance: 1.0
    status: kept
  acts:
  - act: 1
    title: 第一幕
    scenes:
    - id: s1_1
      location: 祠堂
      time: 深夜
      conflict:
        type: character_vs_character
        description: 对峙
        stakes: 生死
      themes:
      - theme_001
      subplot: sub_001
      cinematic_weight: 0.9
      internal_monologue_source:
        character: char_001
        original_text: 他每晚都来这里
        externalization: 张三的手指在供桌上反复摩挲同一道裂痕
      dialogues:
      - char: char_001
        line: 你来了
        emotion: 冷静
        action: 转身
        to: char_002
        mode: on_screen
      transitions: ''
"""


class TestScreenplayGenerator:
    @patch("backend.agents.screenplay_generator.ScreenplayGenerator.call")
    def test_generate_valid_yaml(self, mock_call):
        mock_call.return_value = VALID_SCREENPLAY_YAML

        gen = ScreenplayGenerator()
        phase1 = {
            "characters": [{"id": "char_001", "name": "张三", "role": "protagonist",
                            "active_goal": "复仇", "aliases": ["三哥"], "traits": ["勇敢"],
                            "goal_established_in": "s1_1", "pov_chapters": [1],
                            "internal_monologue_flag": "moderate", "arc": []}],
            "scenes": [],
            "subplots": [],
            "arcs": {},
            "themes": [],
            "motifs": [],
            "internal_monologues": [],
        }

        result = gen.generate(phase1, "测试小说")
        assert "play:" in result
        assert "- id: char_001" in result
        assert "externalization" in result

    @patch("backend.agents.screenplay_generator.ScreenplayGenerator.call")
    def test_generate_cleans_markdown_wrapper(self, mock_call):
        """LLM 输出被 ```yaml 包裹时应自动清理"""
        mock_call.return_value = "```yaml\nplay:\n  title: Test\n  author: AI\n```"
        gen = ScreenplayGenerator()
        result = gen.generate({"characters": [], "scenes": [], "subplots": [],
                                "arcs": {}, "themes": [], "motifs": [],
                                "internal_monologues": []})
        assert result == "play:\n  title: Test\n  author: AI"

    @patch("backend.agents.screenplay_generator.ScreenplayGenerator.call")
    def test_generate_raises_on_invalid_yaml(self, mock_call):
        # This triggers a YAML scanner error because the colon at line start
        # after a mapping creates an ambiguous indent context
        mock_call.return_value = "play:\n\tindented with tab"
        gen = ScreenplayGenerator()
        import pytest
        with pytest.raises(ValueError, match="YAML 解析失败"):
            gen.generate({"characters": [], "scenes": [], "subplots": [],
                          "arcs": {}, "themes": [], "motifs": [],
                          "internal_monologues": []})

    def test_safe_json_dumps_truncates(self):
        long_str = "A" * 1000
        result = _safe_json_dumps({"key": long_str})
        assert "[truncated]" in result
        assert len(result) < 2000
