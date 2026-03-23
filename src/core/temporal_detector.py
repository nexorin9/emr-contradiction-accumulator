"""
Temporal contradiction detector
时间矛盾检测器：检测病历中时间相关逻辑不一致（如'发热3天'但'第1天体温正常'）
"""
import re
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from src.models import Document, DocumentType, Event, Contradiction, ContradictionType
from src.utils import get_logger

logger = get_logger(__name__)


class TemporalDetector:
    """时间矛盾检测器"""

    def __init__(self):
        """初始化检测器"""
        # 时间表达式模式
        self.day_pattern = re.compile(r'(\d+)\s*天')
        self.hour_pattern = re.compile(r'(\d+)\s*小时')
        self.minute_pattern = re.compile(r'(\d+)\s*分钟')

        # 体温相关关键词
        self.temperature_keywords = ['体温', '温度', '发热', '发烧', '低热', '高热', '中度发热', '高热']

        # 主诉相关关键词
        self.chief_complaint_keywords = ['主诉', '主述', '诉']

    def extract_time_span(self, text: str) -> Optional[int]:
        """
        从文本中提取时间跨度（天数）

        Args:
            text: 输入文本

        Returns:
            提取的天数，None表示未找到
        """
        # 尝试匹配"X天"格式
        match = self.day_pattern.search(text)
        if match:
            return int(match.group(1))

        # 尝试匹配"X小时"格式（转换为天）
        match = self.hour_pattern.search(text)
        if match:
            hours = int(match.group(1))
            return hours // 24  # 简单转换

        return None

    def extract_timestamps(self, text: str) -> List[datetime]:
        """
        从文本中提取所有日期时间

        Args:
            text: 输入文本

        Returns:
            提取的日期时间列表
        """
        timestamps = []

        # 日期格式模式
        date_patterns = [
            r'(\d{4})-(\d{1,2})-(\d{1,2})',  # YYYY-MM-DD
            r'(\d{4})/(\d{1,2})/(\d{1,2})',  # YYYY/MM/DD
            r'(\d{4})\.(\d{1,2})\.(\d{1,2})',  # YYYY.MM.DD
        ]

        for pattern in date_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                try:
                    timestamp = datetime(int(match[0]), int(match[1]), int(match[2]))
                    timestamps.append(timestamp)
                except ValueError:
                    continue

        return timestamps

    def extract_temperature_records(self, text: str) -> List[Dict[str, Any]]:
        """
        从文本中提取体温记录

        Args:
            text: 输入文本

        Returns:
            体温记录列表 [{'day': int, 'temperature': float, 'text': str}]
        """
        records = []

        # 体温数值模式（匹配 "第X天：36.5℃" 或 "第1天:38.2℃" 格式）
        temp_pattern = re.compile(r'第(\d+)\s*天[:：]\s*([0-9.]+)\s*(?:℃|度)?')
        # 备用模式：匹配 "体温：36.5℃" 格式
        temp_pattern_alt = re.compile(r'(?:体温|温度)[:：]\s*([0-9.]+)\s*(?:℃|度)?')
        # 仅提取天数模式（用于没有温度的行）
        day_pattern = re.compile(r'第(\d+)\s*天')

        lines = text.split('\n')
        for line in lines:
            # 尝试匹配 "第X天：温度℃" 格式
            match = temp_pattern.search(line)
            if match:
                records.append({
                    'text': line,
                    'day': int(match.group(1)),
                    'temperature': float(match.group(2))
                })
                continue

            # 尝试匹配 "体温：温度℃" 格式
            temp_match = temp_pattern_alt.search(line)
            day_match = day_pattern.search(line)

            if temp_match or (day_match and any(kw in line for kw in self.temperature_keywords)):
                record = {'text': line}

                if temp_match:
                    record['temperature'] = float(temp_match.group(1))

                if day_match:
                    record['day'] = int(day_match.group(1))

                records.append(record)

        return records

    def extract_chief_complaint_time(self, text: str) -> Optional[int]:
        """
        从主诉中提取症状持续时间

        Args:
            text: 输入文本

        Returns:
            持续时间（天数），None表示未找到
        """
        # 尝试在主诉部分查找
        for pattern in self.chief_complaint_keywords:
            if pattern in text:
                # 提取主诉段落
                match = re.search(rf'{pattern}[:：]([^\n。]+)', text)
                if match:
                    return self.extract_time_span(match.group(1))

        # 直接从全文提取"X天"模式
        return self.extract_time_span(text)

    def detect_temporal_contradiction(self, doc: Document) -> Optional[Contradiction]:
        """
        检测单个文档中的时间矛盾

        Args:
            doc: 病历文档

        Returns:
            Contradiction 对象，None表示无矛盾
        """
        text = doc.content

        # 提取主诉时间
        complain_time = self.extract_chief_complaint_time(text)
        if complain_time is None:
            return None

        # 提取体温记录
        temp_records = self.extract_temperature_records(text)
        if not temp_records:
            return None

        # 检查矛盾：主诉"发热X天"但记录显示早期体温正常
        early_normal_temps = [r for r in temp_records if r.get('day', 1) <= 1 and r.get('temperature', 38) < 37.5]

        if early_normal_temps and complain_time >= 2:
            contradiction = Contradiction(
                id=f"TEMP:{doc.id}",
                type=ContradictionType.TEMPORAL,
                severity=3,
                path=[doc.id],
                explanation=f"主诉症状持续{complain_time}天，但体温单显示第1天体温正常(无发热记录)",
                impact_score=4.5
            )
            return contradiction

        return None

    def detect_contradiction_with_document_pairs(self, docs: List[Document]) -> List[Contradiction]:
        """
        通过文档对检测时间矛盾（跨文档）

        Args:
            docs: 文档列表

        Returns:
            Contradiction 列表
        """
        contradictions = []

        # 分类文档
        emp_docs = [d for d in docs if d.type == DocumentType.EMP]
        nursing_docs = [d for d in docs if d.type == DocumentType.NURSING]

        if not emp_docs or not nursing_docs:
            return contradictions

        # 检查主诉时间与护理记录时间是否一致
        for emp in emp_docs:
            main_time = self.extract_chief_complaint_time(emp.content)
            if main_time is None:
                continue

            for nursing in nursing_docs:
                nursing_time = self.extract_timestamps(nursing.content)
                if not nursing_time:
                    continue

                # 检查时间差
                emp_time = self.extract_timestamps(emp.content)
                if not emp_time:
                    continue

                # 计算最早记录时间与主诉时间差
                earliest_nursing = min(nursing_time)
                earliest_emp = min(emp_time)

                # 如果护理记录早于主诉记录的"症状开始时间"，可能是矛盾
                days_diff = (earliest_emp - earliest_nursing).days
                if days_diff > main_time:
                    contradiction = Contradiction(
                        id=f"TEMP_PAIR:{emp.id}:{nursing.id}",
                        type=ContradictionType.TEMPORAL,
                        severity=3,
                        path=[emp.id, nursing.id],
                        explanation=f"护理记录({earliest_nursing.strftime('%Y-%m-%d')})早于主诉症状开始时间({main_time}天前)",
                        impact_score=4.5
                    )
                    contradictions.append(contradiction)

        return contradictions

    def analyze_document(self, doc: Document) -> List[Contradiction]:
        """
        分析单个文档的时间矛盾

        Args:
            doc: 病历文档

        Returns:
            Contradiction 列表
        """
        contradictions = []

        # 单文档检测
        contra = self.detect_temporal_contradiction(doc)
        if contra:
            contradictions.append(contra)

        return contradictions

    def analyze_documents(self, docs: List[Document]) -> List[Contradiction]:
        """
        分析多个文档的时间矛盾

        Args:
            docs: 文档列表

        Returns:
            Contradiction 列表
        """
        all_contradictions = []

        # 单文档检测
        for doc in docs:
            contradictions = self.analyze_document(doc)
            all_contradictions.extend(contradictions)

        # 跨文档检测
        pair_contradictions = self.detect_contradiction_with_document_pairs(docs)
        all_contradictions.extend(pair_contradictions)

        return all_contradictions


def create_detector() -> TemporalDetector:
    """创建检测器实例"""
    return TemporalDetector()


if __name__ == "__main__":
    # 示例使用
    detector = create_detector()

    # 测试文本
    test_text = """
    主诉：发热3天，咳嗽2天。

    体格检查：
    体温单：
    第1天：36.5℃
    第2天：38.2℃
    第3天：37.8℃
    """

    from src.models import Document, DocumentType

    doc = Document(
        id="test_doc1",
        type=DocumentType.EMP,
        patient_id="P001",
        content=test_text
    )

    results = detector.analyze_document(doc)
    print(f"发现 {len(results)} 个时间矛盾:")
    for contra in results:
        print(f"  - {contra.explanation}")
