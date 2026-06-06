"""Orchestrator 集成测试"""
import sys
import pytest
from unittest.mock import patch, MagicMock

# ── 预置 mock 模块，使 screenplay_generator / staging_engine 可被 import ──
# PR1+2+3 模块（batch_builder, batch_context）尚未合并到 master，
# 因此对应 Agent 模块在导入时会失败。此处将依赖模块注入 sys.modules，
# 使 @patch 能够解析模块路径。
_mock_batch_context = MagicMock()
_mock_batch_context.build_batch_context = MagicMock(return_value={})
sys.modules["backend.utils.batch_context"] = _mock_batch_context
sys.modules["backend.utils.batch_builder"] = MagicMock()

from backend.orchestrator import Orchestrator


MOCK_PHASE1 = {
    "characters": [
        {"id": "char_001", "name": "张三", "role": "protagonist",
         "active_goal": "复仇", "traits": ["勇敢"], "relationships": []},
    ],
    "scenes": [
        {"id": "s1_1", "location": "祠堂", "time": "深夜",
         "characters_present": ["张三"],
         "conflict": {"type": "character_vs_self", "description": "挣扎", "stakes": "生死"},
         "original_text": "张三站在祠堂中央...",
         "dramatic_beat": {"want": "勇气", "obstacle": "懦弱", "action": "祈祷", "reaction": ""}},
    ],
    "subplots": [],
    "arcs": {},
    "themes": [],
    "motifs": [],
    "internal_monologues": [],
}

MOCK_BATCH_RESULT = {
    "scenes": [
        {"id": "s1_1", "location": "祠堂", "time": "深夜",
         "atmosphere": "压抑", "dialogues": [], "actions": [], "transition": ""},
    ]
}


class TestOrchestrator:
    @patch("backend.agents.character_extractor.CharacterExtractor")
    @patch("backend.agents.scene_analyzer.SceneAnalyzer")
    @patch("backend.agents.arc_tracker.ArcTracker")
    @patch("backend.utils.text_splitter.split_chapters")
    def test_run_phase1_returns_merged_output(self, mock_split, mock_arc, mock_scene, mock_char):
        mock_split.return_value = [{"number": 1, "title": "测试章", "content": "内容..."}]
        mock_char.return_value.extract.return_value = {"characters": []}
        mock_scene.return_value.analyze.return_value = {"scenes": [], "subplots": []}
        mock_arc.return_value.track.return_value = {"arcs": {}, "themes": [], "motifs": [], "internal_monologues": []}

        orch = Orchestrator()
        result = orch._run_phase1("测试小说")
        assert "characters" in result
        assert "scenes" in result
        assert "arcs" in result

    @patch("backend.agents.screenplay_generator.ScreenplayGenerator")
    def test_run_batch_calls_generator(self, mock_gen_class):
        mock_gen = MagicMock()
        mock_gen.generate_batch.return_value = MOCK_BATCH_RESULT
        mock_gen_class.return_value = mock_gen

        orch = Orchestrator()
        result = orch._run_batch(MOCK_PHASE1["scenes"], MOCK_PHASE1, prev_batch_state=None)
        assert "scenes" in result
        mock_gen.generate_batch.assert_called_once()

    @patch("backend.agents.staging_engine.StagingEngine")
    def test_assemble_screenplay_merges_batches(self, mock_staging):
        mock_staging.return_value.inject_staging.return_value = "staged yaml"

        orch = Orchestrator()
        yaml_str = orch._assemble_screenplay([MOCK_BATCH_RESULT], MOCK_PHASE1)
        assert "play:" in yaml_str
        assert "acts:" in yaml_str
