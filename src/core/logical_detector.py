"""
Logical contradiction detector
逻辑矛盾检测器：检测诊断-症状-检查-治疗的逻辑链不一致
"""
import re
from typing import List, Dict, Any, Optional, Set
from src.models import Document, DocumentType, Event, Contradiction, ContradictionType
from src.utils.logger import get_logger

logger = get_logger(__name__)


# 医学知识库 - 症状与诊断的关联
SYMPTOM_DIAGNOSIS_MAP = {
    "胸痛": {
        "cardiac": ["急性心肌梗死", "心绞痛", "心肌炎", "心包炎"],
        "pulmonary": ["肺栓塞", "气胸", "肺炎"],
        "other": ["胃食管反流", "肋软骨炎", "带状疱疹"]
    },
    "发热": {
        "infectious": ["肺炎", "支气管炎", "尿路感染", "流感"],
        "inflammatory": ["风湿热", "系统性红斑狼疮"],
        "other": ["肿瘤", "药物热"]
    },
    "呼吸困难": {
        "cardiac": ["心力衰竭", "心包积液"],
        "pulmonary": ["哮喘", "COPD", "肺栓塞", "肺炎"]
    },
    "头晕": {
        "cardiovascular": ["心律失常", "低血压", "脑供血不足"],
        "neurological": ["脑卒中", "颈椎病", "偏头痛"]
    },
    "乏力": {
        "anemia": ["缺铁性贫血", "再生障碍性贫血"],
        "cardiac": ["心力衰竭", "心肌病"],
        "endocrine": ["甲状腺功能减退", "肾上腺皮质功能减退"]
    }
}

# 检查与诊断的关联
EXAM_DIAGNOSIS_MAP = {
    "心电图": {
        "acute_mi": ["ST段抬高", "病理性Q波", "T波倒置"],
        "arrhythmia": ["房颤", "室早", "室速"],
        "normal": ["未见明显异常"]
    },
    "心肌酶": {
        "acute_mi": ["CK-MB升高", "肌钙蛋白升高"],
        "normal": ["正常"]
    },
    "胸部CT": {
        "pneumonia": ["肺实变", "磨玻璃影"],
        "pulmonary_embolism": ["肺动脉充盈缺损"],
        "pneumothorax": ["脏层胸膜线消失"]
    },
    "超声心动图": {
        "cardiomyopathy": ["LVEF降低", "室壁运动异常"],
        "pericardial_effusion": ["心包积液"]
    }
}


class LogicalDetector:
    """逻辑矛盾检测器"""

    def __init__(self):
        """初始化检测器"""

    def extract_diagnosis(self, text: str) -> List[str]:
        """
        从文本中提取诊断

        Args:
            text: 输入文本

        Returns:
            诊断列表
        """
        diagnoses = []

        # 诊断模式
        patterns = [
            r'诊断[：:\s]*([^\n。]+)',
            r'最终诊断[：:\s]*([^\n。]+)',
        ]

        for pattern in patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                # 分割多个诊断
                diag_list = re.split('[，,；;]', match)
                for diag in diag_list:
                    diag = diag.strip()
                    if diag and len(diag) > 1:
                        diagnoses.append(diag)

        return diagnoses

    def extract_symptoms(self, text: str) -> List[str]:
        """
        从文本中提取症状

        Args:
            text: 输入文本

        Returns:
            症状列表
        """
        symptoms = []

        # 在主诉、现病史中查找症状
        key_sections = ['主诉', '现病史', '既往史', '症状']

        for section in key_sections:
            if section in text:
                section_text = text.split(section)[1].split('。')[0] if '。' in text.split(section)[1] else text.split(section)[1]
                for symptom in SYMPTOM_DIAGNOSIS_MAP.keys():
                    if symptom in section_text:
                        symptoms.append(symptom)

        # 直接从全文查找常见症状
        for symptom in SYMPTOM_DIAGNOSIS_MAP.keys():
            if symptom in text:
                symptoms.append(symptom)

        return list(set(symptoms))  # 去重

    def extract_exams(self, text: str) -> List[str]:
        """
        从文本中提取检查项目

        Args:
            text: 输入文本

        Returns:
            检查项目列表
        """
        exams = []

        exam_keywords = ['心电图', '胸部CT', '胸部X线', '超声心动图', '心肌酶', '血常规', '尿常规']

        for exam in exam_keywords:
            if exam in text:
                exams.append(exam)

        return exams

    def extract_exam_results(self, text: str) -> Dict[str, List[str]]:
        """
        从文本中提取检查结果

        Args:
            text: 输入文本

        Returns:
            检查结果字典 {检查: [结果]}
        """
        results = {}

        # 心电图结果
        ecg_patterns = [
            (r'心电图[：:\s]*([^\n。]+)', '心电图'),
            (r'ECG[：:\s]*([^\n。]+)', '心电图'),
            (r'CK-MB[：:\s]*([^\n。]+)', '心肌酶'),
            (r'肌钙蛋白[：:\s]*([^\n。]+)', '心肌酶'),
        ]

        for pattern, exam_name in ecg_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                if exam_name not in results:
                    results[exam_name] = []
                results[exam_name].append(match)

        return results

    def check_symptom_diagnosis_consistency(self, symptoms: List[str], diagnoses: List[str]) -> List[Contradiction]:
        """
        检查症状-诊断一致性

        Args:
            symptoms: 症状列表
            diagnoses: 诊断列表

        Returns:
            Contradiction 列表
        """
        contradictions = []

        for symptom in symptoms:
            if symptom not in SYMPTOM_DIAGNOSIS_MAP:
                continue

            expert_diagnoses = SYMPTOM_DIAGNOSIS_MAP[symptom]

            for diagnosed in diagnoses:
                # 检查诊断是否在症状的常见诊断中
                found = False
                for category, diag_list in expert_diagnoses.items():
                    if diagnosed in diag_list:
                        found = True
                        break

                if not found:
                    # 症状与诊断不匹配
                    contradictions.append(Contradiction(
                        id=f"LOGIC_SYMPTOM:{symptom}:{diagnosed[:10]}",
                        type=ContradictionType.LOGICAL,
                        severity=3,
                        path=["症状", "诊断"],
                        explanation=f"症状'{symptom}'与诊断'{diagnosed}'逻辑关联性弱",
                        impact_score=3.5
                    ))

        return contradictions

    def check_exam_diagnosis_consistency(self, exams: List[str], exam_results: Dict[str, List[str]], diagnoses: List[str]) -> List[Contradiction]:
        """
        检查检查-诊断一致性

        Args:
            exams: 检查项目列表
            exam_results: 检查结果
            diagnoses: 诊断列表

        Returns:
            Contradiction 列表
        """
        contradictions = []

        for exam in exams:
            if exam not in EXAM_DIAGNOSIS_MAP:
                continue

            expected_findings = EXAM_DIAGNOSIS_MAP[exam]

            for diagnosis in diagnoses:
                for finding_category, findings in expected_findings.items():
                    # 检查是否有典型表现
                    for finding in findings:
                        found_in_results = False
                        if exam in exam_results:
                            for result in exam_results[exam]:
                                if finding in result:
                                    found_in_results = True
                                    break

                        # 如果诊断支持此检查类型但未找到典型表现
                        if not found_in_results and not findings == ['正常']:
                            # 不一定是矛盾，仅作为提示
                            pass

        return contradictions

    def check_treatment_diagnosis_consistency(self, treatment_text: str, diagnoses: List[str]) -> List[Contradiction]:
        """
        检查治疗-诊断一致性

        Args:
            treatment_text: 治疗文本
            diagnoses: 诊断列表

        Returns:
            Contradiction 列表
        """
        contradictions = []

        # 治疗关键词
        treatments = {
            '降压': ['高血压', '高血压危象'],
            '降糖': ['糖尿病'],
            '抗感染': ['肺炎', '支气管炎', '尿路感染'],
            '抗凝': ['肺栓塞', '心房颤动'],
            '扩冠': ['心绞痛', '急性心肌梗死'],
            '利尿': ['心力衰竭', '肝硬化腹水'],
        }

        for treatment, related_diagnoses in treatments.items():
            if treatment in treatment_text:
                for diagnosis in diagnoses:
                    if diagnosis not in related_diagnoses:
                        # 治疗与诊断不匹配
                        contradictions.append(Contradiction(
                            id=f"LOGIC_TREAT:{treatment}:{diagnosis[:10]}",
                            type=ContradictionType.LOGICAL,
                            severity=3,
                            path=["诊断", "治疗"],
                            explanation=f"治疗'{treatment}'与诊断'{diagnosis}'不匹配",
                            impact_score=4.0
                        ))

        return contradictions

    def detect_logical_contradiction(self, doc: Document) -> List[Contradiction]:
        """
        检测单个文档的逻辑矛盾

        Args:
            doc: 病历文档

        Returns:
            Contradiction 列表
        """
        contradictions = []
        text = doc.content

        # 提取关键信息
        diagnoses = self.extract_diagnosis(text)
        symptoms = self.extract_symptoms(text)
        exams = self.extract_exams(text)
        exam_results = self.extract_exam_results(text)

        # 检查症状-诊断一致性
        if symptoms and diagnoses:
            contra = self.check_symptom_diagnosis_consistency(symptoms, diagnoses)
            contradictions.extend(contra)

        # 检查检查-诊断一致性
        if exams and diagnoses:
            contra = self.check_exam_diagnosis_consistency(exams, exam_results, diagnoses)
            contradictions.extend(contra)

        return contradictions

    def detect_contradiction_with_document_pairs(self, docs: List[Document]) -> List[Contradiction]:
        """
        通过文档对检测逻辑矛盾（跨文档）

        Args:
            docs: 文档列表

        Returns:
            Contradiction 列表
        """
        contradictions = []

        # 分类文档
        emp_docs = [d for d in docs if d.type == DocumentType.EMP]
        order_docs = [d for d in docs if '医嘱' in d.type.value or 'order' in d.type.value.lower()]

        # 检查治疗-诊断一致性
        for emp in emp_docs:
            diagnoses = self.extract_diagnosis(emp.content)
            if not diagnoses:
                continue

            for order in order_docs:
                order_text = order.content
                contra = self.check_treatment_diagnosis_consistency(order_text, diagnoses)
                contradictions.extend(contra)

        return contradictions

    def analyze_document(self, doc: Document, order_docs: List[Document] = None) -> List[Contradiction]:
        """
        分析单个文档的逻辑矛盾

        Args:
            doc: 病历文档
            order_docs: 医嘱文档列表

        Returns:
            Contradiction 列表
        """
        contradictions = []

        # 单文档检测
        contra = self.detect_logical_contradiction(doc)
        contradictions.extend(contra)

        # 跨文档检测
        if order_docs:
            contra = self.detect_contradiction_with_document_pairs([doc] + order_docs)
            contradictions.extend(contra)

        return contradictions

    def analyze_documents(self, docs: List[Document], order_docs: List[Document] = None) -> List[Contradiction]:
        """
        分析多个文档的逻辑矛盾

        Args:
            docs: 病历文档列表
            order_docs: 医嘱文档列表

        Returns:
            Contradiction 列表
        """
        all_contradictions = []

        for doc in docs:
            contradictions = self.analyze_document(doc, order_docs)
            all_contradictions.extend(contradictions)

        return all_contradictions


def create_detector() -> LogicalDetector:
    """创建检测器实例"""
    return LogicalDetector()


if __name__ == "__main__":
    # 示例使用
    detector = create_detector()

    # 测试文本
    test_text = """
    主诉：发热3天，咳嗽2天。

    诊断：急性心肌梗死

    现病史：患者3天前无明显诱因出现发热，体温最高38.5℃，伴咳嗽、咳痰。

    体格检查：双肺呼吸音粗，未闻及明显干湿性啰音。

    辅助检查：心电图：ST段抬高。
    """

    from src.models import Document, DocumentType

    doc = Document(
        id="test_doc1",
        type=DocumentType.EMP,
        patient_id="P001",
        content=test_text
    )

    order_text = "医嘱：头孢曲松静滴，QD"

    results = detector.analyze_document(doc)
    print(f"发现 {len(results)} 个逻辑矛盾:")
    for contra in results:
        print(f"  - {contra.explanation}")
