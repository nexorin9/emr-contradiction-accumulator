"""
Tests for data models
"""
import pytest
from datetime import datetime
from src.models import (
    Document, DocumentType,
    Event, Statement, Contradiction, ContradictionType,
    AnalysisReport
)


class TestDocumentModel:
    """测试 Document 模型"""

    def test_create_document(self):
        """创建文档"""
        doc = Document(
            id="doc1",
            type=DocumentType.EMP,
            patient_id="P001",
            content="患者主诉发热...",
            metadata={"source": "HIS"}
        )
        assert doc.id == "doc1"
        assert doc.type == DocumentType.EMP
        assert doc.content == "患者主诉发热..."

    def test_document_default_metadata(self):
        """默认 metadata 为空字典"""
        doc = Document(id="doc1", type=DocumentType.EMP, patient_id="P001", content="test")
        assert doc.metadata == {}


class TestEventModel:
    """测试 Event 模型"""

    def test_create_event(self):
        """创建事件"""
        event = Event(
            id="event1",
            type="diagnosis",
            description="诊断：急性心肌梗死",
            related_documents=["doc1", "doc2"]
        )
        assert event.id == "event1"
        assert event.type == "diagnosis"
        assert len(event.related_documents) == 2


class TestStatementModel:
    """测试 Statement 模型"""

    def test_create_statement(self):
        """创建陈述句"""
        stmt = Statement(
            id="stmt1",
            text="患者主诉发热3天",
            source_event="event1",
            confidence=0.95
        )
        assert stmt.text == "患者主诉发热3天"
        assert stmt.confidence == 0.95

    def test_statement_default_confidence(self):
        """默认 confidence 为 1.0"""
        stmt = Statement(id="stmt1", text="test")
        assert stmt.confidence == 1.0


class TestContradictionModel:
    """测试 Contradiction 模型"""

    def test_create_contradiction_temporal(self):
        """创建时间矛盾"""
        contra = Contradiction(
            id="contra1",
            type=ContradictionType.TEMPORAL,
            severity=3,
            path=["event1", "event2"],
            explanation="主诉发热3天但体温单显示第1天体温正常",
            impact_score=5.5
        )
        assert contra.type == ContradictionType.TEMPORAL
        assert contra.severity == 3
        assert contra.impact_score == 5.5

    def test_create_contradiction_numerical(self):
        """创建数值矛盾"""
        contra = Contradiction(
            id="contra2",
            type=ContradictionType.NUMERICAL,
            severity=4,
            explanation="血压180/110但医嘱未调整降压药"
        )
        assert contra.type == ContradictionType.NUMERICAL
        assert contra.severity == 4

    def test_create_contradiction_logical(self):
        """创建逻辑矛盾"""
        contra = Contradiction(
            id="contra3",
            type=ContradictionType.LOGICAL,
            severity=5,
            explanation="诊断心梗但无胸痛症状且心电图正常"
        )
        assert contra.type == ContradictionType.LOGICAL


class TestAnalysisReportModel:
    """测试 AnalysisReport 模型"""

    def test_create_report(self):
        """创建分析报告"""
        contra = Contradiction(
            id="contra1",
            type=ContradictionType.TEMPORAL,
            severity=3,
            explanation="测试矛盾"
        )
        report = AnalysisReport(
            patient_id="P001",
            document_count=5,
            contradiction_count=1,
            risk_score=6.5,
            contradictions=[contra]
        )
        assert report.patient_id == "P001"
        assert report.risk_score == 6.5
        assert len(report.contradictions) == 1

    def test_report_default_values(self):
        """报告默认值"""
        report = AnalysisReport(
            patient_id="P001",
            document_count=1,
            contradiction_count=0
        )
        assert report.risk_score == 0
        assert report.max_severity == 1
        assert len(report.contradictions) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
