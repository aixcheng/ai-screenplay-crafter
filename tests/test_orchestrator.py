"""Orchestrator 集成测试"""
import pytest
from unittest.mock import patch, MagicMock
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
        {"id": "s1_2", "location": "门外", "time": "深夜",
         "characters_present": ["张三"],
         "conflict": {"type": "character_vs_self", "description": "决定", "stakes": ""},
         "original_text": "张三推开门...",
         "dramatic_beat": {"want": "决断", "obstacle": "", "action": "推门", "reaction": ""}},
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
         "atmosphere": "压抑", "dialogues": [], "actions": [], "transitions": [], "transition": ""},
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

    @patch("backend.agents.screenplay_generator.ScreenplayGenerator")
    def test_continue_after_confirm_generates_next_batch(self, mock_gen_class):
        """continue_after_confirm 应自动生成下一批"""
        mock_gen = MagicMock()
        mock_gen.generate_batch.return_value = MOCK_BATCH_RESULT
        mock_gen_class.return_value = mock_gen

        orch = Orchestrator()
        # 模拟：已生成第一批，用户确认后应生成第二批
        # 手动准备 batch_data 状态
        from backend.models.task import init_db, create_task, save_batch_data, save_phase_output, update_status
        init_db()
        task = create_task("测试", 2)
        update_status(task["id"], "PHASE1_DONE")
        save_phase_output(task["id"], "phase1", MOCK_PHASE1)

        batch_data = {
            "batches": [["s1_1"], ["s1_2"]],
            "current_batch": 1,
            "total_batches": 2,
            "batch_results": [MOCK_BATCH_RESULT, None],
            "batch_statuses": ["awaiting_review", "pending"],
            "prev_batch_state": {"completed_arc_events": {}},
        }
        save_batch_data(task["id"], batch_data)

        result = orch.continue_after_confirm(task["id"])
        assert result["status"] in ("batch_generated", "completed")
        assert result.get("batch_num") == 2 or result["status"] == "completed"

    @patch("backend.agents.screenplay_generator.ScreenplayGenerator")
    def test_regenerate_batch_does_not_advance(self, mock_gen_class):
        """regenerate_batch 只重新生成本批，不推进"""
        mock_gen = MagicMock()
        mock_gen.generate_batch.return_value = MOCK_BATCH_RESULT
        mock_gen_class.return_value = mock_gen

        orch = Orchestrator()
        from backend.models.task import init_db, create_task, save_batch_data, save_phase_output, update_status
        init_db()
        task = create_task("测试", 2)
        update_status(task["id"], "PHASE1_DONE")
        save_phase_output(task["id"], "phase1", MOCK_PHASE1)

        batch_data = {
            "batches": [["s1_1"], ["s1_2"]],
            "current_batch": 1,
            "total_batches": 2,
            "batch_results": [MOCK_BATCH_RESULT, None],
            "batch_statuses": ["awaiting_review", "pending"],
            "prev_batch_state": {"completed_arc_events": {}},
        }
        save_batch_data(task["id"], batch_data)

        result = orch.regenerate_batch(task["id"], 1)
        assert result["status"] == "regenerated"
        assert "scenes" in result
        # 验证没有推进：current_batch 仍然是 1
        from backend.models.task import get_task
        task_after = get_task(task["id"])
        assert task_after["batch_data"]["current_batch"] == 1
