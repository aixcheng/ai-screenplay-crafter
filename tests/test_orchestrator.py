"""Pipeline 编排器测试"""
from unittest.mock import patch
from backend.orchestrator import Orchestrator


class TestOrchestrator:
    @patch("backend.utils.text_splitter.split_chapters")
    @patch("backend.agents.character_extractor.CharacterExtractor")
    @patch("backend.agents.scene_analyzer.SceneAnalyzer")
    @patch("backend.agents.arc_tracker.ArcTracker")
    def test_run_phase1_returns_merged_output(
        self, mock_arc, mock_scene, mock_char, mock_split, sample_novel_3ch,
    ):
        mock_split.return_value = [{"number": 1, "title": "Test", "content": "..."}]
        mock_char.return_value.extract.return_value = {"characters": [{"name": "A"}]}
        mock_scene.return_value.analyze.return_value = {
            "scenes": [{"id": "s1_1"}], "subplots": [{"id": "sub_001"}]
        }
        mock_arc.return_value.track.return_value = {
            "arcs": {}, "themes": [], "motifs": [], "internal_monologues": []
        }

        orch = Orchestrator()
        result = orch._run_phase1(sample_novel_3ch)

        assert "characters" in result
        assert "scenes" in result
        assert "subplots" in result
        assert "arcs" in result
        assert "themes" in result
        assert "motifs" in result
        assert "internal_monologues" in result

    @patch("backend.utils.text_splitter.split_chapters")
    @patch("backend.agents.character_extractor.CharacterExtractor")
    def test_run_phase1_preserves_character_data(
        self, mock_char, mock_split, sample_novel_3ch,
    ):
        mock_split.return_value = [{"number": 1, "title": "Test", "content": "..."}]
        mock_char.return_value.extract.return_value = {
            "characters": [
                {"id": "char_001", "name": "张三", "role": "protagonist",
                 "active_goal": "复仇", "aliases": ["三哥"], "traits": ["勇敢"],
                 "goal_established_in": "s1_1", "pov_chapters": [1],
                 "internal_monologue_flag": "moderate", "arc": []}
            ]
        }
        # SceneAnalyzer and ArcTracker need patching too
        with patch("backend.agents.scene_analyzer.SceneAnalyzer") as mock_scene:
            mock_scene.return_value.analyze.return_value = {"scenes": [], "subplots": []}
            with patch("backend.agents.arc_tracker.ArcTracker") as mock_arc:
                mock_arc.return_value.track.return_value = {
                    "arcs": {}, "themes": [], "motifs": [], "internal_monologues": []
                }
                orch = Orchestrator()
                result = orch._run_phase1(sample_novel_3ch)

                assert result["characters"][0]["name"] == "张三"
                assert result["characters"][0]["active_goal"] == "复仇"

    @patch("backend.utils.text_splitter.split_chapters")
    @patch("backend.agents.character_extractor.CharacterExtractor")
    @patch("backend.agents.scene_analyzer.SceneAnalyzer")
    @patch("backend.agents.arc_tracker.ArcTracker")
    def test_run_phase2_generates_yaml(
        self, mock_arc, mock_scene, mock_char, mock_split, sample_novel_3ch,
    ):
        from unittest.mock import patch as local_patch
        mock_split.return_value = [{"number": 1, "title": "Test", "content": "..."}]
        mock_char.return_value.extract.return_value = {"characters": []}
        mock_scene.return_value.analyze.return_value = {"scenes": [], "subplots": []}
        mock_arc.return_value.track.return_value = {
            "arcs": {}, "themes": [], "motifs": [], "internal_monologues": []
        }

        orch = Orchestrator()
        phase1 = orch._run_phase1(sample_novel_3ch)

        with local_patch("backend.agents.screenplay_generator.ScreenplayGenerator") as mock_gen:
            mock_gen.return_value.generate.return_value = "play:\n  title: Test\n"
            with local_patch("backend.agents.staging_engine.StagingEngine") as mock_stage:
                mock_stage.return_value.inject_staging.return_value = (
                    "play:\n  title: Test\n  acts:\n  - act: 1\n    scenes:\n"
                    "    - id: s1_1\n      staging:\n        layout: test\n"
                )
                result = orch._run_phase2(phase1, "Test")

                assert "screenplay_yaml" in result
                assert "raw_yaml" in result
                assert "staging" in result["screenplay_yaml"]
