"""Pipeline 编排器 — 协调 6 个 Agent 的三阶段执行"""
import threading
from backend.config import Config
from backend.models.task import get_task, update_status, save_phase_output, TaskStatus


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
        """三阶段主流程"""
        try:
            # Phase 1: 分析层
            update_status(task_id, TaskStatus.PHASE1_RUNNING)
            phase1_output = self._run_phase1(novel_text)
            save_phase_output(task_id, "phase1", phase1_output)
            update_status(task_id, TaskStatus.PHASE1_DONE)

            # Phase 2: 生成层 — TODO PR3
            update_status(task_id, TaskStatus.PHASE2_RUNNING)
            update_status(task_id, TaskStatus.PHASE2_DONE)

            # Phase 3: 校验层 — TODO PR4
            update_status(task_id, TaskStatus.PHASE3_RUNNING)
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
