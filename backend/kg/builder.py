"""知识图谱构建器 — 从 Phase1 输出构建 Neo4j 图"""
from neo4j import GraphDatabase
from backend.config import Config


class KnowledgeGraphBuilder:
    """将 Agent ①②③ 的 JSON 输出构建为 Neo4j 知识图谱"""

    def __init__(self):
        self.driver = GraphDatabase.driver(
            Config.NEO4J_URI,
            auth=(Config.NEO4J_USER, Config.NEO4J_PASSWORD),
        )

    def clear_all(self):
        """清空所有节点和关系"""
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")

    def build(self, phase1_output: dict):
        """从 Phase1 输出构建完整知识图谱"""
        self.clear_all()

        with self.driver.session() as session:
            # 1. Person 节点 + RELATES_TO
            for char in phase1_output.get("characters", []):
                session.run("""
                    CREATE (p:Person {
                        id: $id, name: $name, aliases: $aliases,
                        role: $role, traits: $traits,
                        active_goal: $active_goal, pov_chapters: $pov_chapters
                    })
                """, {
                    "id": char["id"], "name": char["name"],
                    "aliases": char.get("aliases", []),
                    "role": char.get("role", "supporting"),
                    "traits": char.get("traits", []),
                    "active_goal": char.get("active_goal", ""),
                    "pov_chapters": char.get("pov_chapters", []),
                })
                for rel in char.get("relationships", []):
                    session.run("""
                        MATCH (a:Person {id: $from_id})
                        MATCH (b:Person {id: $to_id})
                        MERGE (a)-[:RELATES_TO {type: $type, intimacy: $intimacy}]->(b)
                    """, {
                        "from_id": char["id"], "to_id": rel["target"],
                        "type": rel.get("type", ""),
                        "intimacy": rel.get("intimacy", 5),
                    })

            # 2. Scene 节点 + 关联
            for scene in phase1_output.get("scenes", []):
                act_num = int(scene["id"].split("_")[0][1]) if "_" in scene.get("id", "_") else 1
                session.run("""
                    CREATE (s:Scene {
                        id: $id, location: $location, time: $time,
                        act_number: $act, conflict_type: $ctype,
                        conflict_stakes: $stakes, cinematic_weight: $weight
                    })
                """, {
                    "id": scene["id"], "location": scene.get("location", ""),
                    "time": scene.get("time", ""), "act": act_num,
                    "ctype": scene.get("conflict", {}).get("type", ""),
                    "stakes": scene.get("conflict", {}).get("stakes", ""),
                    "weight": scene.get("cinematic_weight", 0.5),
                })
                # Scene → Location
                if scene.get("location"):
                    session.run("""
                        MATCH (s:Scene {id: $sid})
                        MERGE (l:Location {name: $loc})
                        ON CREATE SET l.type = 'indoor'
                        MERGE (s)-[:LOCATED_AT]->(l)
                    """, {"sid": scene["id"], "loc": scene["location"]})
                # Scene → Subplot
                if scene.get("subplot_id"):
                    session.run("""
                        MATCH (s:Scene {id: $sid})
                        MERGE (sp:Subplot {id: $spid})
                        MERGE (s)-[:PART_OF]->(sp)
                    """, {"sid": scene["id"], "spid": scene["subplot_id"]})
                # Person → Scene (APPEARS_IN)
                for char_name in scene.get("characters_present", []):
                    session.run("""
                        MATCH (p:Person {name: $name})
                        MATCH (s:Scene {id: $sid})
                        MERGE (p)-[:APPEARS_IN {role: 'speaker'}]->(s)
                    """, {"name": char_name, "sid": scene["id"]})

            # 3. ArcEvent 节点 + UNDERGOES + CAUSED_BY
            arcs = phase1_output.get("arcs", {})
            for char_id, events in arcs.items():
                prev_event_id = None
                for i, event in enumerate(events):
                    event_id = f"{char_id}_arc_{i}"
                    session.run("""
                        MATCH (p:Person {id: $cid})
                        CREATE (ae:ArcEvent {
                            id: $eid, chapter: $ch, description: $desc,
                            trigger: $trig, before_state: $bef, after_state: $aft
                        })
                        CREATE (p)-[:UNDERGOES]->(ae)
                    """, {
                        "cid": char_id, "eid": event_id,
                        "ch": event.get("chapter", 1),
                        "desc": event.get("trigger", "") or event.get("after_state", ""),
                        "trig": event.get("trigger", ""),
                        "bef": event.get("before_state", ""),
                        "aft": event.get("after_state", ""),
                    })
                    if i > 0 and prev_event_id:
                        session.run("""
                            MATCH (prev:ArcEvent {id: $prev})
                            MATCH (curr:ArcEvent {id: $curr})
                            MERGE (prev)-[:CAUSED_BY]->(curr)
                        """, {"prev": prev_event_id, "curr": event_id})
                    prev_event_id = event_id

            # 4. Theme 节点 + REFLECTS_THEME
            for theme in phase1_output.get("themes", []):
                session.run("""
                    MERGE (t:Theme {name: $name})
                    ON CREATE SET t.weight = $w, t.description = $d
                """, {"name": theme["name"], "w": theme.get("weight", 0.5),
                       "d": theme.get("description", "")})
                for sid in theme.get("key_scene_ids", []):
                    session.run("""
                        MATCH (s:Scene {id: $sid})
                        MATCH (t:Theme {name: $tn})
                        MERGE (s)-[:REFLECTS_THEME {strength: 0.7}]->(t)
                    """, {"sid": sid, "tn": theme["name"]})

            # 5. Subplot 节点属性
            for sub in phase1_output.get("subplots", []):
                session.run("""
                    MERGE (sp:Subplot {id: $id})
                    ON CREATE SET sp.name = $n, sp.type = $t,
                                  sp.importance = $imp, sp.status = $s
                """, {"id": sub["id"], "n": sub.get("name", ""),
                       "t": sub.get("type", "other"),
                       "imp": sub.get("importance", 0.5),
                       "s": sub.get("status", "kept")})

            # 6. Motif 节点 + EVOKES_MOTIF
            for motif in phase1_output.get("motifs", []):
                session.run("""
                    MERGE (m:Motif {name: $name})
                    ON CREATE SET m.type = $type, m.occurrences = $occs
                """, {"name": motif["name"], "type": motif.get("type", "visual"),
                       "occs": motif.get("occurrences", [])})

    def close(self):
        self.driver.close()
