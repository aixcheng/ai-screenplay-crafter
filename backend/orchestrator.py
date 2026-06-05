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

            # 构建知识图谱
            try:
                from backend.kg.builder import KnowledgeGraphBuilder
                kg = KnowledgeGraphBuilder()
                kg.build(phase1_output)
                kg.close()
                print(f"[KG] Built: {kg} nodes")  # 日志
            except Exception as e:
                print(f"[KG] Build failed: {e}")  # 日志

            # Phase 2: 生成层
            update_status(task_id, TaskStatus.PHASE2_RUNNING)
            phase2_output = self._run_phase2(phase1_output, title="未命名改编")
            save_phase_output(task_id, "phase2", phase2_output)
            update_status(task_id, TaskStatus.PHASE2_DONE)

            # Phase 3: 校验层
            update_status(task_id, TaskStatus.PHASE3_RUNNING)
            phase3_output = self._run_phase3(phase2_output.get("screenplay_yaml", ""), phase1_output)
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

    def _run_phase2(self, phase1_output: dict, title: str = "") -> dict:
        """Phase 2: 剧本生成 + 空间调度"""
        from backend.agents.screenplay_generator import ScreenplayGenerator
        from backend.agents.staging_engine import StagingEngine

        # Agent ④: 生成 YAML 剧本
        generator = ScreenplayGenerator()
        screenplay_yaml = generator.generate(phase1_output, title)

        # Agent ⑤: 注入空间调度
        staging = StagingEngine()
        staged_yaml = staging.inject_staging(screenplay_yaml)

        return {
            "screenplay_yaml": staged_yaml,
            "raw_yaml": screenplay_yaml,  # 保留初稿供对比
        }

    def _run_phase3(self, screenplay_yaml: str, phase1_output: dict = None) -> dict:
        """Phase 3: 终审校验"""
        from backend.agents.quality_reviewer import QualityReviewer
        reviewer = QualityReviewer()
        return reviewer.review_with_kg(screenplay_yaml, phase1_output)
