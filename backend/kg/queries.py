"""知识图谱校验查询 — 设计文档 §5.3 的 4 条关键 Cypher"""
from neo4j import GraphDatabase
from backend.config import Config


class KGQueries:
    """执行 4 条关键 Cypher 校验查询"""

    def __init__(self):
        self.driver = GraphDatabase.driver(
            Config.NEO4J_URI,
            auth=(Config.NEO4J_USER, Config.NEO4J_PASSWORD),
        )

    def check_position_relationship_consistency(self) -> list[dict]:
        """查询 1: 站位 vs 关系一致性"""
        with self.driver.session() as session:
            result = session.run("""
                MATCH (a:Person)-[:APPEARS_IN]->(s:Scene)<-[:APPEARS_IN]-(b:Person)
                MATCH (a)-[r:RELATES_TO]-(b)
                WHERE a.id < b.id
                RETURN a.name AS char_a, b.name AS char_b,
                       r.type AS relationship, r.intimacy AS intimacy,
                       s.id AS scene_id
                LIMIT 50
            """)
            return [record.data() for record in result]

    def check_arc_coverage(self) -> list[dict]:
        """查询 2: 弧光事件覆盖检测"""
        with self.driver.session() as session:
            result = session.run("""
                MATCH (p:Person)-[:UNDERGOES]->(ae:ArcEvent)
                OPTIONAL MATCH (s:Scene)
                WHERE s.conflict_type IS NOT NULL
                RETURN p.name AS character, ae.description AS arc_event,
                       ae.chapter AS chapter, COUNT(s) AS related_scenes
            """)
            return [record.data() for record in result]

    def check_theme_coverage(self) -> list[dict]:
        """查询 3: 主题覆盖度分析"""
        with self.driver.session() as session:
            result = session.run("""
                MATCH (t:Theme)
                OPTIONAL MATCH (s:Scene)-[:REFLECTS_THEME]->(t)
                RETURN t.name AS theme, t.weight AS weight,
                       COUNT(s) AS scene_count
                ORDER BY t.weight DESC
            """)
            return [record.data() for record in result]

    def check_chekhovs_gun(self) -> list[dict]:
        """查询 4: 契诃夫之枪检测"""
        with self.driver.session() as session:
            result = session.run("""
                MATCH (p:Prop)
                WHERE p.type IN ['weapon', 'symbolic']
                OPTIONAL MATCH (p)<-[r:CONTAINS_PROP]-(s:Scene)
                WITH p, COUNT(r) AS appearance_count
                WHERE appearance_count <= 1
                RETURN p.name AS prop, p.type AS type,
                       '登场仅1次·疑似契诃夫之枪违规' AS warning
            """)
            return [record.data() for record in result]

    def check_arc_gap(self) -> list[dict]:
        """查询 5: 弧光断层检测 — 相邻 ArcEvent 之间是否有场景体现转变"""
        with self.driver.session() as session:
            result = session.run("""
                MATCH (p:Person)-[:UNDERGOES]->(ae1:ArcEvent)
                MATCH (p)-[:UNDERGOES]->(ae2:ArcEvent)
                WHERE ae1.chapter < ae2.chapter
                AND NOT EXISTS {
                    MATCH (ae1)-[:CAUSED_BY]->(ae2)
                }
                RETURN p.name AS character,
                       ae1.chapter AS from_chapter,
                       ae2.chapter AS to_chapter,
                       ae1.after_state AS from_state,
                       ae2.before_state AS to_state,
                       '弧光断层：缺少中间场景体现转变' AS warning
                LIMIT 20
            """)
            return [record.data() for record in result]

    def check_dialogue_character_consistency(self) -> list[dict]:
        """查询 6: 对话角色一致性"""
        with self.driver.session() as session:
            result = session.run("""
                MATCH (p:Person)-[a:APPEARS_IN]->(s:Scene)
                RETURN p.name AS character, s.id AS scene_id,
                       a.role AS appear_role
                LIMIT 20
            """)
            return [record.data() for record in result]

    def run_all_checks(self) -> dict:
        return {
            "position_relationship": self.check_position_relationship_consistency(),
            "arc_coverage": self.check_arc_coverage(),
            "theme_coverage": self.check_theme_coverage(),
            "chekhovs_gun": self.check_chekhovs_gun(),
            "arc_gap": self.check_arc_gap(),
            "dialogue_character_consistency": self.check_dialogue_character_consistency(),
        }

    def close(self):
        self.driver.close()
