"""
Risk scoring model
风险评分模型：基于矛盾类型、传播长度、影响范围计算风险评分
"""
from typing import List, Dict, Any, Optional
from src.models import Contradiction, ContradictionType, AnalysisReport
from src.core.path_graph import ContradictionPathGraph
from src.utils.logger import get_logger

logger = get_logger(__name__)


class RiskScorer:
    """风险评分器"""

    # 基础评分规则
    BASE_SCORES = {
        ContradictionType.TEMPORAL: 3.0,
        ContradictionType.NUMERICAL: 4.0,
        ContradictionType.LOGICAL: 5.0,
        ContradictionType.SEMANTIC: 4.5,
    }

    # 严重程度权重
    SEVERITY_WEIGHTS = {
        1: 0.5,
        2: 0.7,
        3: 1.0,
        4: 1.3,
        5: 1.5,
    }

    def __init__(self):
        """初始化评分器"""

    def calculate_base_score(self, contradiction: Contradiction) -> float:
        """
        计算基础分数

        Args:
            contradiction: 矛盾对象

        Returns:
            基础分数
        """
        base = self.BASE_SCORES.get(contradiction.type, 3.0)
        severity_weight = self.SEVERITY_WEIGHTS.get(contradiction.severity, 1.0)
        return base * severity_weight

    def calculate_path_length_score(self, path_length: int) -> float:
        """
        计算路径长度分数

        Args:
            path_length: 路径长度

        Returns:
            分数（0-3）
        """
        # 路径越长，影响越大
        return min(path_length * 0.3, 3.0)

    def calculate_impact_range_score(self, affected_count: int) -> float:
        """
        计算影响范围分数

        Args:
            affected_count: 受影响的节点数量

        Returns:
            分数（0-3）
        """
        # 影响范围越大，分数越高
        return min(affected_count * 0.5, 3.0)

    def calculate_contradiction_score(self, contradiction: Contradiction,
                                      path_length: int = 1,
                                      affected_count: int = 0) -> float:
        """
        计算单个矛盾的综合评分

        Args:
            contradiction: 矛盾对象
            path_length: 传播路径长度
            affected_count: 受影响节点数量

        Returns:
            综合评分（0-10）
        """
        base_score = self.calculate_base_score(contradiction)
        path_score = self.calculate_path_length_score(path_length)
        impact_score = self.calculate_impact_range_score(affected_count)

        total = base_score + path_score + impact_score
        return min(total, 10.0)

    def calculate_risk_score(self, contradictions: List[Contradiction],
                             path_graph: ContradictionPathGraph = None) -> float:
        """
        计算整体风险评分

        Args:
            contradictions: 矛盾列表
            path_graph: 路径图（可选）

        Returns:
            综合风险评分（0-10）
        """
        if not contradictions:
            return 0.0

        # 计算每个矛盾的分数
        all_scores = []
        for contra in contradictions:
            path_length = len(contra.path) if contra.path else 1
            affected = 1  # 默认影响1个节点

            if path_graph and contra.id:
                # 从路径图获取影响范围
                try:
                    downstream = path_graph.get_downstream_nodes(contra.id)
                    affected = len(downstream) + 1
                except Exception:
                    pass

            score = self.calculate_contradiction_score(contra, path_length, affected)
            all_scores.append(score)

        # 综合评分方法：
        # 1. 如果只有一个矛盾，直接使用
        # 2. 如果有多个矛盾，使用最高分 + 矛盾数量加权
        if len(all_scores) == 1:
            return all_scores[0]

        max_score = max(all_scores)
        count_factor = min(len(all_scores) * 0.2, 1.0)  # 最多加1分
        total = max_score + count_factor

        return min(total, 10.0)

    def get_risk_level(self, score: float) -> str:
        """
        获取风险等级

        Args:
            score: 风险评分

        Returns:
            风险等级（低/中/高/极高）
        """
        if score < 3:
            return "低"
        elif score < 5:
            return "中"
        elif score < 7:
            return "高"
        else:
            return "极高"

    def get_risk_details(self, contradictions: List[Contradiction],
                         path_graph: ContradictionPathGraph = None) -> Dict[str, Any]:
        """
        获取详细风险信息

        Args:
            contradictions: 矛盾列表
            path_graph: 路径图（可选）

        Returns:
            包含风险详情的字典
        """
        if not contradictions:
            return {
                "total_contradictions": 0,
                "overall_risk_score": 0.0,
                "risk_level": "低",
                "max_severity": 0,
                "contradiction_breakdown": [],
                "top_contradictions": []
            }

        # 计算总分
        overall_score = self.calculate_risk_score(contradictions, path_graph)

        # 获取各类型矛盾数量
        type_counts = {}
        for contra in contradictions:
            type_name = contra.type.value
            type_counts[type_name] = type_counts.get(type_name, 0) + 1

        # 获取最高严重程度
        max_severity = max(contra.severity for contra in contradictions)

        # 排序矛盾（按分数降序）
        scored_contras = []
        for contra in contradictions:
            path_length = len(contra.path) if contra.path else 1
            scored = self.calculate_contradiction_score(contra, path_length)
            scored_contras.append((scored, contra))

        scored_contras.sort(key=lambda x: x[0], reverse=True)

        # 生成详情
        breakdown = [
            {
                "type": type_name,
                "count": count,
                "percentage": count / len(contradictions) * 100
            }
            for type_name, count in type_counts.items()
        ]

        top_contradictions = [
            {
                "id": contra.id,
                "type": contra.type.value,
                "severity": contra.severity,
                "score": round(score, 2),
                "explanation": contra.explanation[:50] + "..." if len(contra.explanation) > 50 else contra.explanation
            }
            for score, contra in scored_contras[:5]  # Top 5
        ]

        return {
            "total_contradictions": len(contradictions),
            "overall_risk_score": round(overall_score, 2),
            "risk_level": self.get_risk_level(overall_score),
            "max_severity": max_severity,
            "contradiction_breakdown": breakdown,
            "top_contradictions": top_contradictions,
            "severity_distribution": {
                "high_severity_count": sum(1 for c in contradictions if c.severity >= 4),
                "medium_severity_count": sum(1 for c in contradictions if c.severity == 3),
                "low_severity_count": sum(1 for c in contradictions if c.severity <= 2),
            }
        }

    def analyze_risk(self, report: AnalysisReport, path_graph: ContradictionPathGraph = None) -> AnalysisReport:
        """
        分析报告中的风险

        Args:
            report: 分析报告
            path_graph: 路径图（可选）

        Returns:
            更新后的报告
        """
        if not report.contradictions:
            report.risk_score = 0.0
            return report

        # 计算风险评分
        report.risk_score = self.calculate_risk_score(report.contradictions, path_graph)
        report.max_severity = max(c.severity for c in report.contradictions)

        # 添加风险详情到 metadata
        risk_details = self.get_risk_details(report.contradictions, path_graph)
        report.metadata["risk_details"] = risk_details

        return report


def create_scorer() -> RiskScorer:
    """创建评分器实例"""
    return RiskScorer()


if __name__ == "__main__":
    # 示例使用
    scorer = create_scorer()

    # 创建测试矛盾
    contra1 = Contradiction(
        id="contra1",
        type="TEMPORAL",
        severity=3,
        path=["event1", "event2"],
        explanation="主诉发热3天但体温单显示第1天体温正常",
        impact_score=4.5
    )

    contra2 = Contradiction(
        id="contra2",
        type="NUMERICAL",
        severity=4,
        path=["event3"],
        explanation="血压180/110但医嘱未调整降压药",
        impact_score=6.0
    )

    contradictions = [contra1, contra2]

    # 计算总分
    score = scorer.calculate_risk_score(contradictions)
    print(f"总风险评分: {score}")

    # 获取详细信息
    details = scorer.get_risk_details(contradictions)
    print(f"风险等级: {details['risk_level']}")
    print(f"矛盾 breakdown: {details['contradiction_breakdown']}")
