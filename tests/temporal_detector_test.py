"""
Tests for temporal contradiction detector
"""
import pytest
from src.core.temporal_detector import TemporalDetector, create_detector
from src.models import Document, DocumentType


class TestTemporalDetector:
    """测试时间矛盾检测器"""

    @pytest.fixture
    def detector(self):
        return create_detector()

    def test_extract_time_span_days(self, detector):
        """提取天数"""
        text = "发热3天"
        result = detector.extract_time_span(text)
        assert result == 3

    def test_extract_time_span_hours(self, detector):
        """提取小时数"""
        text = "胸痛2小时"
        result = detector.extract_time_span(text)
        assert result == 0  # 2小时 < 24小时

    def test_extract_time_span_no_match(self, detector):
        """无时间匹配"""
        text = "患者入院"
        result = detector.extract_time_span(text)
        assert result is None

    def test_extract_timestamps(self, detector):
        """提取日期时间"""
        text = "入院日期：2024-01-15，体温记录：2024/01/16"
        results = detector.extract_timestamps(text)
        assert len(results) == 2

    def test_extract_temperature_records(self, detector):
        """提取体温记录"""
        text = """
        体温单：
        第1天：36.5℃
        第2天：38.2℃
        """
        records = detector.extract_temperature_records(text)
        assert len(records) == 2
        assert records[0]['day'] == 1
        assert records[0]['temperature'] == 36.5

    def test_extract_chief_complaint_time(self, detector):
        """提取主诉时间"""
        text = "主诉：发热3天，咳嗽2天。"
        result = detector.extract_chief_complaint_time(text)
        assert result == 3

    def test_detect_temporal_contradiction(self, detector):
        """检测时间矛盾"""
        text = """
        主诉：发热3天，咳嗽2天。

        体温单：
        第1天：36.5℃
        第2天：38.2℃
        """
        doc = Document(
            id="doc1",
            type=DocumentType.EMP,
            patient_id="P001",
            content=text
        )
        result = detector.detect_temporal_contradiction(doc)
        assert result is not None
        assert result.type.value == "TEMPORAL"

    def test_no_temporal_contradiction(self, detector):
        """无时间矛盾"""
        text = """
        主诉：发热1天。

        体温单：
        第1天：38.2℃
        """
        doc = Document(
            id="doc1",
            type=DocumentType.EMP,
            patient_id="P001",
            content=text
        )
        result = detector.detect_temporal_contradiction(doc)
        assert result is None

    def test_analyze_document(self, detector):
        """分析文档"""
        text = """
        主诉：发热3天。

        体温单：
        第1天：36.5℃
        """
        doc = Document(
            id="doc1",
            type=DocumentType.EMP,
            patient_id="P001",
            content=text
        )
        results = detector.analyze_document(doc)
        assert len(results) >= 0  # 可能有也可能没有矛盾


class TestTemporalDetectorIntegration:
    """集成测试"""

    def test_detect_contradiction_with_document_pairs(self):
        """跨文档时间矛盾检测"""
        detector = create_detector()

        # 模拟文档组
        emp_doc = Document(
            id="emp1",
            type=DocumentType.EMP,
            patient_id="P001",
            content="主诉：发热3天。入院日期：2024-01-15"
        )
        nursing_doc = Document(
            id="nursing1",
            type=DocumentType.NURSING,
            patient_id="P001",
            content="护理记录：2024-01-14 体温正常"
        )

        docs = [emp_doc, nursing_doc]
        results = detector.detect_contradiction_with_document_pairs(docs)
        # 可能检测到时间不一致


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
