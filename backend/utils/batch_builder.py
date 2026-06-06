"""动态分批工具 — 按内容量自适应分组场景"""
import json
from backend.config import Config


# 单场景原文最大字符数（超此截断）
MAX_ORIGINAL_TEXT_CHARS = 4000
TRUNCATION_MARKER = "\n\n...[已截断，原文过长]"


def estimate_scene_input_size(scene: dict) -> int:
    """估算单个场景序列化后的字符数"""
    scene_copy = dict(scene)
    original = scene_copy.get("original_text", "")
    if isinstance(original, str) and len(original) > MAX_ORIGINAL_TEXT_CHARS:
        scene_copy["original_text"] = original[:MAX_ORIGINAL_TEXT_CHARS] + TRUNCATION_MARKER
    return len(json.dumps(scene_copy, ensure_ascii=False))


def build_batches(scenes: list[dict], max_chars_per_batch: int = None) -> list[list[dict]]:
    """按内容量动态分批

    Args:
        scenes: 场景列表，每个场景字典含 original_text / dramatic_beat 等
        max_chars_per_batch: 每批最大字符数，默认从 Config 读取

    Returns:
        batches: 每批的场景列表
    """
    if max_chars_per_batch is None:
        max_chars_per_batch = getattr(Config, "BATCH_MAX_CHARS", 20000)

    batches = []
    current_batch = []
    current_size = 0

    for scene in scenes:
        scene = _apply_original_text_truncation(scene)
        scene_size = estimate_scene_input_size(scene)

        if current_size + scene_size > max_chars_per_batch and current_batch:
            batches.append(current_batch)
            current_batch = []
            current_size = 0

        current_batch.append(scene)
        current_size += scene_size

    if current_batch:
        batches.append(current_batch)

    return batches


def _apply_original_text_truncation(scene: dict) -> dict:
    """对超长原文进行安全兜底截断"""
    scene_copy = dict(scene)
    original = scene_copy.get("original_text", "")
    if isinstance(original, str) and len(original) > MAX_ORIGINAL_TEXT_CHARS:
        scene_copy["original_text"] = original[:MAX_ORIGINAL_TEXT_CHARS] + TRUNCATION_MARKER
    return scene_copy
