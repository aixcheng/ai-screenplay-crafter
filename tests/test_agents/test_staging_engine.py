"""Agent ⑤ 测试：空间调度"""
from unittest.mock import patch
from backend.agents.staging_engine import StagingEngine


STAGED_YAML = """play:
  title: Test
  author: AI
  adapted_from:
    novel: Test
    chapters:
    - 1
  metadata:
    total_scenes: 1
    total_characters: 1
    generated_at: '2026-01-01'
    kg_version: v1.0
  themes: []
  characters: []
  subplots: []
  acts:
  - act: 1
    title: Act 1
    scenes:
    - id: s1_1
      location: 祠堂
      time: 深夜
      conflict:
        type: character_vs_character
        description: 对峙
        stakes: 生死
      themes: []
      subplot: ''
      cinematic_weight: 0.9
      staging:
        layout: 祠堂正厅，供桌居中，两侧烛台
        positions:
        - char: char_001
          at: 窗边左侧
          facing: char_002
          posture: 站立双手撑窗台
          level: mid
        - char: char_002
          at: 门口中央
          facing: char_001
          posture: 斜靠门框
          level: high
        props:
        - name: 家传宝剑
          at: 供桌上
          significance: weapon
        continuity:
          previous_scene: null
          carry_over: null
      dialogues: []
      transitions: ''
"""


class TestStagingEngine:
    @patch("backend.agents.staging_engine.StagingEngine.call")
    def test_inject_staging_success(self, mock_call):
        mock_call.return_value = STAGED_YAML

        engine = StagingEngine()
        input_yaml = "play:\n  title: Test\n  acts:\n  - act: 1\n    scenes:\n    - id: s1_1\n"
        result = engine.inject_staging(input_yaml)

        assert "staging:" in result
        assert "layout:" in result
        assert "positions:" in result
        assert "char_001" in result
        assert "char_002" in result

    @patch("backend.agents.staging_engine.StagingEngine.call")
    def test_inject_staging_cleans_markdown(self, mock_call):
        """验证 markdown 包裹被清理"""
        mock_call.return_value = "```yaml\n" + STAGED_YAML + "\n```"

        engine = StagingEngine()
        result = engine.inject_staging("input yaml...")

        assert "staging:" in result
        assert not result.startswith("```")

    @patch("backend.agents.staging_engine.StagingEngine.call")
    def test_raises_when_no_staging(self, mock_call):
        """LLM 输出缺少 staging 字段时应抛出异常"""
        mock_call.return_value = """play:
  title: Test
  acts:
  - act: 1
    scenes:
    - id: s1_1
      conflict:
        type: character_vs_character
        description: test
        stakes: test
"""

        import pytest
        engine = StagingEngine()
        with pytest.raises(ValueError, match="缺少 staging 字段"):
            engine.inject_staging("input")
