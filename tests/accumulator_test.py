"""
Tests for accumulator
"""
import pytest
import json
import tempfile
import os
from src.core.accumulator import ContradictionAccumulator, create_accumulator
from src.models import Contradiction, ContradictionType


class TestContradictionAccumulator:
    """测试矛盾累积器"""

    @pytest.fixture
    def accumulator(self):
        return create_accumulator()

    def test_load_from_dict(self, accumulator):
        """从字典加载"""
        data = {
            "documents": [
                {
                    "id": "doc1",
                    "type": "EMP",
                    "patient_id": "P001",
                    "content": "主诉：发热3天"
                }
            ]
        }
        docs = accumulator.load_emr_data(data)
        assert len(docs) == 1
        assert docs[0].id == "doc1"

    def test_load_from_list(self, accumulator):
        """从列表加载"""
        from src.models import Document, DocumentType
        docs = accumulator.load_emr_data([
            Document(id="doc1", type=DocumentType.EMP, patient_id="P001", content="test")
        ])
        assert len(docs) == 1

    def test_analyze_document(self, accumulator):
        """分析单个文档"""
        from src.models import Document, DocumentType

        doc = Document(
            id="doc1",
            type=DocumentType.EMP,
            patient_id="P001",
            content="主诉：发热3天。体温：38.5℃"
        )

        report = accumulator.analyze_document(doc)
        assert report.patient_id == "P001"
        assert report.document_count == 1

    def test_analyze_documents(self, accumulator):
        """批量分析"""
        from src.models import Document, DocumentType

        docs = [
            Document(id="doc1", type=DocumentType.EMP, patient_id="P001", content="主诉：发热"),
            Document(id="doc2", type=DocumentType.NURSING, patient_id="P001", content="体温：38.5"),
        ]

        reports = accumulator.analyze_documents(docs)
        assert len(reports) == 2

    def test_accumulate_contradictions(self, accumulator):
        """累积矛盾"""
        from src.models import AnalysisReport, Contradiction, ContradictionType

        reports = [
            AnalysisReport(
                patient_id="P001",
                document_count=1,
                contradiction_count=1,
                contradictions=[
                    Contradiction(
                        id="c1",
                        type=ContradictionType.TEMPORAL,
                        severity=3,
                        path=["doc1"],
                        explanation="时间矛盾测试1",
                        impact_score=4.5
                    )
                ]
            ),
            AnalysisReport(
                patient_id="P002",
                document_count=1,
                contradiction_count=2,
                contradictions=[
                    Contradiction(
                        id="c2",
                        type=ContradictionType.NUMERICAL,
                        severity=4,
                        path=["doc2"],
                        explanation="数值矛盾测试1",
                        impact_score=5.0
                    ),
                    Contradiction(
                        id="c3",
                        type=ContradictionType.LOGICAL,
                        severity=3,
                        path=["doc3"],
                        explanation="逻辑矛盾测试1",
                        impact_score=4.0
                    )
                ]
            )
        ]

        combined = accumulator.accumulate_contradictions(reports)
        assert combined.contradiction_count == 3
        assert len(combined.contradictions) == 3

    def test_generate_report_json(self, accumulator):
        """生成JSON报告"""
        from src.models import AnalysisReport, DocumentType

        report = AnalysisReport(
            patient_id="P001",
            document_count=1,
            contradiction_count=1,
            contradictions=[
                Contradiction(
                    id="c1",
                    type=ContradictionType.TEMPORAL,
                    severity=3,
                    explanation="测试矛盾"
                )
            ],
            risk_score=5.5
        )

        result = accumulator.generate_report(report, output_format="json")
        assert "patient_id" in result
        assert "contradictions" in result
        assert len(result["contradictions"]) == 1

    def test_generate_report_text(self, accumulator):
        """生成文本报告"""
        from src.models import AnalysisReport

        report = AnalysisReport(
            patient_id="P001",
            document_count=1,
            contradiction_count=0,
            risk_score=0.0
        )

        result = accumulator.generate_report(report, output_format="text")
        assert "病历矛盾累积器分析报告" in result
        assert "患者ID: P001" in result

    def test_generate_report_markdown(self, accumulator):
        """生成Markdown报告"""
        from src.models import AnalysisReport

        report = AnalysisReport(
            patient_id="P001",
            document_count=1,
            contradiction_count=0,
            risk_score=0.0
        )

        result = accumulator.generate_report(report, output_format="markdown")
        assert "# 病历矛盾累积器分析报告" in result
        assert "**患者ID**: P001" in result


class TestFileProcessing:
    """文件处理测试"""

    def test_analyze_file_json(self):
        """分析JSON文件"""
        accumulator = create_accumulator()

        # 创建临时JSON文件
        data = {
            "documents": [
                {
                    "id": "doc1",
                    "type": "EMP",
                    "patient_id": "P001",
                    "content": "主诉：发热3天"
                }
            ]
        }

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False)
            temp_file = f.name

        try:
            result = accumulator.analyze_file(temp_file)
            assert "patient_id" in result
        finally:
            os.unlink(temp_file)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
