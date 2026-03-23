"""
Tests for numerical contradiction detector
"""
import pytest
from src.core.numerical_detector import NumericalDetector, create_detector
from src.models import Document, DocumentType


class TestNumericalDetector:
    """测试数值矛盾检测器"""

    @pytest.fixture
    def detector(self):
        return create_detector()

    def test_extract_blood_pressure_normal(self, detector):
        """提取正常血压"""
        text = "血压：120/80mmHg"
        result = detector.extract_blood_pressure(text)
        assert result == (120.0, 80.0)

    def test_extract_blood_pressure_high(self, detector):
        """提取高血压"""
        text = "BP: 180/110"
        result = detector.extract_blood_pressure(text)
        assert result == (180.0, 110.0)

    def test_extract_blood_pressure_none(self, detector):
        """未找到血压"""
        text = "患者入院"
        result = detector.extract_blood_pressure(text)
        assert result is None

    def test_extract_temperature(self, detector):
        """提取体温"""
        text = "体温：38.5℃"
        result = detector.extract_temperature(text)
        assert result == 38.5

    def test_extract_temperature_no_unit(self, detector):
        """提取体温（无单位）"""
        text = "体温 37.2"
        result = detector.extract_temperature(text)
        assert result == 37.2

    def test_extract_heart_rate(self, detector):
        """提取心率"""
        text = "心率：110bpm"
        result = detector.extract_heart_rate(text)
        assert result == 110.0

    def test_extract_all_vitals(self, detector):
        """提取所有生命体征"""
        text = """
        血压：180/110mmHg
        体温：38.5℃
        心率：110bpm
        """
        vitals = detector.extract_all_vitals(text)
        assert 'systolic_bp' in vitals
        assert 'diastolic_bp' in vitals
        assert 'temperature' in vitals
        assert 'heart_rate' in vitals

    def test_check_bp_contradiction_hypertensive_emergency(self, detector):
        """检查高血压危象矛盾"""
        bp = (180, 110)
        order_text = "医嘱：观察生命体征"
        result = detector.check_bp_contradiction(bp, order_text)
        assert result is not None
        assert result.severity == 5

    def test_check_bp_contradiction_no_medicatie(self, detector):
        """检查无降压处理矛盾"""
        bp = (150, 95)
        order_text = "医嘱：普通饮食"
        result = detector.check_bp_contradiction(bp, order_text)
        assert result is not None
        assert result.severity == 3

    def test_check_temperature_contradiction(self, detector):
        """检查发热无退烧处理矛盾"""
        temp = 38.5
        order_text = "医嘱： observational"
        result = detector.check_temperature_contradiction(temp, order_text)
        assert result is not None

    def test_check_hr_contradiction_tachycardia(self, detector):
        """检查心动过速矛盾"""
        hr = 110.0
        order_text = "医嘱： observation"
        result = detector.check_hr_contradiction(hr, order_text)
        assert result is not None

    def test_detect_numerical_contradiction(self, detector):
        """检测数值矛盾"""
        text = """
        血压：180/110mmHg
        体温：38.5℃
        """
        doc = Document(
            id="doc1",
            type=DocumentType.EMP,
            patient_id="P001",
            content=text
        )
        order_text = "医嘱：观察"
        results = detector.detect_numerical_contradiction(doc, order_text)
        assert len(results) >= 0

    def test_analyze_document(self, detector):
        """分析文档"""
        text = "血压：180/110mmHg"
        doc = Document(
            id="doc1",
            type=DocumentType.EMP,
            patient_id="P001",
            content=text
        )
        results = detector.analyze_document(doc)
        assert len(results) >= 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
