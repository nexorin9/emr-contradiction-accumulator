"""
Tests for risk scoring model
"""
import pytest
from src.core.risk_scoring import RiskScorer, create_scorer
from src.models import Contradiction, ContradictionType


class TestRiskScorer:
    """测试风险评分器"""

    @pytest.fixture
    def scorer(self):
        return create_scorer()

    def test_base_score_temporal(self, scorer):
        """时间矛盾基础分数"""
        contra = Contradiction(
            id="contra1",
            type=ContradictionType.TEMPORAL,
            severity=3,
            explanation="test"
        )
        score = scorer.calculate_base_score(contra)
        assert 2.5 <= score <= 4.5

    def test_base_score_numerical(self, scorer):
        """数值矛盾基础分数"""
        contra = Contradiction(
            id="contra2",
            type=ContradictionType.NUMERICAL,
            severity=3,
            explanation="test"
        )
        score = scorer.calculate_base_score(contra)
        assert 3.5 <= score <= 5.5

    def test_base_score_logical(self, scorer):
        """逻辑矛盾基础分数"""
        contra = Contradiction(
            id="contra3",
            type=ContradictionType.LOGICAL,
            severity=3,
            explanation="test"
        )
        score = scorer.calculate_base_score(contra)
        assert 4.5 <= score <= 6.5

    def test_severity_weight(self, scorer):
        """严重程度权重"""
        contra_low = Contradiction(id="c1", type="TEMPORAL", severity=1, explanation="test")
        contra_high = Contradiction(id="c2", type="TEMPORAL", severity=5, explanation="test")

        score_low = scorer.calculate_base_score(contra_low)
        score_high = scorer.calculate_base_score(contra_high)

        assert score_high > score_low

    def test_path_length_score(self, scorer):
        """路径长度分数"""
        assert scorer.calculate_path_length_score(1) == 0.3
        assert scorer.calculate_path_length_score(5) == 1.5
        assert scorer.calculate_path_length_score(20) == 3.0  # 最多3分

    def test_impact_range_score(self, scorer):
        """影响范围分数"""
        assert scorer.calculate_impact_range_score(1) == 0.5
        assert scorer.calculate_impact_range_score(5) == 2.5
        assert scorer.calculate_impact_range_score(20) == 3.0  # 最多3分

    def test_contradiction_score(self, scorer):
        """单个矛盾综合评分"""
        contra = Contradiction(
            id="contra1",
            type=ContradictionType.TEMPORAL,
            severity=3,
            path=["e1", "e2", "e3"],
            explanation="test"
        )

        score = scorer.calculate_contradiction_score(contra, path_length=3, affected_count=2)
        assert 0 <= score <= 10

    def test_risk_score_no_contradictions(self, scorer):
        """无矛盾时的评分"""
        score = scorer.calculate_risk_score([])
        assert score == 0.0

    def test_risk_score_single_contradiction(self, scorer):
        """单个矛盾的总评分"""
        contra = Contradiction(
            id="contra1",
            type=ContradictionType.NUMERICAL,
            severity=3,
            explanation="test"
        )
        score = scorer.calculate_risk_score([contra])
        assert 0 <= score <= 10

    def test_risk_score_multiple_contradictions(self, scorer):
        """多个矛盾的总评分"""
        contra1 = Contradiction(
            id="c1",
            type=ContradictionType.TEMPORAL,
            severity=2,
            path=["e1"],
            explanation="test1"
        )
        contra2 = Contradiction(
            id="c2",
            type=ContradictionType.NUMERICAL,
            severity=4,
            path=["e2", "e3"],
            explanation="test2"
        )

        score = scorer.calculate_risk_score([contra1, contra2])
        # 应该高于单个最高分（数量加权）
        assert score > 4.0

    def test_get_risk_level(self, scorer):
        """获取风险等级"""
        assert scorer.get_risk_level(2.0) == "低"
        assert scorer.get_risk_level(3.5) == "中"
        assert scorer.get_risk_level(5.5) == "高"
        assert scorer.get_risk_level(8.0) == "极高"

    def test_get_risk_details(self, scorer):
        """获取风险详情"""
        contra1 = Contradiction(
            id="c1",
            type=ContradictionType.TEMPORAL,
            severity=3,
            path=["e1"],
            explanation="test1"
        )
        contra2 = Contradiction(
            id="c2",
            type=ContradictionType.NUMERICAL,
            severity=4,
            path=["e2"],
            explanation="test2"
        )

        details = scorer.get_risk_details([contra1, contra2])

        assert details["total_contradictions"] == 2
        assert "risk_level" in details
        assert "contradiction_breakdown" in details
        assert "top_contradictions" in details

    def test_analyze_risk(self, scorer):
        """分析风险"""
        from src.models import AnalysisReport

        report = AnalysisReport(
            patient_id="P001",
            document_count=1,
            contradiction_count=1
        )

        report = scorer.analyze_risk(report)
        assert report.risk_score >= 0

    def test_severity_distribution(self, scorer):
        """严重程度分布"""
        contra1 = Contradiction(id="c1", type="TEMPORAL", severity=1, explanation="test")
        contra2 = Contradiction(id="c2", type="NUMERICAL", severity=3, explanation="test")
        contra3 = Contradiction(id="c3", type="LOGICAL", severity=5, explanation="test")

        details = scorer.get_risk_details([contra1, contra2, contra3])

        assert details["severity_distribution"]["low_severity_count"] == 1
        assert details["severity_distribution"]["medium_severity_count"] == 1
        assert details["severity_distribution"]["high_severity_count"] == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
