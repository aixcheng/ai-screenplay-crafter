"""Agent ② 测试：情节拆解"""
import json
from unittest.mock import patch
from backend.agents.scene_analyzer import SceneAnalyzer

MOCK_SCENE_JSON = json.dumps({
    "scenes": [
        {
            "id": "s1_1", "location": "张家祠堂", "time": "深夜",
            "summary": "张三祈祷，王五报信",
            "characters_present": ["张三", "王五"],
            "conflict": {"type": "character_vs_character", "description": "李四逼近", "stakes": "家族存亡"},
            "subplot_id": "sub_001", "cinematic_weight": 0.85,
            "key_dialogues": ["'三哥，李四的人已经到镇上了。'"],
            "original_text": "张三站在祠堂中央，面对着祖先的牌位。他的手微微颤抖。\n门外传来脚步声。是王五，张三从小一起长大的兄弟。",
            "dramatic_beat": {
                "want": "张三想从父亲灵位前获得勇气",
                "obstacle": "内心的懦弱与仇恨正在撕裂他",
                "action": "跪在灵位前低声祈祷",
                "reaction": "听到王五脚步声，迅速掩去脆弱"
            },
        },
        {
            "id": "s1_2", "location": "祠堂门外", "time": "深夜",
            "summary": "张三做出决定",
            "characters_present": ["张三"],
            "conflict": {"type": "character_vs_self", "description": "张三内心挣扎", "stakes": "复仇还是逃避"},
            "subplot_id": "sub_001", "cinematic_weight": 0.5,
            "key_dialogues": [],
            "original_text": "外面的风更大了。张三深吸一口气，握紧了拳头。",
            "dramatic_beat": {
                "want": "张三想做出正确的选择",
                "obstacle": "命运的重压让他喘不过气",
                "action": "他闭上眼，回想父亲临终前的话",
                "reaction": "睁开眼时，眼神已变得坚定"
            },
        },
    ],
    "subplots": [
        {"id": "sub_001", "name": "复仇主线", "type": "revenge", "importance": 1.0, "status": "kept"},
    ],
}, ensure_ascii=False)


class TestSceneAnalyzer:
    @patch("backend.agents.scene_analyzer.SceneAnalyzer.call")
    def test_analyze_scenes(self, mock_call, sample_novel_3ch):
        mock_call.return_value = MOCK_SCENE_JSON

        chapters = [{"number": 1, "title": "祠堂对峙", "content": "第一章内容..."}]
        analyzer = SceneAnalyzer()
        result = analyzer.analyze(sample_novel_3ch, chapters)

        assert len(result["scenes"]) == 2
        assert result["scenes"][0]["conflict"]["type"] == "character_vs_character"
        assert result["scenes"][1]["conflict"]["type"] == "character_vs_self"
        assert len(result["subplots"]) == 1
        assert result["subplots"][0]["importance"] == 1.0
        assert result["subplots"][0]["type"] == "revenge"

    @patch("backend.agents.scene_analyzer.SceneAnalyzer.call")
    def test_auto_assigns_scene_ids(self, mock_call, sample_novel_3ch):
        """场景 ID 缺失时自动分配"""
        no_id_json = json.dumps({
            "scenes": [
                {"location": "某地", "time": "黄昏", "summary": "...",
                 "characters_present": [], "conflict": {"type": "character_vs_self", "description": "...", "stakes": "..."},
                 "subplot_id": "sub_001", "cinematic_weight": 0.3, "key_dialogues": []},
            ],
            "subplots": [],
        }, ensure_ascii=False)
        mock_call.return_value = no_id_json

        chapters = [{"number": 2, "title": "测试", "content": "..."}]
        analyzer = SceneAnalyzer()
        result = analyzer.analyze("text", chapters)

        assert result["scenes"][0]["id"] == "s2_1"
