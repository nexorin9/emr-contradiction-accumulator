"""
Central contradiction accumulator engine
矛盾累积器核心引擎：解析EMR→检测矛盾→构建路径→计算风险
"""
from typing import List, Dict, Any, Optional
from pathlib import Path
import json
import pandas as pd

from src.models import (
    Document, DocumentType, AnalysisReport, Contradiction
)
from src.core.temporal_detector import TemporalDetector, create_detector as create_temporal_detector
from src.core.numerical_detector import NumericalDetector, create_detector as create_numerical_detector
from src.core.logical_detector import LogicalDetector, create_detector as create_logical_detector
from src.core.path_graph import ContradictionPathGraph, PathAnalyzer, create_path_analyzer
from src.core.risk_scoring import RiskScorer, create_scorer
from src.utils.logger import get_logger

logger = get_logger(__name__)


class ContradictionAccumulator:
    """矛盾累积器"""

    def __init__(self):
        """初始化累积器"""
        self.temporal_detector = create_temporal_detector()
        self.numerical_detector = create_numerical_detector()
        self.logical_detector = create_logical_detector()
        self.path_analyzer = create_path_analyzer()
        self.risk_scorer = create_scorer()

    def load_emr_data(self, source: Any) -> List[Document]:
        """
        加载EMR数据

        Args:
            source: 数据源（文件路径、字典、DataFrame等）

        Returns:
            Document 列表
        """
        documents = []

        if isinstance(source, str):
            # 文件路径
            path = Path(source)
            if path.suffix == '.json':
                documents = self._load_from_json(source)
            elif path.suffix in ['.csv', '.xlsx']:
                documents = self._load_from_dataframe(source)
            else:
                raise ValueError(f"不支持的文件格式: {path.suffix}")

        elif isinstance(source, dict):
            # 字典
            documents = self._load_from_dict(source)

        elif isinstance(source, pd.DataFrame):
            # DataFrame
            documents = self._load_from_dataframe(source)

        elif isinstance(source, list):
            # 已有文档列表
            documents = source

        else:
            raise ValueError(f"不支持的数据类型: {type(source)}")

        logger.info(f"加载了 {len(documents)} 份文档")
        return documents

    def _load_from_json(self, file_path: str) -> List[Document]:
        """从JSON文件加载"""
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        return self._load_from_dict(data)

    def _load_from_dict(self, data: Dict[str, Any]) -> List[Document]:
        """从字典加载"""
        documents = []

        # 支持两种格式：
        # 1. {"documents": [...], "patient_id": "..."}
        # 2. 直接是文档列表

        if isinstance(data, list):
            items = data
        elif isinstance(data, dict):
            if "documents" in data:
                items = data["documents"]
                # patient_id 可能在顶层
            else:
                items = [data]
        else:
            items = []

        for item in items:
            doc = Document(
                id=item.get("id", f"doc_{len(documents)}"),
                type=DocumentType(item.get("type", "EMP")),
                patient_id=item.get("patient_id", "unknown"),
                timestamp=None,  # 可以后续解析
                content=item.get("content", ""),
                metadata=item.get("metadata", {})
            )
            documents.append(doc)

        return documents

    def _load_from_dataframe(self, source: Any) -> List[Document]:
        """从DataFrame加载"""
        if isinstance(source, str):
            # 文件路径
            path = Path(source)
            if path.suffix == '.csv':
                df = pd.read_csv(source)
            elif path.suffix == '.xlsx':
                df = pd.read_excel(source)
            else:
                raise ValueError(f"不支持的文件格式: {path.suffix}")
        else:
            df = source

        documents = []
        for _, row in df.iterrows():
            doc = Document(
                id=str(row.get("id", f"doc_{len(documents)}")),
                type=DocumentType(row.get("type", "EMP")),
                patient_id=str(row.get("patient_id", "unknown")),
                content=str(row.get("content", "")),
                metadata=dict(row.get("metadata", {}) if isinstance(row.get("metadata"), dict) else {})
            )
            documents.append(doc)

        return documents

    def analyze_document(self, doc: Document) -> AnalysisReport:
        """
        分析单个文档

        Args:
            doc: 文档对象

        Returns:
            AnalysisReport 对象
        """
        contradictions = []

        # 1. 时间矛盾检测
        temporal_contras = self.temporal_detector.analyze_document(doc)
        contradictions.extend(temporal_contras)

        # 2. 数值矛盾检测
        numerical_contras = self.numerical_detector.analyze_document(doc)
        contradictions.extend(numerical_contras)

        # 3. 逻辑矛盾检测
        logical_contras = self.logical_detector.analyze_document(doc)
        contradictions.extend(logical_contras)

        # 4. 构建路径图
        path_graph = self._build_path_graph(doc, contradictions)

        # 5. 计算风险评分
        report = AnalysisReport(
            patient_id=doc.patient_id,
            document_count=1,
            contradiction_count=len(contradictions),
            contradictions=contradictions,
            path_graph=path_graph.to_dict() if path_graph else {}
        )

        report = self.risk_scorer.analyze_risk(report, path_graph)

        return report

    def _build_path_graph(self, doc: Document, contradictions: List[Contradiction]) -> ContradictionPathGraph:
        """构建路径图"""
        graph = ContradictionPathGraph()

        # 添加文档节点
        doc_node = graph.add_node(
            node_id=doc.id,
            node_type="document",
            label=f"Document: {doc.id[-8:]}",
            metadata={"type": doc.type.value}
        )

        # 添加矛盾节点并关联
        for contra in contradictions:
            contra_node = graph.add_node(
                node_id=contra.id,
                node_type="contradiction",
                label=f"{contra.type.value}: {contra.severity}",
                metadata={"explanation": contra.explanation[:50]}
            )
            graph.add_edge(doc_node.id, contra_node.id, "contains")
            graph.add_contradiction_to_node(contra_node.id, contra.id)

        return graph

    def analyze_documents(self, docs: List[Document]) -> List[AnalysisReport]:
        """
        批量分析文档

        Args:
            docs: 文档列表

        Returns:
            AnalysisReport 列表
        """
        reports = []
        for doc in docs:
            report = self.analyze_document(doc)
            reports.append(report)
        return reports

    def accumulate_contradictions(self, reports: List[AnalysisReport]) -> AnalysisReport:
        """
        累积矛盾报告

        Args:
            reports: 单个报告列表

        Returns:
            合并后的报告
        """
        if not reports:
            return AnalysisReport(
                patient_id="combined",
                document_count=0,
                contradiction_count=0,
                contradictions=[],
                risk_score=0.0
            )

        # 合并所有矛盾
        all_contradictions = []
        total_documents = 0

        for report in reports:
            all_contradictions.extend(report.contradictions)
            total_documents += report.document_count

        # 构建统一的路径图
        path_graph = self._build_combined_path_graph(reports)

        # 创建合并报告
        combined_report = AnalysisReport(
            patient_id="combined",
            document_count=total_documents,
            contradiction_count=len(all_contradictions),
            contradictions=all_contradictions,
            path_graph=path_graph.to_dict() if path_graph else {}
        )

        # 计算综合风险评分
        combined_report = self.risk_scorer.analyze_risk(combined_report, path_graph)

        return combined_report

    def _build_combined_path_graph(self, reports: List[AnalysisReport]) -> ContradictionPathGraph:
        """构建合并路径图"""
        graph = ContradictionPathGraph()

        for report in reports:
            doc_node = graph.add_node(
                node_id=report.patient_id,
                node_type="patient",
                label=f"Patient: {report.patient_id}",
                metadata={"doc_count": report.document_count, "contra_count": report.contradiction_count}
            )

            for contra in report.contradictions:
                contra_node = graph.add_node(
                    node_id=contra.id,
                    node_type="contradiction",
                    label=f"{contra.type.value}: {contra.severity}",
                    metadata={"explanation": contra.explanation[:50]}
                )
                graph.add_edge(doc_node.id, contra_node.id, "contains")

        return graph

    def generate_report(self, report: AnalysisReport, output_format: str = "json") -> Any:
        """
        生成报告

        Args:
            report: AnalysisReport 对象
            output_format: 输出格式（json/text/markdown）

        Returns:
            报告内容
        """
        if output_format == "json":
            return self._format_as_json(report)
        elif output_format == "text":
            return self._format_as_text(report)
        elif output_format == "markdown":
            return self._format_as_markdown(report)
        else:
            raise ValueError(f"不支持的输出格式: {output_format}")

    def _format_as_json(self, report: AnalysisReport) -> Dict[str, Any]:
        """格式化为JSON"""
        return {
            "patient_id": report.patient_id,
            "document_count": report.document_count,
            "contradiction_count": report.contradiction_count,
            "risk_score": report.risk_score,
            "max_severity": report.max_severity,
            "contradictions": [
                {
                    "id": c.id,
                    "type": c.type.value,
                    "severity": c.severity,
                    "path": c.path,
                    "impact_score": c.impact_score,
                    "explanation": c.explanation,
                }
                for c in report.contradictions
            ],
            "path_graph": report.path_graph,
            "metadata": report.metadata,
            "timestamp": report.timestamp.isoformat() if report.timestamp else None
        }

    def _format_as_text(self, report: AnalysisReport) -> str:
        """格式化为文本"""
        lines = [
            "=" * 60,
            "病历矛盾累积器分析报告",
            "=" * 60,
            f"患者ID: {report.patient_id}",
            f"文档数量: {report.document_count}",
            f"矛盾数量: {report.contradiction_count}",
            f"风险评分: {report.risk_score:.1f}/10",
            f"最高严重度: {report.max_severity}/5",
            "=" * 60,
            "",
            "矛盾明细:",
            "-" * 40,
        ]

        for i, contra in enumerate(report.contradictions, 1):
            lines.extend([
                f"[{i}] 类型: {contra.type.value}",
                f"    严重度: {contra.severity}/5",
                f"    影响评分: {contra.impact_score:.1f}",
                f"    传播路径: {' -> '.join(contra.path) if contra.path else 'N/A'}",
                f"    说明: {contra.explanation}",
                "",
            ])

        lines.append("=" * 60)

        return "\n".join(lines)

    def _format_as_markdown(self, report: AnalysisReport) -> str:
        """格式化为Markdown"""
        lines = [
            "# 病历矛盾累积器分析报告",
            "",
            f"**患者ID**: {report.patient_id}",
            f"**文档数量**: {report.document_count}",
            f"**矛盾数量**: {report.contradiction_count}",
            f"**风险评分**: {report.risk_score:.1f}/10",
            f"**最高严重度**: {report.max_severity}/5",
            "",
            "## 矛盾列表",
            "",
        ]

        for i, contra in enumerate(report.contradictions, 1):
            lines.extend([
                f"### {i}. {contra.type.value} (严重度: {contra.severity}/5)",
                "",
                f"- **影响评分**: {contra.impact_score:.1f}",
                f"- **传播路径**: {contra.path}",
                f"- **说明**: {contra.explanation}",
                "",
            ])

        return "\n".join(lines)

    def analyze_file(self, file_path: str, output_format: str = "json") -> Any:
        """
        分析文件并生成报告

        Args:
            file_path: 文件路径
            output_format: 输出格式

        Returns:
            报告内容
        """
        # 加载数据
        documents = self.load_emr_data(file_path)

        # 分析文档
        reports = self.analyze_documents(documents)

        # 累积结果
        combined_report = self.accumulate_contradictions(reports)

        # 生成输出
        return self.generate_report(combined_report, output_format)


def create_accumulator() -> ContradictionAccumulator:
    """创建累积器实例"""
    return ContradictionAccumulator()


if __name__ == "__main__":
    # 示例使用
    accumulator = create_accumulator()

    # 测试数据
    test_data = {
        "documents": [
            {
                "id": "doc1",
                "type": "EMP",
                "patient_id": "P001",
                "content": "主诉：发热3天。体温：38.5℃"
            },
            {
                "id": "doc2",
                "type": "NURSING",
                "patient_id": "P001",
                "content": "体温单：第1天 36.5℃，第2天 38.2℃"
            }
        ]
    }

    # 临时保存测试数据
    import json
    import tempfile

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(test_data, f, ensure_ascii=False)
        temp_file = f.name

    try:
        # 分析
        result = accumulator.analyze_file(temp_file)
        print(result)
    finally:
        import os
        os.unlink(temp_file)
