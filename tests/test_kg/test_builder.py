"""知识图谱构建和查询测试"""
import pytest
from unittest.mock import patch, MagicMock
from backend.kg.builder import KnowledgeGraphBuilder
from backend.kg.queries import KGQueries


@pytest.fixture
def sample_phase1_output():
    return {
        "characters": [
            {"id": "char_001", "name": "张三", "aliases": ["三哥"], "role": "protagonist",
             "active_goal": "复仇", "traits": ["勇敢"], "pov_chapters": [1, 3],
             "relationships": [{"target": "char_002", "type": "仇敌", "intimacy": 1}]},
            {"id": "char_002", "name": "李四", "aliases": [], "role": "antagonist",
             "active_goal": "复仇", "traits": ["冷酷"], "pov_chapters": [],
             "relationships": [{"target": "char_001", "type": "仇敌", "intimacy": 1}]},
        ],
        "scenes": [
            {"id": "s1_1", "location": "祠堂", "time": "深夜",
             "conflict": {"type": "character_vs_character", "stakes": "生死"},
             "cinematic_weight": 0.9, "subplot_id": "sub_001",
             "characters_present": ["张三", "李四"]},
        ],
        "subplots": [
            {"id": "sub_001", "name": "复仇主线", "type": "revenge", "importance": 1.0, "status": "kept"},
        ],
        "arcs": {
            "char_001": [
                {"chapter": 1, "trigger": None, "before_state": "懦弱", "after_state": "懦弱"},
                {"chapter": 2, "trigger": "父亲被杀", "before_state": "懦弱", "after_state": "愤怒"},
            ]
        },
        "themes": [
            {"id": "theme_001", "name": "复仇与宽恕", "weight": 0.8, "description": "...",
             "key_scene_ids": ["s1_1"]},
        ],
        "motifs": [
            {"name": "家传宝剑", "type": "symbolic", "occurrences": ["第一章供桌"]},
        ],
    }


class TestKGBuilder:
    @patch("backend.kg.builder.GraphDatabase.driver")
    def test_build_creates_nodes(self, mock_driver, sample_phase1_output):
        mock_session = MagicMock()
        mock_driver.return_value.session.return_value.__enter__.return_value = mock_session

        builder = KnowledgeGraphBuilder()
        builder.driver = mock_driver.return_value
        builder.build(sample_phase1_output)

        # At minimum: Person*2 + Scene + Location + ArcEvent*2 + Theme + Subplot + Motif = 9+ runs
        assert mock_session.run.call_count >= 8


class TestKGQueries:
    @patch("backend.kg.queries.GraphDatabase.driver")
    def test_run_all_checks_has_6_queries(self, mock_driver):
        mock_session = MagicMock()
        mock_session.run.return_value = []
        mock_driver.return_value.session.return_value.__enter__.return_value = mock_session

        queries = KGQueries()
        queries.driver = mock_driver.return_value
        result = queries.run_all_checks()

        assert len(result) == 6
        assert "position_relationship" in result
        assert "arc_coverage" in result
        assert "theme_coverage" in result
        assert "chekhovs_gun" in result
        assert "arc_gap" in result
        assert "dialogue_character_consistency" in result
