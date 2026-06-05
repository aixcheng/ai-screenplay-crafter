"""章节切分工具 — 识别小说中的章节边界"""
import re


def split_chapters(text: str) -> list[dict]:
    """按章节标题切分小说文本
    支持中文常见章节格式：
      - "第一章 xxx" / "第1章 xxx"
      - "Chapter 1" / "CH.1"
    Returns: [{"number": 1, "title": "灭门", "content": "..."}, ...]
    """
    cn_chapter = re.compile(
        r"(?:^|\n)\s*第[零一二三四五六七八九十百千\d]+章\s*[^\n]*",
        re.MULTILINE,
    )
    en_chapter = re.compile(
        r"(?:^|\n)\s*(?:Chapter|CH\.?)\s*\d+[^\n]*",
        re.IGNORECASE | re.MULTILINE,
    )

    matches = list(cn_chapter.finditer(text))
    if not matches:
        matches = list(en_chapter.finditer(text))

    if not matches:
        return [{"number": 1, "title": "全文", "content": text.strip()}]

    chapters = []
    for i, match in enumerate(matches):
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        header = match.group().strip()
        number_match = re.search(r"[\d零一二三四五六七八九十百千]+", header)
        number_str = number_match.group() if number_match else str(i + 1)
        chapters.append({
            "number": _parse_chapter_number(number_str),
            "title": header,
            "content": text[start:end].strip(),
        })
    return chapters


_CN_NUM = {"零": 0, "一": 1, "二": 2, "三": 3, "四": 4, "五": 5,
           "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}


def _parse_chapter_number(s: str) -> int:
    """解析中文/阿拉伯章节号"""
    try:
        return int(s)
    except ValueError:
        if s in _CN_NUM:
            return _CN_NUM[s]
        if s == "百":
            return 100
        if s == "千":
            return 1000
        if "十" in s:
            parts = s.split("十")
            tens = _CN_NUM.get(parts[0], 1) * 10 if parts[0] else 10
            ones = _CN_NUM.get(parts[1], 0) if len(parts) > 1 and parts[1] else 0
            return tens + ones
        return 0
