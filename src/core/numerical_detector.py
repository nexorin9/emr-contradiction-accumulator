"""
Numerical contradiction detector
数值矛盾检测器：检测数值逻辑不一致（如'血压180/110'但'医嘱降压药未加量'）
"""
import re
from typing import List, Dict, Any, Optional, Tuple
from src.models import Document, DocumentType, Event, Contradiction, ContradictionType
from src.utils.logger import get_logger

logger = get_logger(__name__)


# 医学参考值范围
REFERENCE_RANGES = {
    'systolic_bp': {'min': 90, 'max': 140, 'high': 140, 'critical': 180},  # 收缩压
    'diastolic_bp': {'min': 60, 'max': 90, 'high': 90, 'critical': 110},   # 舒张压
    'temperature': {'min': 36.0, 'max': 37.3, 'high': 37.3, 'fever': 38.0},  # 体温
    'heart_rate': {'min': 60, 'max': 100, 'high': 100, 'critical': 120},     # 心率
    'respiratory_rate': {'min': 16, 'max': 24, 'high': 24},                   # 呼吸频率
    'glucose': {'min': 3.9, 'max': 6.1, 'high': 6.1, 'critical': 11.1},      # 血糖
    'creatinine': {'min': 0.6, 'max': 1.1, 'high': 1.1},                     # 肌酐
    'bun': {'min': 3.2, 'max': 7.1, 'high': 7.1},                            # 尿素氮
}


class NumericalDetector:
    """数值矛盾检测器"""

    def __init__(self):
        """初始化检测器"""
        # 血压模式
        self.bp_pattern = re.compile(r'(?:血压|BP)[：:\s]*([\d.]+)[/\/]([\d.]+)')
        # 体温模式
        self.temp_pattern = re.compile(r'(?:体温|温度)[：:\s]*([0-9.]+)\s*(?:℃|度)?')
        # 心率模式
        self.hr_pattern = re.compile(r'(?:心率|HR)[：:\s]*([\d.]+)')
        # 其他数值模式
        self.number_pattern = re.compile(r'([\d.]+)\s*(?:mmHg|ml|g|L|%|次|分钟|小时|天|℃|度)?')

    def extract_blood_pressure(self, text: str) -> Optional[Tuple[float, float]]:
        """
        从文本中提取血压值

        Args:
            text: 输入文本

        Returns:
            (收缩压, 舒张压) 元组，None表示未找到
        """
        match = self.bp_pattern.search(text)
        if match:
            sbp = float(match.group(1))
            dbp = float(match.group(2))
            return sbp, dbp
        return None

    def extract_temperature(self, text: str) -> Optional[float]:
        """
        从文本中提取体温值

        Args:
            text: 输入文本

        Returns:
            体温值（摄氏度），None表示未找到
        """
        match = self.temp_pattern.search(text)
        if match:
            return float(match.group(1))
        return None

    def extract_heart_rate(self, text: str) -> Optional[float]:
        """
        从文本中提取心率值

        Args:
            text: 输入文本

        Returns:
            心率值（bpm），None表示未找到
        """
        match = self.hr_pattern.search(text)
        if match:
            return float(match.group(1))
        return None

    def extract_all_vitals(self, text: str) -> Dict[str, float]:
        """
        从文本中提取所有生命体征

        Args:
            text: 输入文本

        Returns:
            生命体征字典
        """
        vitals = {}

        bp = self.extract_blood_pressure(text)
        if bp:
            vitals['systolic_bp'] = bp[0]
            vitals['diastolic_bp'] = bp[1]
            vitals['mean_bp'] = (bp[0] + 2 * bp[1]) / 3  # 平均动脉压

        temp = self.extract_temperature(text)
        if temp:
            vitals['temperature'] = temp

        hr = self.extract_heart_rate(text)
        if hr:
            vitals['heart_rate'] = hr

        return vitals

    def check_bp_contradiction(self, bp: Tuple[float, float],医嘱_text: str) -> Optional[Contradiction]:
        """
        检查血压-医嘱矛盾

        Args:
            bp: (收缩压, 舒张压)
            医嘱_text: 医嘱文本

        Returns:
            Contradiction 对象，None表示无矛盾
        """
        sbp, dbp = bp

        # 检查是否在正常范围
        if sbp < 140 and dbp < 90:
            return None  # 血压正常

        # 检查医嘱是否匹配
        if sbp >= 180 or dbp >= 110:  # 高血压危象
            if '降压' not in 医嘱_text and '硝普钠' not in 医嘱_text and '拉贝洛尔' not in 医嘱_text:
                return Contradiction(
                    id="NUM_BP_HIGH",
                    type=ContradictionType.NUMERICAL,
                    severity=5,
                    path=["医嘱"],
                    explanation=f"血压{sbp}/{dbp}mmHg（高血压危象），但医嘱未见紧急降压处理",
                    impact_score=8.0
                )
        elif sbp >= 140 or dbp >= 90:  # 高血压
            if '降压' not in 医嘱_text:
                return Contradiction(
                    id="NUM_BP_ELEVATED",
                    type=ContradictionType.NUMERICAL,
                    severity=3,
                    path=["医嘱"],
                    explanation=f"血压{sbp}/{dbp}mmHg（高血压），但医嘱未见降压药物",
                    impact_score=4.5
                )

        return None

    def check_temperature_contradiction(self, temp: float, 医嘱_text: str) -> Optional[Contradiction]:
        """
        检查体温-医嘱矛盾

        Args:
            temp: 体温值
            医嘱_text: 医嘱文本

        Returns:
            Contradiction 对象，None表示无矛盾
        """
        if temp < 38.0:
            return None  # 无发热

        # 发热但无退烧医嘱
        if '退烧' not in 医嘱_text and '降温' not in 医嘱_text and '冰袋' not in 医嘱_text:
            return Contradiction(
                id="NUM_TEMP_FEVER",
                type=ContradictionType.NUMERICAL,
                severity=3,
                path=["医嘱"],
                explanation=f"体温{temp}℃（发热），但医嘱未见退烧处理",
                impact_score=4.0
            )

        return None

    def check_hr_contradiction(self, hr: float, 医嘱_text: str) -> Optional[Contradiction]:
        """
        检查心率-医嘱矛盾

        Args:
            hr: 心率值
            医嘱_text: 医嘱文本

        Returns:
            Contradiction 对象，None表示无矛盾
        """
        if 60 <= hr <= 100:
            return None  # 心率正常

        if hr > 100:  # 心动过速
            if '减慢心率' not in 医嘱_text and '美托洛尔' not in 医嘱_text and '艾司洛尔' not in 医嘱_text:
                return Contradiction(
                    id="NUM_HR_TACHY",
                    type=ContradictionType.NUMERICAL,
                    severity=3,
                    path=["医嘱"],
                    explanation=f"心率{hr}bpm（心动过速），但医嘱未见减慢心率处理",
                    impact_score=4.5
                )

        return None

    def extract_medication_from_order(self, text: str) -> List[str]:
        """
        从医嘱文本中提取药物名称

        Args:
            text: 医嘱文本

        Returns:
            药物名称列表
        """
        medications = []

        # 常见降压药
        antihypertensives = ['硝普钠', '拉贝洛尔', '乌拉地尔', '尼卡地平', '硝酸甘油',
                            '培哆利', '氨氯地平', '贝 evidol', '美托洛尔', '卡维地洛']

        for med in antihypertensives:
            if med in text:
                medications.append(med)

        return medications

    def detect_numerical_contradiction(self, doc: Document, study_text: str = "") -> List[Contradiction]:
        """
        检测文档中的数值矛盾

        Args:
            doc: 病历文档
            study_text: 用于对比的文本（如医嘱）

        Returns:
            Contradiction 列表
        """
        contradictions = []
        text = doc.content + " " + study_text

        # 检查血压矛盾
        bp = self.extract_blood_pressure(text)
        if bp:
            contra = self.check_bp_contradiction(bp, study_text)
            if contra:
                contradictions.append(contra)

        # 检查体温矛盾
        temp = self.extract_temperature(text)
        if temp:
            contra = self.check_temperature_contradiction(temp, study_text)
            if contra:
                contradictions.append(contra)

        # 检查心率矛盾
        hr = self.extract_heart_rate(text)
        if hr:
            contra = self.check_hr_contradiction(hr, study_text)
            if contra:
                contradictions.append(contra)

        return contradictions

    def detect_contradiction_with_document_pairs(self, docs: List[Document]) -> List[Contradiction]:
        """
        通过文档对检测数值矛盾（跨文档）

        Args:
            docs: 文档列表

        Returns:
            Contradiction 列表
        """
        contradictions = []

        # 分类文档
        emp_docs = [d for d in docs if d.type == DocumentType.EMP]
        order_docs = [d for d in docs if '医嘱' in d.type.value or 'order' in d.type.value.lower()]

        for emp in emp_docs:
            vitals = self.extract_all_vitals(emp.content)
            if not vitals:
                continue

            for order in order_docs:
                order_text = order.content
                contra = self.detect_numerical_contradiction(emp, order_text)
                contradictions.extend(contra)

        return contradictions

    def analyze_document(self, doc: Document, study_docs: List[Document] = None) -> List[Contradiction]:
        """
        分析单个文档的数值矛盾

        Args:
            doc: 病历文档
            study_docs: 待研究的文档列表（如医嘱）

        Returns:
            Contradiction 列表
        """
        contradictions = []

        study_text = ""
        if study_docs:
            study_text = " ".join([d.content for d in study_docs])

        contra = self.detect_numerical_contradiction(doc, study_text)
        contradictions.extend(contra)

        return contradictions

    def analyze_documents(self, docs: List[Document], study_docs: List[Document] = None) -> List[Contradiction]:
        """
        分析多个文档的数值矛盾

        Args:
            docs: 病历文档列表
            study_docs: 待研究的文档列表

        Returns:
            Contradiction 列表
        """
        all_contradictions = []

        for doc in docs:
            contradictions = self.analyze_document(doc, study_docs)
            all_contradictions.extend(contradictions)

        return all_contradictions


def create_detector() -> NumericalDetector:
    """创建检测器实例"""
    return NumericalDetector()


if __name__ == "__main__":
    # 示例使用
    detector = create_detector()

    # 测试文本
    test_text = """
    患者血压：180/110mmHg
    体温：38.5℃
    心率：110bpm
    """

    from src.models import Document, DocumentType

    doc = Document(
        id="test_doc1",
        type=DocumentType.EMP,
        patient_id="P001",
        content=test_text
    )

    order_text = "医嘱： observational，观察生命体征"

    results = detector.detect_numerical_contradiction(doc, order_text)
    print(f"发现 {len(results)} 个数值矛盾:")
    for contra in results:
        print(f"  - {contra.explanation}")
