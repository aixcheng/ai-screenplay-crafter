"""Agent ① 测试：人物提取"""
import json
from unittest.mock import patch
from backend.agents.character_extractor import CharacterExtractor

MOCK_CHARACTERS_JSON = json.dumps({
    "characters": [
        {
            "id": "char_001", "name": "张三", "aliases": ["三哥"],
            "role": "protagonist", "active_goal": "为父报仇",
            "goal_established_in": 1,
            "traits": ["懦弱", "孝顺", "内心敏感"],
            "pov_chapters": [1, 3], "internal_monologue_flag": "heavy",
            "relationships": [
                {"target": "char_002", "type": "仇敌", "intimacy": 1},
                {"target": "char_003", "type": "生死兄弟", "intimacy": 9},
            ],
        },
        {
            "id": "char_002", "name": "李四", "aliases": [],
            "role": "antagonist", "active_goal": "吞并张家产业",
            "goal_established_in": 2,
            "traits": ["冷酷", "精于算计"],
            "pov_chapters": [], "internal_monologue_flag": "light",
            "relationships": [{"target": "char_001", "type": "仇敌", "intimacy": 1}],
        },
        {
            "id": "char_003", "name": "王五", "aliases": [],
            "role": "supporting", "active_goal": "保护张三",
            "goal_established_in": 1,
            "traits": ["忠诚", "勇敢"],
            "pov_chapters": [], "internal_monologue_flag": "none",
            "relationships": [{"target": "char_001", "type": "生死兄弟", "intimacy": 9}],
        },
    ]
}, ensure_ascii=False)


class TestCharacterExtractor:
    @patch("backend.agents.character_extractor.CharacterExtractor.call")
    def test_extract_characters(self, mock_call, sample_novel_3ch):
        mock_call.return_value = MOCK_CHARACTERS_JSON
        extractor = CharacterExtractor()
        result = extractor.extract(sample_novel_3ch)

        assert "characters" in result
        chars = result["characters"]
        assert len(chars) >= 2

        protag = [c for c in chars if c["role"] == "protagonist"][0]
        assert protag["name"] == "张三"
        assert "三哥" in protag["aliases"]
        assert protag["active_goal"] == "为父报仇"
        assert protag["internal_monologue_flag"] == "heavy"
        assert 1 in protag["pov_chapters"]
        assert len(protag["relationships"]) == 2

    @patch.object(CharacterExtractor, "_chunk_text")
    @patch("backend.agents.character_extractor.CharacterExtractor.call")
    def test_chunked_dedup_aliases(self, mock_call, mock_chunk):
        """分段处理去重：同一人物跨段应合并 aliases"""
        chunk1 = json.dumps({"characters": [{
            "id": "char_001", "name": "张三", "aliases": ["三哥"],
            "role": "protagonist", "active_goal": "复仇",
            "goal_established_in": 1, "traits": ["勇敢"],
            "pov_chapters": [1], "internal_monologue_flag": "moderate",
            "relationships": [],
        }]}, ensure_ascii=False)
        chunk2 = json.dumps({"characters": [{
            "id": "char_001", "name": "张三", "aliases": ["老三"],
            "role": "protagonist", "active_goal": "复仇",
            "goal_established_in": 1, "traits": ["孝顺"],
            "pov_chapters": [2], "internal_monologue_flag": "moderate",
            "relationships": [
                {"target": "char_002", "type": "仇敌", "intimacy": 1}
            ],
        }]}, ensure_ascii=False)
        mock_call.side_effect = [chunk1, chunk2]
        mock_chunk.return_value = ["段落A", "段落B"]

        extractor = CharacterExtractor()
        result = extractor.extract("任意文本")

        zhangsan = [c for c in result["characters"] if c["id"] == "char_001"][0]
        assert "三哥" in zhangsan["aliases"]
        assert "老三" in zhangsan["aliases"]
        assert 1 in zhangsan["pov_chapters"]
        assert 2 in zhangsan["pov_chapters"]
        assert len(zhangsan["relationships"]) == 1
