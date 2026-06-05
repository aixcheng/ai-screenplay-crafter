"""Debug Agent 2 parse error"""
import sys, json, traceback
sys.path.insert(0, ".")
from backend.agents.scene_analyzer import SceneAnalyzer
from backend.utils.text_splitter import split_chapters

text = "第一章 测试\n项云峰走进屋里。大姑夫瞪了他一眼。\n第二章 发展\n项云峰去了北京。"
chs = split_chapters(text)
analyzer = SceneAnalyzer()
try:
    result = analyzer.analyze(text, chs)
    print(f"OK: {len(result['scenes'])} scenes, {len(result['subplots'])} subplots")
except Exception as e:
    traceback.print_exc()
