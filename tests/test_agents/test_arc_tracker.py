"""Agent ③ 测试：弧光追踪"""
import json
from unittest.mock import patch
from backend.agents.arc_tracker import ArcTracker

MOCK_ARC_JSON = json.dumps({
    "arcs": {
        "char_001": [
            {"chapter": 1, "trigger": None, "before_state": "懦弱逃避", "after_state": "懦弱逃避"},
            {"chapter": 2, "trigger": "李四当面对质", "before_state": "懦弱逃避", "after_state": "愤怒觉醒"},
            {"chapter": 3, "trigger": "小芳的质问", "before_state": "愤怒觉醒", "after_state": "释然放下"},
        ]
    },
    "themes": [
        {"id": "theme_001", "name": "复仇与宽恕", "weight": 0.8,
         "description": "复仇能否带来真正的解脱", "key_scene_ids": ["s1_1", "s2_1", "s3_1"]},
    ],
    "motifs": [
        {"name": "雪", "type": "visual", "occurrences": ["第一章祠堂", "第三章雪夜"]},
        {"name": "家传宝剑", "type": "symbolic", "occurrences": ["第一章供桌", "第三章放下剑"]},
    ],
    "internal_monologues": [
        {"chapter": 1, "character_name": "张三",
         "original_text": "他每晚都来这里...",
         "suggested_externalization": "张三的手指在供桌上反复摩挲同一道裂痕，嘴唇无声翕动"},
    ],
}, ensure_ascii=False)


class TestArcTracker:
    @patch("backend.agents.arc_tracker.ArcTracker.call")
    def test_track_arcs(self, mock_call, sample_novel_3ch):
        mock_call.return_value = MOCK_ARC_JSON
        tracker = ArcTracker()
        result = tracker.track(
            sample_novel_3ch,
            characters=[{"name": "张三", "role": "protagonist", "active_goal": "复仇", "traits": ["懦弱"]}],
            scenes=[{"id": "s1_1", "location": "祠堂", "summary": "祈祷"}],
        )
        assert "char_001" in result["arcs"]
        arcs = result["arcs"]["char_001"]
        assert len(arcs) == 3
        assert arcs[1]["trigger"] == "李四当面对质"
        assert arcs[1]["before_state"] == "懦弱逃避"
        assert arcs[1]["after_state"] == "愤怒觉醒"

    @patch("backend.agents.arc_tracker.ArcTracker.call")
    def test_track_themes(self, mock_call, sample_novel_3ch):
        mock_call.return_value = MOCK_ARC_JSON
        tracker = ArcTracker()
        result = tracker.track(sample_novel_3ch, [], [])
        assert len(result["themes"]) == 1
        assert result["themes"][0]["name"] == "复仇与宽恕"
        assert result["themes"][0]["weight"] == 0.8

    @patch("backend.agents.arc_tracker.ArcTracker.call")
    def test_track_motifs_and_monologues(self, mock_call, sample_novel_3ch):
        mock_call.return_value = MOCK_ARC_JSON
        tracker = ArcTracker()
        result = tracker.track(sample_novel_3ch, [], [])
        assert len(result["motifs"]) == 2
        assert len(result["internal_monologues"]) == 1
        assert len(result["internal_monologues"][0]["suggested_externalization"]) > 0
