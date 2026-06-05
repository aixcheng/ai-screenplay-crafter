"""测试 AC 自动机和章节切分"""
from backend.utils.ac_automaton import ACAutomaton
from backend.utils.text_splitter import split_chapters, _parse_chapter_number


class TestACAutomaton:
    def test_basic_search(self):
        entities = [
            {"id": "char_001", "name": "张三", "aliases": ["三哥", "老三"]},
            {"id": "char_002", "name": "李四", "aliases": []},
        ]
        ac = ACAutomaton.from_entities(entities)
        results = ac.search("张三对三哥说：老三，李四来了。")
        names = {r["name"] for r in results}
        assert "张三" in names
        assert "三哥" in names
        assert "老三" in names
        assert "李四" in names

    def test_no_match(self):
        ac = ACAutomaton.from_entities([{"id": "c1", "name": "张三", "aliases": []}])
        assert ac.search("王五和赵六在喝茶") == []

    def test_overlapping_matches(self):
        """测试重叠匹配：短名和长名共存"""
        entities = [
            {"id": "char_001", "name": "张", "aliases": []},
            {"id": "char_002", "name": "张三", "aliases": []},
        ]
        ac = ACAutomaton.from_entities(entities)
        results = ac.search("张三来了")
        names = {r["name"] for r in results}
        assert "张" in names
        assert "张三" in names

    def test_from_entities_without_aliases(self):
        entities = [{"id": "x", "name": "王五"}]
        ac = ACAutomaton.from_entities(entities)
        results = ac.search("王五")
        assert len(results) == 1
        assert results[0]["entity_id"] == "x"


class TestChapterSplitter:
    def test_chinese_chapters(self):
        text = "第一章 灭门\n祠堂里烛光昏暗...\n第二章 逃亡\n大雨滂沱的夜晚..."
        chs = split_chapters(text)
        assert len(chs) == 2
        assert chs[0]["number"] == 1
        assert "祠堂" in chs[0]["content"]

    def test_no_chapter_markers(self):
        text = "这是一个没有章节标记的故事..."
        chs = split_chapters(text)
        assert len(chs) == 1
        assert chs[0]["number"] == 1

    def test_parse_number(self):
        assert _parse_chapter_number("十一") == 11
        assert _parse_chapter_number("二十三") == 23
        assert _parse_chapter_number("十") == 10
        assert _parse_chapter_number("一") == 1
        assert _parse_chapter_number("5") == 5

    def test_digit_chapters(self):
        text = "第1章 开始\n正文内容...\n第2章 发展\n更多内容..."
        chs = split_chapters(text)
        assert len(chs) == 2
        assert chs[0]["number"] == 1
