"""Pipeline 编排器 — 协调 6 个 Agent 的三阶段执行"""
import logging
import threading
from backend.config import Config
from backend.models.task import get_task, update_status, save_phase_output, save_batch_data, TaskStatus

logger = logging.getLogger(__name__)


class Orchestrator:
    """管理完整的 小说→剧本 转换 Pipeline"""

    def __init__(self):
        self.data_dir = Config.DATA_DIR

    def run_async(self, task_id: str, novel_text: str):
        """在后台线程中启动 Pipeline（Phase 1 + 首批生成）"""
        thread = threading.Thread(target=self._run_pipeline, args=(task_id, novel_text))
        thread.daemon = True
        thread.start()

    def _run_pipeline(self, task_id: str, novel_text: str):
        """Phase 1 分析 + 首批生成，然后暂停等待用户确认"""
        try:
            # Phase 1: 分析层
            update_status(task_id, TaskStatus.PHASE1_RUNNING)
            phase1_output = self._run_phase1(novel_text)
            save_phase_output(task_id, "phase1", phase1_output)
            update_status(task_id, TaskStatus.PHASE1_DONE)

            # 构建知识图谱
            try:
                from backend.kg.builder import KnowledgeGraphBuilder
                kg = KnowledgeGraphBuilder()
                kg.build(phase1_output)
                kg.close()
            except Exception as e:
                logger.error("KG build failed: %s", e)

            # 构建分批
            from backend.utils.batch_builder import build_batches
            scenes = phase1_output.get("scenes", [])
            batches = build_batches(scenes)
            prev_batch_state = _init_prev_batch_state()

            batch_data = {
                "batches": [[s["id"] for s in b] for b in batches],
                "current_batch": 0,
                "total_batches": len(batches),
                "batch_results": [None] * len(batches),
                "batch_statuses": ["pending"] * len(batches),
                "prev_batch_state": prev_batch_state,
            }
            save_batch_data(task_id, batch_data)

            if len(batches) == 0:
                update_status(task_id, TaskStatus.PHASE2_BATCHES_DONE)
                self._finalize(task_id, [], phase1_output)
                return

            # 只生成第一批，然后暂停
            self._generate_batch(task_id, 0, batches, phase1_output)

        except Exception as e:
            update_status(task_id, TaskStatus.FAILED, error=str(e))

    def _generate_batch(self, task_id, batch_idx, batches, phase1_output):
        """生成指定批次，完成后设为 awaiting_review 并暂停"""
        task = get_task(task_id)
        batch_data = task.get("batch_data") or {}
        prev_batch_state = batch_data.get("prev_batch_state", {})

        update_status(task_id, TaskStatus.BATCH_N_RUNNING)
        batch_data["current_batch"] = batch_idx + 1
        batch_data["batch_statuses"][batch_idx] = "running"
        save_batch_data(task_id, batch_data)

        result = self._run_batch(batches[batch_idx], phase1_output, prev_batch_state)

        # 密度校验（纯规则），结果附在 batch 数据中供前端展示
        scenes = result.get("scenes", [])
        density = None
        if scenes:
            from backend.utils.density_checker import check_batch_density
            density = check_batch_density(scenes)

        batch_data["batch_results"][batch_idx] = result
        batch_data["batch_statuses"][batch_idx] = "awaiting_review"
        if density:
            batch_data.setdefault("batch_density", {})[str(batch_idx)] = density
        save_batch_data(task_id, batch_data)

        update_status(task_id, TaskStatus.BATCH_N_AWAITING_REVIEW)

    def continue_after_confirm(self, task_id: str):
        """用户确认当前批后：如果有下一批就生成，否则完成 Pipeline"""
        task = get_task(task_id)
        if task is None:
            return {"error": "任务不存在"}

        batch_data = task.get("batch_data") or {}
        if batch_data is None:
            return {"error": "分批数据不存在"}

        phase1_output = task.get("phase1_output") or {}
        batches = batch_data.get("batches", [])
        current = batch_data.get("current_batch", 0)
        total = batch_data.get("total_batches", 0)

        # 更新累加状态
        prev_batch_state = batch_data.get("prev_batch_state", {})
        batch_results = batch_data.get("batch_results", [])
        batch_scenes_data = phase1_output.get("scenes", [])
        if current > 0 and current <= len(batches):
            prev_events = prev_batch_state.get("completed_arc_events", {})
            for sid in batches[current - 1]:
                for s in batch_scenes_data:
                    if s["id"] == sid:
                        for char_name in s.get("characters_present", []):
                            for c in phase1_output.get("characters", []):
                                if c["name"] == char_name:
                                    prev_events[c["id"]] = prev_events.get(c["id"], 0) + 1
            prev_batch_state["completed_arc_events"] = prev_events
            batch_data["prev_batch_state"] = prev_batch_state
            save_batch_data(task_id, batch_data)

        # 还有下一批？
        if current < total:
            self._generate_batch(task_id, current, batches, phase1_output)
            return {"status": "batch_generated", "batch_num": current + 1}
        else:
            # 全部完成 — staging+Phase3 在后台执行，避免阻塞用户
            update_status(task_id, TaskStatus.PHASE2_BATCHES_DONE)
            all_results = batch_data.get("batch_results", [])
            clean_results = [r for r in all_results if r is not None]
            threading.Thread(
                target=self._finalize,
                args=(task_id, clean_results, phase1_output),
                daemon=True,
            ).start()
            return {"status": "completed"}

    def regenerate_batch(self, task_id: str, batch_num: int, user_edits: dict = None):
        """重新生成指定批次，不推进状态"""
        task = get_task(task_id)
        if task is None:
            return {"error": "任务不存在"}

        batch_data = task.get("batch_data") or {}
        if batch_data is None:
            return {"error": "分批数据不存在"}

        batch_idx = batch_num - 1
        phase1_output = task.get("phase1_output") or {}
        batches = batch_data.get("batches", [])
        prev_batch_state = batch_data.get("prev_batch_state", {})

        # 获取本批场景
        batch_scene_ids = batches[batch_idx]
        all_scenes = phase1_output.get("scenes", [])
        batch_scenes = [s for s in all_scenes if s["id"] in batch_scene_ids]

        # 重新生成
        update_status(task_id, TaskStatus.BATCH_N_RUNNING)
        result = self._run_batch(batch_scenes, phase1_output, prev_batch_state, user_edits)

        batch_data["batch_results"][batch_idx] = result
        batch_data["batch_statuses"][batch_idx] = "awaiting_review"
        save_batch_data(task_id, batch_data)

        update_status(task_id, TaskStatus.BATCH_N_AWAITING_REVIEW)
        return {"status": "regenerated", "scenes": result.get("scenes", [])}

    def _finalize(self, task_id, batch_results, phase1_output):
        """组装剧本 + staging + 校验"""
        update_status(task_id, TaskStatus.PHASE2_STAGING_RUNNING)
        assembled = self._assemble_screenplay(batch_results, phase1_output)
        staged = self._run_staging(assembled)
        save_phase_output(task_id, "phase2", {"screenplay_yaml": staged})
        update_status(task_id, TaskStatus.PHASE2_DONE)

        update_status(task_id, TaskStatus.PHASE3_RUNNING)
        phase3_output = self._run_phase3(staged, phase1_output)
        save_phase_output(task_id, "phase3", phase3_output)
        update_status(task_id, TaskStatus.COMPLETED)

        # 同步更新关联项目的状态为 completed
        try:
            from backend.models.project import update_project_by_task
            update_project_by_task(task_id, status="completed")
        except Exception as e:
            logger.error("更新项目状态失败: %s", e)

    # ── 以下方法保持不变 ──

    def _run_phase1(self, novel_text: str) -> dict:
        from backend.agents.character_extractor import CharacterExtractor
        from backend.agents.scene_analyzer import SceneAnalyzer
        from backend.agents.arc_tracker import ArcTracker
        from backend.utils.text_splitter import split_chapters

        chapters = split_chapters(novel_text)

        # Agent ① 和 ② 无依赖，并行启动
        char_result = [None]
        scene_result = [None]

        def run_char():
            char_result[0] = CharacterExtractor().extract(novel_text)

        def run_scene():
            scene_result[0] = SceneAnalyzer().analyze(novel_text, chapters)

        t1 = threading.Thread(target=run_char)
        t2 = threading.Thread(target=run_scene)
        t1.start(); t2.start()
        t1.join(); t2.join()

        characters = char_result[0].get("characters", [])
        scenes = scene_result[0].get("scenes", [])
        subplots = scene_result[0].get("subplots", [])

        # Agent ③ 依赖 ①② 的结果，串行执行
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
        from backend.agents.screenplay_generator import ScreenplayGenerator
        generator = ScreenplayGenerator()
        return generator.generate_batch(batch_scenes, phase1_output, prev_batch_state, user_edits)

    def _assemble_screenplay(self, batch_results: list[dict], phase1_output: dict) -> str:
        import yaml
        from datetime import datetime, timezone

        all_scenes = []
        for result in batch_results:
            for s in result.get("scenes", []):
                all_scenes.append(_normalize_timeline_scene(s))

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
        from backend.agents.staging_engine import StagingEngine
        staging = StagingEngine()
        # strip 掉对白/动作，只留 scene 结构，省 ~50% staging 输入 tokens
        stripped = _strip_dialogues_for_staging(screenplay_yaml)
        return staging.inject_staging(stripped)

    def _run_phase3(self, screenplay_yaml: str, phase1_output: dict = None) -> dict:
        from backend.agents.quality_reviewer import QualityReviewer
        reviewer = QualityReviewer()
        return reviewer.review_with_kg(screenplay_yaml, phase1_output)


def _strip_dialogues_for_staging(yaml_str: str) -> str:
    """从剧本 YAML 中移除对白和动作细节，只保留 staging 决策所需的结构字段"""
    import re
    # 移除 timeline 块（含所有 dialogue/action/transition 详情）
    yaml_str = re.sub(
        r'\n\s*timeline:.*?(?=\n\s{0,4}\w|\n\s{0,4}-|\Z)',
        '',
        yaml_str,
        flags=re.DOTALL,
    )
    # 移除旧格式 dialogues 和 actions 列表
    yaml_str = re.sub(
        r'\n\s*dialogues:.*?(?=\n\s{0,4}\w|\Z)',
        '',
        yaml_str,
        flags=re.DOTALL,
    )
    yaml_str = re.sub(
        r'\n\s*actions:.*?(?=\n\s{0,4}\w|\Z)',
        '',
        yaml_str,
        flags=re.DOTALL,
    )
    return yaml_str


def _init_prev_batch_state() -> dict:
    return {"completed_arc_events": {}, "last_batch_scenes": []}


def _normalize_timeline_scene(scene: dict) -> dict:
    """将 timeline 格式的场景转换为旧格式(staging/review兼容)，同时保留 timeline"""
    converted = dict(scene)
    timeline = scene.get("timeline", [])
    if not timeline:
        return converted
    converted["dialogues"] = [
        {k: v for k, v in item.items() if k != "type"}
        for item in timeline if item.get("type") == "dialogue"
    ]
    converted["actions"] = [
        item.get("description", "")
        for item in timeline if item.get("type") == "action"
    ]
    transitions = [
        item.get("description", "")
        for item in timeline if item.get("type") == "transition"
    ]
    if transitions:
        converted["transition"] = transitions[0]
    if len(transitions) > 1:
        converted["transitions"] = transitions
    return converted
