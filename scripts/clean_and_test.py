"""端到端测试脚本 — 北派盗墓笔记"""
import re
import sys
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.utils.text_splitter import split_chapters
from backend.agents.character_extractor import CharacterExtractor
from backend.agents.scene_analyzer import SceneAnalyzer
from backend.agents.arc_tracker import ArcTracker
from backend.agents.screenplay_generator import ScreenplayGenerator
from backend.agents.staging_engine import StagingEngine
from backend.agents.quality_reviewer import QualityReviewer


def clean_novel(raw_text):
    """清洗小说文本: 去分隔线、去卷标、合并断行"""
    # 统一换行符
    raw_text = raw_text.replace('\r\n', '\n').replace('\r', '\n')

    # 移除分隔线和卷标
    raw_text = re.sub(r'^[-=]+\s*$', '', raw_text, flags=re.MULTILINE)
    raw_text = re.sub(r'^第[一二三四五六七八九十百千\d]+卷\s*.*$', '', raw_text, flags=re.MULTILINE)

    # 合并断行
    lines = raw_text.split('\n')
    cleaned = []
    buffer = ''
    for line in lines:
        stripped = line.strip()
        if not stripped:
            if buffer:
                cleaned.append(buffer)
                buffer = ''
            continue
        # 章节标题保留
        if re.match(r'^第[零一二三四五六七八九十百千\d]+章', stripped):
            if buffer:
                cleaned.append(buffer)
                buffer = ''
            cleaned.append('')
            cleaned.append(stripped)
            continue
        # 累积段落
        if buffer:
            buffer += stripped
        else:
            buffer = stripped
    if buffer:
        cleaned.append(buffer)

    return '\n'.join(cleaned)


def select_chapters(text, count=5):
    """选取前 N 章"""
    chapters = split_chapters(text)
    selected = chapters[:count]
    result = []
    for ch in selected:
        result.append(f"第{ch['number']}章 {ch['title']}")
        result.append(ch['content'])
        result.append('')
    return '\n'.join(result)


def main():
    input_file = Path("C:/剧本制作家/北派盗墓笔记.txt")
    output_dir = Path("C:/剧本制作家/data/test_output")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Step 1: 读取
    print("=" * 60)
    print("Step 1: Reading file...")
    with open(input_file, 'r', encoding='utf-8') as f:
        raw = f.read()
    print(f"  Raw size: {len(raw):,} chars")

    # Step 2: 清洗
    print("\nStep 2: Cleaning...")
    cleaned = clean_novel(raw)
    print(f"  Cleaned: {len(cleaned):,} chars")

    # Step 3: 选前5章
    print("\nStep 3: Selecting 5 chapters...")
    test_text = select_chapters(cleaned, count=5)
    chapters = split_chapters(test_text)
    print(f"  Chapters: {len(chapters)}")
    for ch in chapters:
        content_preview = ch['content'][:60].replace('\n', ' ')
        print(f"    Ch.{ch['number']}: {ch['title'][:25]} ({len(ch['content']):,} chars) -> {content_preview}...")

    total_chars = sum(len(ch['content']) for ch in chapters)
    print(f"  Total: {total_chars:,} chars")

    # 保存清洗文本
    test_file = output_dir / "cleaned_5chapters.txt"
    with open(test_file, 'w', encoding='utf-8') as f:
        f.write(test_text)
    print(f"  Saved: {test_file}")

    # Step 4: Phase 1
    print("\n" + "=" * 60)
    print("Step 4: Phase 1 - Analysis (Agent 1-3)")
    print("=" * 60)

    # Agent 1
    print("\n--- Agent 1: Character Extraction ---")
    try:
        char_extractor = CharacterExtractor()
        chars_result = char_extractor.extract(test_text)
        characters = chars_result.get("characters", [])
        print(f"  [OK] Characters: {len(characters)}")
        for c in characters[:8]:
            goal = c.get('active_goal', '?') or ''
            print(f"    - {c['name']} ({c.get('role', '?')}): {goal[:50]}")
    except Exception as e:
        print(f"  [FAIL] {e}")
        characters = []

    # Agent 2
    print("\n--- Agent 2: Scene Analysis ---")
    try:
        scene_analyzer = SceneAnalyzer()
        scenes_result = scene_analyzer.analyze(test_text, chapters)
        scenes = scenes_result.get("scenes", [])
        subplots = scenes_result.get("subplots", [])
        print(f"  [OK] Scenes: {len(scenes)}, Subplots: {len(subplots)}")
        for s in scenes[:5]:
            summary = s.get('summary', '?') or ''
            loc = s.get('location', '?') or ''
            print(f"    - {s['id']} @ {loc}: {summary[:60]}")
    except Exception as e:
        print(f"  [FAIL] {e}")
        scenes = []
        subplots = []

    # Agent 3
    print("\n--- Agent 3: Arc Tracking ---")
    try:
        arc_tracker = ArcTracker()
        arcs_result = arc_tracker.track(test_text, characters, scenes)
        arc_count = sum(len(v) for v in arcs_result.get('arcs', {}).values())
        print(f"  [OK] ArcEvents: {arc_count}")
        print(f"  [OK] Themes: {len(arcs_result.get('themes', []))}")
        print(f"  [OK] Motifs: {len(arcs_result.get('motifs', []))}")
        print(f"  [OK] Monologues: {len(arcs_result.get('internal_monologues', []))}")
        for theme in arcs_result.get("themes", [])[:3]:
            print(f"    - Theme: {theme['name']} (weight: {theme.get('weight', 0)})")
    except Exception as e:
        print(f"  [FAIL] {e}")
        arcs_result = {}

    # 合并 Phase 1
    phase1_output = {
        "characters": characters,
        "scenes": scenes,
        "subplots": subplots,
        "arcs": arcs_result.get("arcs", {}),
        "themes": arcs_result.get("themes", []),
        "motifs": arcs_result.get("motifs", []),
        "internal_monologues": arcs_result.get("internal_monologues", []),
    }

    phase1_file = output_dir / "phase1_output.json"
    with open(phase1_file, 'w', encoding='utf-8') as f:
        json.dump(phase1_output, f, ensure_ascii=False, indent=2)
    print(f"\n  Phase 1 saved: {phase1_file}")

    # Step 5: Phase 2
    print("\n" + "=" * 60)
    print("Step 5: Phase 2 - Generation (Agent 4-5)")
    print("=" * 60)

    # Agent 4
    screenplay_yaml = ""
    print("\n--- Agent 4: Screenplay Generation ---")
    try:
        generator = ScreenplayGenerator()
        screenplay_yaml = generator.generate(phase1_output, "北派盗墓笔记")
        print(f"  [OK] YAML generated ({len(screenplay_yaml):,} chars)")
        draft_file = output_dir / "screenplay_draft.yaml"
        with open(draft_file, 'w', encoding='utf-8') as f:
            f.write(screenplay_yaml)
        print(f"  Saved: {draft_file}")
    except Exception as e:
        print(f"  [FAIL] {e}")

    # Agent 5
    staged_yaml = ""
    print("\n--- Agent 5: Staging Engine ---")
    try:
        if screenplay_yaml:
            staging = StagingEngine()
            staged_yaml = staging.inject_staging(screenplay_yaml)
            print(f"  [OK] Staging injected ({len(staged_yaml):,} chars)")
            staged_file = output_dir / "screenplay_staged.yaml"
            with open(staged_file, 'w', encoding='utf-8') as f:
                f.write(staged_yaml)
            print(f"  Saved: {staged_file}")
    except Exception as e:
        print(f"  [FAIL] {e}")

    # Step 6: Phase 3
    print("\n" + "=" * 60)
    print("Step 6: Phase 3 - Review (Agent 6)")
    print("=" * 60)

    try:
        reviewer = QualityReviewer()
        report = reviewer.review(staged_yaml or screenplay_yaml)
        print(f"  [OK] Overall score: {report.get('weighted_total', '?')}/10")
        for dim, s in report.get("scores", {}).items():
            comment = s.get('comment', '') or ''
            print(f"    {dim}: {s['score']}/10 - {comment[:60]}")
        print(f"  Issues: {len(report.get('issues', []))}")
        print(f"  Highlights: {len(report.get('highlights', []))}")

        report_file = output_dir / "report.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        print(f"  Saved: {report_file}")
    except Exception as e:
        print(f"  [FAIL] {e}")

    print("\n" + "=" * 60)
    print("E2E TEST COMPLETE!")
    print(f"Output: {output_dir}")
    print("=" * 60)


if __name__ == "__main__":
    main()
