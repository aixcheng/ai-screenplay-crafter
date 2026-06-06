"""Pipeline 编排器 — 协调 6 个 Agent 的三阶段执行"""
import threading
from backend.config import Config
from backend.models.task import get_task, update_status, save_phase_output, save_batch_data, TaskStatus


class Orchestrator:
    """管理完整的 小说→剧本 转换 Pipeline"""

    def __init__(self):
        self.data_dir = Config.DATA_DIR

    def run_async(self, task_id: str, novel_text: str):
        """在后台线程中启动 Pipeline"""
        thread = threading.Thread(target=self._run_pipeline, args=(task_id, novel_text))
        thread.daemon = True
        thread.start()

    def _run_pipeline(self, task_id: str, novel_text: str):
        """三阶段主流程（含分批循环）"""
        try:
            # Phase 1: 分析层（不变）
            update_status(task_id, TaskStatus.PHASE1_RUNNING)
            phase1_output = self._run_phase1(novel_text)
            save_phase_output(task_id, "phase1", phase1_output)
            update_status(task_id, TaskStatus.PHASE1_DONE)

            # 构建知识图谱（保留不变）
            try:
                from backend.kg.builder import KnowledgeGraphBuilder
                kg = KnowledgeGraphBuilder()
                kg.build(phase1_output)
                kg.close()
            except Exception as e:
                print(f"[KG] Build failed: {e}")

            # 构建分批
            from backend.utils.batch_builder import build_batches
            scenes = phase1_output.get("scenes", [])
            batches = build_batches(scenes)
            batch_data = {
                "batches": [[s["id"] for s in b] for b in batches],
                "current_batch": 0,
                "total_batches": len(batches),
                "batch_results": [],
                "batch_statuses": ["pending"] * len(batches),
            }
            save_batch_data(task_id, batch_data)

            # Phase 2: 分批循环
            batch_results = []
            prev_batch_state = None

            for i, batch in enumerate(batches):
                update_status(task_id, TaskStatus.BATCH_N_RUNNING)
                batch_data["current_batch"] = i + 1
                batch_data["batch_statuses"][i] = "running"
                save_batch_data(task_id, batch_data)

                result = self._run_batch(batch, phase1_output, prev_batch_state)

                batch_data["batch_results"].append(result)
                batch_data["batch_statuses"][i] = "awaiting_review"
                save_batch_data(task_id, batch_data)

                update_status(task_id, TaskStatus.BATCH_N_AWAITING_REVIEW)
                batch_results.append(result)

                # 更新累加状态
                if prev_batch_state is None:
                    prev_batch_state = {}
                prev_events = prev_batch_state.get("completed_arc_events", {})
                for scene in batch:
                    for char_name in scene.get("characters_present", []):
                        for c in phase1_output.get("characters", []):
                            if c["name"] == char_name:
                                prev_events[c["id"]] = prev_events.get(c["id"], 0) + 1
                prev_batch_state["completed_arc_events"] = prev_events
                prev_batch_state["last_batch_scenes"] = batch

            update_status(task_id, TaskStatus.PHASE2_BATCHES_DONE)

            # 组装完整剧本
            update_status(task_id, TaskStatus.PHASE2_STAGING_RUNNING)
            assembled = self._assemble_screenplay(batch_results, phase1_output)
            staged = self._run_staging(assembled)
            save_phase_output(task_id, "phase2", {"screenplay_yaml": staged})
            update_status(task_id, TaskStatus.PHASE2_DONE)

            # Phase 3: 校验（不变）
            update_status(task_id, TaskStatus.PHASE3_RUNNING)
            phase3_output = self._run_phase3(staged, phase1_output)
            save_phase_output(task_id, "phase3", phase3_output)
            update_status(task_id, TaskStatus.COMPLETED)

        except Exception as e:
            update_status(task_id, TaskStatus.FAILED, error=str(e))

    def _run_phase1(self, novel_text: str) -> dict:
        """Phase 1: 执行三个 Agent 并合并输出"""
        from backend.agents.character_extractor import CharacterExtractor
        from backend.agents.scene_analyzer import SceneAnalyzer
        from backend.agents.arc_tracker import ArcTracker
        from backend.utils.text_splitter import split_chapters

        chapters = split_chapters(novel_text)

        # Agent ①: 人物提取
        char_extractor = CharacterExtractor()
        characters_result = char_extractor.extract(novel_text)
        characters = characters_result.get("characters", [])

        # Agent ②: 场景拆解
        scene_analyzer = SceneAnalyzer()
        scenes_result = scene_analyzer.analyze(novel_text, chapters)
        scenes = scenes_result.get("scenes", [])
        subplots = scenes_result.get("subplots", [])

        # Agent ③: 弧光追踪（依赖 ① 和 ②）
        arc_tracker = ArcTracker()
        arcs_result = arc_tracker.track(novel_text, characters, scenes)

        return {
            "characters": characters,
            "scenes": scenes,
            "subplots": subplots,
            "arcs": arcs_result.get("arcs", {}),
            "themes": arcs_result.get("themes", []),
            "motifs": arcs_result.get("motifs", []),
            "internal_monologues": arcs_result.get("internal_monologues", []),
        }

    def _run_batch(self, batch_scenes: list[dict], phase1_output: dict,
                   prev_batch_state: dict = None, user_edits: dict = None) -> dict:
        """执行单批生成"""
        from backend.agents.screenplay_generator import ScreenplayGenerator
        generator = ScreenplayGenerator()
        return generator.generate_batch(batch_scenes, phase1_output, prev_batch_state, user_edits)

    def _assemble_screenplay(self, batch_results: list[dict], phase1_output: dict) -> str:
        """将分批结果组装为完整剧本 YAML"""
        import yaml
        from datetime import datetime, timezone

        all_scenes = []
        for result in batch_results:
            all_scenes.extend(result.get("scenes", []))

        play = {
            "play": {
                "title": "未命名改编",
                "author": "原作: 小说 / 剧本改编: AI",
                "adapted_from": {"novel": "", "chapters": []},
                "metadata": {
                    "total_scenes": len(all_scenes),
                    "total_characters": len(phase1_output.get("characters", [])),
                    "generated_at": datetime.now(timezone.utc).isoformat(),
                    "kg_version": "v1.0",
                },
                "themes": phase1_output.get("themes", []),
                "characters": phase1_output.get("characters", []),
                "subplots": phase1_output.get("subplots", []),
                "acts": [{"act": 1, "title": "第一幕", "scenes": all_scenes}],
            }
        }
        return yaml.dump(play, allow_unicode=True, default_flow_style=False)

    def _run_staging(self, screenplay_yaml: str) -> str:
        """Agent ⑤ 注入 staging"""
        from backend.agents.staging_engine import StagingEngine
        staging = StagingEngine()
        return staging.inject_staging(screenplay_yaml)

    def _run_phase3(self, screenplay_yaml: str, phase1_output: dict = None) -> dict:
        """Phase 3: 终审校验"""
        from backend.agents.quality_reviewer import QualityReviewer
        reviewer = QualityReviewer()
        return reviewer.review_with_kg(screenplay_yaml, phase1_output)
