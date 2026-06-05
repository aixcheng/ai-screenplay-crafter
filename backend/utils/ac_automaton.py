"""AC 自动机 — 实体匹配（Aho-Corasick 多模式匹配）
用于小说中人名/地名/道具名的精确匹配，识别别名合并。
"""
from collections import deque


class ACNode:
    __slots__ = ("children", "fail", "output", "entity_id")
    def __init__(self):
        self.children: dict[str, "ACNode"] = {}
        self.fail: "ACNode" | None = None
        self.output: list[str] = []
        self.entity_id: str | None = None


class ACAutomaton:
    """Aho-Corasick 多模式匹配自动机"""

    def __init__(self):
        self.root = ACNode()

    def insert(self, word: str, entity_id: str):
        """插入一个模式串（人物名/别名）"""
        node = self.root
        for ch in word:
            if ch not in node.children:
                node.children[ch] = ACNode()
            node = node.children[ch]
        node.output.append(word)
        node.entity_id = entity_id

    def build_failure_links(self):
        """构建 fail 指针（BFS）"""
        queue = deque()
        for child in self.root.children.values():
            child.fail = self.root
            queue.append(child)
        while queue:
            current = queue.popleft()
            for ch, child in current.children.items():
                queue.append(child)
                f = current.fail
                while f and ch not in f.children:
                    f = f.fail
                child.fail = f.children[ch] if f else self.root
                child.output.extend(child.fail.output)

    def search(self, text: str) -> list[dict]:
        """在文本中搜索所有匹配实体
        Returns: [{"entity_id": "char_001", "name": "张三", "start": 0, "end": 2}, ...]
        """
        results = []
        node = self.root
        for i, ch in enumerate(text):
            while node and ch not in node.children:
                node = node.fail
            if node is None:
                node = self.root
                continue
            node = node.children[ch]
            if node.output:
                for name in node.output:
                    results.append({
                        "entity_id": node.entity_id,
                        "name": name,
                        "start": i - len(name) + 1,
                        "end": i + 1,
                    })
        return results

    @classmethod
    def from_entities(cls, entities: list[dict]) -> "ACAutomaton":
        """从实体列表构建自动机
        entities: [{"id": "char_001", "name": "张三", "aliases": ["三哥", "老三"]}, ...]
        """
        ac = cls()
        for ent in entities:
            ac.insert(ent["name"], ent["id"])
            for alias in ent.get("aliases", []):
                ac.insert(alias, ent["id"])
        ac.build_failure_links()
        return ac
