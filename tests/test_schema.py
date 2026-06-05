"""测试 screenplay_schema 类型定义可正确导入和实例化"""
import pytest
from backend.schema.screenplay_schema import (
    PlayDict, CharacterDict, SceneDict, ArcStepDict,
    StagingDict, StagingPositionDict, DialogueDict,
    ConflictDict, ThemeDict, SubplotDict,
)


class TestCharacterDict:
    def test_minimal_character(self):
        char: CharacterDict = {
            "id": "char_001",
            "name": "张三",
            "aliases": ["三哥"],
            "role": "protagonist",
            "active_goal": "复仇",
            "goal_established_in": "s1_3",
            "traits": ["勇敢"],
            "pov_chapters": [1, 2],
            "internal_monologue_flag": "moderate",
            "arc": [
                {"chapter": 1, "state": "懦弱", "trigger": None},
                {"chapter": 2, "state": "觉醒", "trigger": "父亲被杀"},
            ],
        }
        assert char["role"] == "protagonist"
        assert len(char["arc"]) == 2
        assert char["arc"][0]["trigger"] is None

    def test_character_without_aliases(self):
        char: CharacterDict = {
            "id": "char_002",
            "name": "李四",
            "aliases": [],
            "role": "antagonist",
            "active_goal": "吞并产业",
            "goal_established_in": "s1_1",
            "traits": ["冷酷"],
            "pov_chapters": [],
            "internal_monologue_flag": "none",
            "arc": [],
        }
        assert char["internal_monologue_flag"] == "none"


class TestSceneDict:
    def test_scene_with_full_staging(self):
        scene: SceneDict = {
            "id": "s1_1",
            "location": "祠堂",
            "time": "深夜",
            "conflict": {
                "type": "character_vs_character",
                "description": "对峙",
                "stakes": "生死",
            },
            "themes": ["theme_001"],
            "subplot": "sub_001",
            "cinematic_weight": 0.9,
            "staging": {
                "layout": "祠堂大厅",
                "positions": [{
                    "char": "char_001",
                    "at": "窗边",
                    "facing": "char_002",
                    "posture": "站立",
                    "level": "mid",
                }],
                "props": [{"name": "剑", "at": "供桌", "significance": "weapon"}],
                "continuity": {"previous_scene": None, "carry_over": None},
            },
            "dialogues": [{
                "char": "char_001",
                "line": "你来了",
                "emotion": "冷静",
                "action": "转身",
                "to": "char_002",
                "mode": "on_screen",
            }],
            "transitions": "切至",
        }
        assert scene["cinematic_weight"] == 0.9
        assert scene["dialogues"][0]["mode"] == "on_screen"

    def test_scene_without_optional_staging(self):
        """staging 和 internal_monologue_source 是 NotRequired"""
        scene: SceneDict = {
            "id": "s2_1",
            "location": "巷子",
            "time": "凌晨",
            "conflict": {"type": "character_vs_self", "description": "内心挣扎", "stakes": "道德选择"},
            "themes": [],
            "subplot": "sub_001",
            "cinematic_weight": 0.3,
            "dialogues": [],
            "transitions": "",
        }
        assert scene["location"] == "巷子"

    def test_scene_with_monologue_source(self):
        scene: SceneDict = {
            "id": "s3_1",
            "location": "雪地",
            "time": "黄昏",
            "conflict": {"type": "character_vs_self", "description": "抉择", "stakes": "生命"},
            "themes": ["theme_001"],
            "subplot": "sub_001",
            "cinematic_weight": 0.7,
            "internal_monologue_source": {
                "character": "char_001",
                "original_text": "他每晚都来这里...",
                "externalization": "手指在供桌上反复摩挲同一道裂痕",
            },
            "dialogues": [],
            "transitions": "淡出",
        }
        assert scene["internal_monologue_source"]["externalization"] is not None


class TestPlayDict:
    def test_minimal_play(self):
        play: PlayDict = {
            "title": "测试剧本",
            "author": "AI",
            "adapted_from": {"novel": "测试小说", "chapters": [1, 2, 3]},
            "metadata": {
                "total_scenes": 1,
                "total_characters": 1,
                "generated_at": "2026-06-05T00:00:00",
                "kg_version": "v1.0",
            },
            "themes": [{"id": "t1", "name": "复仇", "weight": 0.8, "description": "复仇主题"}],
            "characters": [],
            "subplots": [],
            "acts": [],
        }
        assert play["title"] == "测试剧本"
        assert play["metadata"]["total_scenes"] == 1


class TestEnums:
    def test_conflict_type_values(self):
        from backend.schema.screenplay_schema import ConflictType
        valid_types = [
            "character_vs_character", "character_vs_self",
            "character_vs_society", "character_vs_nature",
            "character_vs_technology", "character_vs_fate",
        ]
        for t in valid_types:
            assert t in ConflictType.__args__

    def test_dialogue_mode_values(self):
        from backend.schema.screenplay_schema import DialogueMode
        assert "on_screen" in DialogueMode.__args__
        assert "voice_over" in DialogueMode.__args__
        assert "off_screen" in DialogueMode.__args__
