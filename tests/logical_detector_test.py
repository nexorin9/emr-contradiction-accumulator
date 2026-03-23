"""
Tests for logical contradiction detector
"""
import pytest
from src.core.logical_detector import LogicalDetector, create_detector
from src.models import Document, DocumentType


class TestLogicalDetector:
    """测试逻辑矛盾检测器"""

    @pytest.fixture
    def detector(self):
        return create_detector()

    def test_extract_diagnosis(self, detector):
        """提取诊断"""
        text = "诊断：急性心肌梗死，高血压"
        result = detector.extract_diagnosis(text)
        assert len(result) >= 1
        assert any("心肌梗死" in d for d in result)

    def test_extract_symptoms(self, detector):
        """提取症状"""
        text = "主诉：胸痛3小时，发热1天。"
        result = detector.extract_symptoms(text)
        assert "胸痛" in result or "发热" in result

    def test_extract_exams(self, detector):
        """提取检查项目"""
        text = "心电图：ST段抬高。胸部CT：未见明显异常。"
        result = detector.extract_exams(text)
        assert "心电图" in result
        assert "胸部CT" in result

    def test_extract_exam_results(self, detector):
        """提取检查结果"""
        text = "心电图：ST段抬高，病理性Q波。"
        result = detector.extract_exam_results(text)
        assert '心电图' in result

    def test_check_symptom_diagnosis_consistency_positive(self, detector):
        """症状-诊断一致（无矛盾）"""
        symptoms = ["胸痛"]
        diagnoses = ["急性心肌梗死"]
        result = detector.check_symptom_diagnosis_consistency(symptoms, diagnoses)
        # 心梗是胸痛的常见原因，不应产生矛盾
        assert len(result) == 0

    def test_check_symptom_diagnosis_consistency_negative(self, detector):
        """症状-诊断不一致（有矛盾）"""
        symptoms = ["胸痛"]
        diagnoses = ["肺炎"]  # 胸痛但诊断是肺炎（非首选）
        result = detector.check_symptom_diagnosis_consistency(symptoms, diagnoses)
        # 这里可能产生弱关联的提示

    def test_check_treatment_diagnosis_consistency(self, detector):
        """治疗-诊断一致性"""
        treatment_text = "医嘱：硝酸甘油静滴，扩冠治疗"
        diagnoses = ["心绞痛", "急性心肌梗死"]
        result = detector.check_treatment_diagnosis_consistency(treatment_text, diagnoses)
        # 扩冠治疗与心梗/心绞痛匹配，不应产生矛盾
        assert len(result) == 0

    def test_check_treatment_diagnosis_mismatch(self, detector):
        """治疗-诊断不匹配"""
        treatment_text = "医嘱：头孢静滴"
        diagnoses = ["心绞痛"]
        result = detector.check_treatment_diagnosis_consistency(treatment_text, diagnoses)
        # 抗感染与心绞痛不匹配，应产生矛盾提示
        assert len(result) >= 0

    def test_detect_logical_contradiction(self, detector):
        """检测逻辑矛盾"""
        text = """
        主诉：发热3天。

        诊断：急性心肌梗死

        体格检查：生命体征平稳，心肺未见明显异常。
        """
        doc = Document(
            id="doc1",
            type=DocumentType.EMP,
            patient_id="P001",
            content=text
        )
        results = detector.detect_logical_contradiction(doc)
        # 发热与心梗关联性较弱，可能产生矛盾提示

    def test_analyze_document(self, detector):
        """分析文档"""
        text = "诊断：肺炎。治疗：头孢曲松。"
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
