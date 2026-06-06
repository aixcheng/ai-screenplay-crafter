"""测试动态分批和跨场景上下文工具"""


class TestBatchBuilder:
    def test_single_scene_fits_in_one_batch(self):
        from backend.utils.batch_builder import build_batches
        scenes = [{"id": "s1_1", "original_text": "短场景", "dramatic_beat": {}}]
        batches = build_batches(scenes, max_chars_per_batch=20000)
        assert len(batches) == 1
        assert len(batches[0]) == 1

    def test_large_scene_gets_own_batch(self):
        from backend.utils.batch_builder import build_batches
        # Use scenes under 4000 chars to avoid truncation; pack enough to exceed batch
        scenes = [
            {"id": f"s1_{i}", "original_text": "x" * 3800, "dramatic_beat": {}}
            for i in range(1, 8)
        ]
        batches = build_batches(scenes, max_chars_per_batch=20000)
        assert len(batches) >= 2
        # original scenes preserved in first batch positions
        assert scenes[0] in batches[0]

    def test_small_scenes_pack_together(self):
        from backend.utils.batch_builder import build_batches
        scenes = [
            {"id": f"s1_{i}", "original_text": "x" * 100, "dramatic_beat": {}}
            for i in range(1, 20)
        ]
        batches = build_batches(scenes, max_chars_per_batch=20000)
        assert len(batches) < 10

    def test_empty_returns_empty(self):
        from backend.utils.batch_builder import build_batches
        assert build_batches([], max_chars_per_batch=20000) == []

    def test_original_text_over_4000_truncated(self):
        from backend.utils.batch_builder import build_batches
        scene = {"id": "s1_1", "original_text": "长" * 5000, "dramatic_beat": {}}
        batches = build_batches([scene], max_chars_per_batch=20000)
        assert len(batches) == 1
        scene_out = batches[0][0]
        assert len(scene_out["original_text"]) <= 4200
        assert "已截断" in scene_out["original_text"]


class TestBatchContext:
    def test_first_batch_context_has_structure(self):
        from backend.utils.batch_context import build_batch_context
        phase1 = {
            "characters": [
                {"id": "char_001", "name": "张三", "role": "protagonist",
                 "active_goal": "复仇", "traits": ["勇敢"], "relationships": []},
            ],
            "arcs": {"char_001": [
                {"chapter": 1, "trigger": None, "before_state": "懦弱", "after_state": "懦弱"},
            ]},
            "themes": [], "motifs": [], "scenes": [],
        }
        batch_scenes = [{"id": "s1_1"}]
        ctx = build_batch_context(batch_scenes, phase1, prev_batch_state=None)
        assert "character_states" in ctx
        assert isinstance(ctx["character_states"], dict)

    def test_context_tracks_arc_progression(self):
        from backend.utils.batch_context import build_batch_context
        phase1 = {
            "characters": [
                {"id": "char_001", "name": "张三", "role": "protagonist",
                 "active_goal": "复仇", "traits": ["勇敢"], "relationships": []},
            ],
            "arcs": {"char_001": [
                {"chapter": 1, "trigger": None, "before_state": "懦弱", "after_state": "懦弱"},
                {"chapter": 2, "trigger": "父亲被杀", "before_state": "懦弱", "after_state": "愤怒觉醒"},
            ]},
            "themes": [], "motifs": [], "scenes": [],
        }
        prev_state = {"completed_arc_events": {"char_001": 1}}
        batch_scenes = [{"id": "s2_1"}]
        ctx = build_batch_context(batch_scenes, phase1, prev_batch_state=prev_state)
        char_state = ctx["character_states"].get("char_001", "")
        assert "愤怒觉醒" in char_state


class TestEstimateSize:
    def test_estimate_returns_positive_int(self):
        from backend.utils.batch_builder import estimate_scene_input_size
        scene = {
            "id": "s1_1", "location": "祠堂", "time": "深夜",
            "summary": "对峙", "characters_present": ["张三"],
            "conflict": {"type": "character_vs_character", "description": "..."},
            "subplot_id": "sub_001", "cinematic_weight": 0.9,
            "original_text": "祠堂场景原文..." * 10,
            "dramatic_beat": {"want": "...", "obstacle": "...", "action": "...", "reaction": "..."},
        }
        size = estimate_scene_input_size(scene)
        assert size > 0
        assert isinstance(size, int)
