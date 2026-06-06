"""Agent ⑥ 测试：终审校验"""
import json
from unittest.mock import patch
from backend.agents.quality_reviewer import QualityReviewer

MOCK_REPORT = json.dumps({
    "scores": {
        "coherence": {"score": 8, "weight": 0.25, "comment": "人物一致"},
        "conflict": {"score": 7, "weight": 0.20, "comment": "冲突有效"},
        "dialogue": {"score": 8, "weight": 0.20, "comment": "对白自然"},
        "spatial": {"score": 6, "weight": 0.20, "comment": "站位基本合理"},
        "arc": {"score": 7, "weight": 0.15, "comment": "弧光完整"},
        "density": {"score": 7, "weight": 0.15, "comment": "对话数量充足"},
        "utilization": {"score": 8, "weight": 0.10, "comment": "原文利用率高"},
    },
    "weighted_total": 7.3,
    "issues": [
        {"location": "s2_3", "severity": "high", "dimension": "spatial",
         "description": "站位跳跃"},
    ],
    "highlights": [
        {"location": "s1_1", "description": "站位层次好"},
    ],
}, ensure_ascii=False)


class TestQualityReviewer:
    @patch("backend.agents.quality_reviewer.QualityReviewer.call")
    def test_review_returns_complete_report(self, mock_call):
        mock_call.return_value = MOCK_REPORT

        reviewer = QualityReviewer()
        result = reviewer.review("play:\n  title: Test\n")

        assert "scores" in result
        assert len(result["scores"]) == 7
        assert 7.0 <= result["weighted_total"] <= 8.0
        assert len(result["issues"]) >= 0
        assert len(result["highlights"]) >= 0

    @patch("backend.agents.quality_reviewer.QualityReviewer.call")
    def test_review_fills_missing_dimensions(self, mock_call):
        """LLM 漏掉某个维度时自动补全"""
        incomplete = json.dumps({
            "scores": {"coherence": {"score": 7, "weight": 0.25, "comment": "ok"}},
            "weighted_total": 7.0,
            "issues": [],
            "highlights": [],
        })
        mock_call.return_value = incomplete

        reviewer = QualityReviewer()
        result = reviewer.review("yaml content")

        # 缺失的 6 个维度应被自动补充
        assert len(result["scores"]) == 7
        assert result["scores"]["conflict"]["score"] == 5  # default

    @patch("backend.agents.quality_reviewer.QualityReviewer.call")
    def test_review_with_kg_fallback(self, mock_call):
        """KG 不可用时优雅降级"""
        mock_call.return_value = MOCK_REPORT

        reviewer = QualityReviewer()
        result = reviewer.review_with_kg("yaml content", None)

        assert "kg_checks" in result
        # 应该包含错误信息或查询结果
        assert isinstance(result["kg_checks"], dict)
