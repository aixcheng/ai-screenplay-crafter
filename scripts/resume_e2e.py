"""从 Phase 2 续跑 E2E 测试"""
import json, sys
sys.path.insert(0, ".")
from pathlib import Path
from backend.agents.screenplay_generator import ScreenplayGenerator
from backend.agents.staging_engine import StagingEngine
from backend.agents.quality_reviewer import QualityReviewer

output_dir = Path("data/test_output")

with open(output_dir / "phase1_output.json", "r", encoding="utf-8") as f:
    phase1_output = json.load(f)

print("Phase 1 data loaded:")
print(f"  Characters: {len(phase1_output['characters'])}")
print(f"  Scenes: {len(phase1_output['scenes'])}")
print(f"  Themes: {len(phase1_output['themes'])}")

# Agent 4
print("\n--- Agent 4: Screenplay Generation ---")
try:
    generator = ScreenplayGenerator()
    screenplay_yaml = generator.generate(phase1_output, "北派盗墓笔记")
    print(f"  [OK] YAML: {len(screenplay_yaml):,} chars")
    with open(output_dir / "screenplay_draft.yaml", "w", encoding="utf-8") as f:
        f.write(screenplay_yaml)
    print(f"  Saved")
except Exception as e:
    print(f"  [FAIL] {e}")
    screenplay_yaml = ""

# Agent 5
print("\n--- Agent 5: Staging Engine ---")
staged_yaml = ""
try:
    if screenplay_yaml:
        staging = StagingEngine()
        staged_yaml = staging.inject_staging(screenplay_yaml)
        print(f"  [OK] Staging: {len(staged_yaml):,} chars")
        with open(output_dir / "screenplay_staged.yaml", "w", encoding="utf-8") as f:
            f.write(staged_yaml)
        print(f"  Saved")
except Exception as e:
    print(f"  [FAIL] {e}")

# Agent 6
print("\n--- Agent 6: Quality Review ---")
try:
    reviewer = QualityReviewer()
    report = reviewer.review(staged_yaml or screenplay_yaml)
    print(f"  [OK] Score: {report.get('weighted_total', '?')}/10")
    for dim, s in report.get("scores", {}).items():
        print(f"    {dim}: {s['score']}/10")
    print(f"  Issues: {len(report.get('issues', []))}")
    for iss in report.get("issues", [])[:5]:
        print(f"    - [{iss['severity']}] {iss.get('location', '?')}: {iss.get('description', '')[:100]}")
    with open(output_dir / "report.json", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
except Exception as e:
    print(f"  [FAIL] {e}")

print("\nDone!")
