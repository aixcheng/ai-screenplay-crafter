"""诊断脚本：检查整个 Pipeline 的输出质量"""
import os, yaml, json, sys
sys.path.insert(0, ".")

# 1. 检查输出文件
print("=" * 60)
print("1. 输出文件大小")
for f in ["screenplay_draft.yaml", "screenplay_staged.yaml"]:
    path = f"data/test_output/{f}"
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as fp:
            content = fp.read()
        try:
            d = yaml.safe_load(content)
            play = d.get("play", d)
            acts = play.get("acts", [])
            scenes = [s for a in acts for s in a.get("scenes", [])]
            total_dlg = sum(len(s.get("dialogues", [])) for s in scenes)
            dlg_with_to = sum(1 for s in scenes for d in s.get("dialogues", []) if d.get("to"))
            print(f"  {f}: {len(content):,} chars, {len(acts)} acts, {len(scenes)} scenes, {total_dlg} dialogues ({dlg_with_to} with 'to')")
        except Exception as e:
            print(f"  {f}: {len(content):,} chars, PARSE ERROR: {e}")
    else:
        print(f"  {f}: NOT FOUND")

# 2. Phase 1 数据质量
print("\n" + "=" * 60)
print("2. Phase 1 数据质量")
path = "data/test_output/phase1_output.json"
if os.path.exists(path):
    with open(path, "r", encoding="utf-8") as fp:
        p1 = json.load(fp)
    print(f"  Characters: {len(p1.get('characters', []))}")
    for c in p1.get("characters", [])[:3]:
        print(f"    {c.get('name','?')} ({c.get('role','?')}) goal={c.get('active_goal','')[:40]}")
    print(f"  Scenes: {len(p1.get('scenes', []))}")
    for s in p1.get("scenes", [])[:3]:
        print(f"    {s.get('id','?')} @ {s.get('location','?')}: {s.get('summary','')[:60]}")
    print(f"  Subplots: {len(p1.get('subplots', []))}")
    print(f"  Arc events: {sum(len(v) for v in p1.get('arcs', {}).values())}")
    print(f"  Themes: {len(p1.get('themes', []))}")
    print(f"  Motifs: {len(p1.get('motifs', []))}")
    print(f"  Monologues: {len(p1.get('internal_monologues', []))}")

# 3. 检查 Agent 配置
print("\n" + "=" * 60)
print("3. Agent 温度配置")
from backend.config import Config
print(f"  Analysis (Agent 1-3): {Config.LLM_TEMPERATURE_ANALYSIS}")
print(f"  Generation (Agent 4-5): {Config.LLM_TEMPERATURE_GENERATION}")
print(f"  Review (Agent 6): {Config.LLM_TEMPERATURE_REVIEW}")
from backend.agents.screenplay_generator import ScreenplayGenerator
gen = ScreenplayGenerator()
print(f"  Agent 4 actual: {gen.temperature}")

# 4. 检查 Prompt 长度
print("\n" + "=" * 60)
print("4. Prompt 长度")
import importlib
agents_info = [
    ("Agent 1 (人物)", "backend.agents.character_extractor", "CHARACTER_EXTRACTOR_PROMPT"),
    ("Agent 2 (场景)", "backend.agents.scene_analyzer", "SCENE_ANALYZER_PROMPT"),
    ("Agent 3 (弧光)", "backend.agents.arc_tracker", "ARC_TRACKER_PROMPT"),
    ("Agent 4 (剧本)", "backend.agents.screenplay_generator", "SCREENPLAY_GENERATOR_PROMPT"),
    ("Agent 5 (空间)", "backend.agents.staging_engine", "STAGING_ENGINE_PROMPT"),
    ("Agent 6 (评审)", "backend.agents.quality_reviewer", "QUALITY_REVIEWER_PROMPT"),
]
for name, module_name, var_name in agents_info:
    mod = importlib.import_module(module_name)
    prompt = getattr(mod, var_name, "")
    lines = len(prompt.split("\n"))
    chars = len(prompt)
    print(f"  {name}: {lines} lines, {chars} chars")

# 5. 关键问题检测
print("\n" + "=" * 60)
print("5. 问题检测")
# 检查 Agent 4 是否有对话规则
mod = importlib.import_module("backend.agents.screenplay_generator")
prompt = getattr(mod, "SCREENPLAY_GENERATOR_PROMPT", "")
has_no_narration = "旁白" in prompt or "叙述" in prompt
has_to_field = "to" in prompt.lower() and "不能为空" in prompt
has_spoken_chinese = "口语" in prompt or "短句" in prompt
print(f"  Agent4 禁止旁白: {has_no_narration}")
print(f"  Agent4 要求to字段: {has_to_field}")
print(f"  Agent4 要求口语化: {has_spoken_chinese}")
print(f"  Agent4 温度: {gen.temperature}")
print(f"  Agent4 截断长度: {gen._chunk_text.__doc__}")
# Check _safe_json_dumps
from backend.agents.screenplay_generator import _safe_json_dumps
import inspect
src = inspect.getsource(_safe_json_dumps)
print(f"  _safe_json_dumps max_str_len: {src}")
