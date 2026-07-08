"""Agent ⑥: 终审校验 — 5 维质量评分 + 问题定位"""
from backend.agents.base import AgentBase
from backend.config import Config


QUALITY_REVIEWER_PROMPT = """你是一位专业的剧本评审。请从以下 5 个维度对剧本进行评分（每个维度 1-10 分）：

1. 连贯性 (25%): 人物性格前后一致、弧光因果完整、场景逻辑衔接
2. 冲突密度 (20%): 每场戏是否有有效冲突、冲突类型是否多样
3. 对白自然度 (20%): 台词是否符合角色身份、是否"展示而非讲述"
4. 空间合理性 (20%): 站位是否合理、空间延续是否成立、道具使用是否恰当
5. 弧光完整性 (15%): 主角弧光是否完整、主题是否有足够的场景体现
6. 对话饱满度 (新增): 每场戏 dialogue 数量 vs 原文篇幅比例
   - 原文>2000字：期望 ≥6 组对话
   - 原文<1000字：期望 ≥3 组对话
7. 原文利用率 (新增): original_text 中标记的对白素材有多少被实际改编

请输出 JSON：
{
  "scores": {
    "coherence": {"score": 8, "weight": 0.25, "comment": "人物性格一致..."},
    "conflict": {"score": 7, "weight": 0.20, "comment": "..."},
    "dialogue": {"score": 8, "weight": 0.20, "comment": "..."},
    "spatial": {"score": 6, "weight": 0.20, "comment": "..."},
    "arc": {"score": 7, "weight": 0.15, "comment": "..."}
  },
  "weighted_total": 7.3,
  "issues": [
    {"location": "s2_3", "severity": "high", "dimension": "spatial",
     "description": "张三从窗边瞬间出现在门口，缺少移动描写"}
  ],
  "highlights": [
    {"location": "s1_1", "description": "祠堂对峙的站位层次感极佳"}
  ]
}
"""


class QualityReviewer(AgentBase):
    """Agent ⑥: 终审校验 + 5 维评分"""

    def __init__(self):
        super().__init__("QualityReviewer", Config.LLM_TEMPERATURE_REVIEW, Config.LLM_MAX_TOKENS_GENERATION)

    def review(self, screenplay_yaml: str) -> dict:
        """运行 LLM 评审"""
        prompt = (
            "## 剧本 YAML\n```yaml\n"
            + screenplay_yaml  # 不再截断
            + "\n```\n\n"
            + "请进行 5 维度评审并输出 JSON。"
        )
        raw = self.call(QUALITY_REVIEWER_PROMPT, prompt)
        report = self.parse_json_output(raw, self.name)

        # 验证报告结构
        required_keys = ["scores", "weighted_total", "issues", "highlights"]
        for key in required_keys:
            if key not in report:
                report[key] = [] if key in ("issues", "highlights") else (
                    {} if key == "scores" else 0.0
                )

        # 确保 scores 包含所有 5 个维度
        expected_dims = ["coherence", "conflict", "dialogue", "spatial", "arc", "density", "utilization"]
        for dim in expected_dims:
            if dim not in report["scores"]:
                w = 0.15 if dim in ("density",) else 0.10 if dim in ("utilization",) else 0.2
                report["scores"][dim] = {"score": 5, "weight": w, "comment": "未评分"}

        return report

    def review_with_kg(self, screenplay_yaml: str, phase1_output: dict = None) -> dict:
        """运行 LLM 评审 + 尝试 KG 结构校验"""
        report = self.review(screenplay_yaml)

        # 尝试 KG 校验（Neo4j 可能不可用）
        try:
            from backend.kg.queries import KGQueries
            kg = KGQueries()
            kg_checks = kg.run_all_checks()
            kg.close()
            report["kg_checks"] = kg_checks
        except Exception:
            report["kg_checks"] = {"error": "Neo4j 不可用，跳过 KG 结构校验"}

        return report
