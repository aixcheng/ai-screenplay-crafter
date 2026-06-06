"""密度校验器测试"""
from backend.utils.density_checker import check_scene_density, check_batch_density


class TestDensityChecker:
    def test_heavy_scene_with_enough_content_passes(self):
        scene = {
            "id": "s1_1", "cinematic_weight": 0.9,
            "dialogues": [
                {"char": "char_001", "line": "你来了", "to": "char_002"},
                {"char": "char_002", "line": "我来了", "to": "char_001"},
                {"char": "char_001", "line": "你不该来", "to": "char_002"},
                {"char": "char_002", "line": "可我已经来了", "to": "char_001"},
                {"char": "char_001", "line": "那就留下吧", "to": "char_002"},
                {"char": "char_002", "line": "正有此意", "to": "char_001"},
            ],
            "actions": ["张三拔剑", "李四后退一步"],
            "transitions": [],
            "dramatic_beat": {"want": "复仇", "obstacle": "对手太强"},
        }
        r = check_scene_density(scene)
        assert r["score"] >= 7
        assert len(r["issues"]) == 0

    def test_sparse_scene_flags_issues(self):
        scene = {
            "id": "s2_1", "cinematic_weight": 0.8,
            "dialogues": [
                {"char": "char_001", "line": "嗯", "to": ""},
            ],
            "actions": [],
            "transitions": [],
            "dramatic_beat": {},
        }
        r = check_scene_density(scene)
        assert r["score"] < 7  # 重场戏1条对话+无冲突 → 扣分
        assert len(r["issues"]) >= 1

    def test_monologue_detected(self):
        scene = {
            "id": "s3_1", "cinematic_weight": 0.6,
            "dialogues": [
                {"char": "char_001", "line": "自言自语1", "to": "char_001"},
                {"char": "char_001", "line": "自言自语2", "to": "char_001"},
            ],
            "actions": [],
            "transitions": [],
            "dramatic_beat": {},
        }
        r = check_scene_density(scene)
        assert r["score"] < 7  # 独角戏 → 扣分
        issues = [i["type"] for i in r["issues"]]
        assert "monologue_scene" in issues

    def test_transitional_scene_lower_bar(self):
        scene = {
            "id": "s4_1", "cinematic_weight": 0.2,
            "dialogues": [],
            "actions": ["张三走过长廊"],
            "transitions": [],
            "dramatic_beat": {},
        }
        r = check_scene_density(scene)
        assert r["score"] >= 5  # 过场戏标准低

    def test_batch_density_aggregates(self):
        scenes = [
            {"id": "s1_1", "cinematic_weight": 0.9,
             "dialogues": [
                 {"char": "a", "line": "x", "to": "b"}, {"char": "b", "line": "y", "to": "a"},
                 {"char": "a", "line": "z", "to": "b"}, {"char": "b", "line": "w", "to": "a"},
                 {"char": "a", "line": "v", "to": "b"}, {"char": "b", "line": "u", "to": "a"},
             ], "actions": ["x"], "transitions": [],
             "dramatic_beat": {"want": "x", "obstacle": "y"}},
            {"id": "s1_2", "cinematic_weight": 0.1,
             "dialogues": [], "actions": ["切"], "transitions": [],
             "dramatic_beat": {}},
        ]
        r = check_batch_density(scenes)
        assert "average_score" in r
        assert "pass" in r
