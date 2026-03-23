"""
Path graph for contradiction propagation
矛盾传播路径图：追踪矛盾从哪里开始、如何传播、影响哪些决策
"""
from typing import List, Dict, Any, Optional, Tuple, Set
from dataclasses import dataclass, field
from collections import defaultdict
from src.models import Contradiction, AnalysisReport
from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class GraphNode:
    """图节点"""
    id: str
    type: str  # event, document, statement, diagnosis, etc.
    label: str
    metadata: Dict[str, Any] = field(default_factory=dict)
    contradictions: List[str] = field(default_factory=list)  # 关联的矛盾ID
    affected_by: List[str] = field(default_factory=list)  # 受哪些节点影响
    affects: List[str] = field(default_factory=list)  # 影响哪些节点


@dataclass
class GraphEdge:
    """图边"""
    source: str  # 源节点ID
    target: str  # 目标节点ID
    type: str  # causal, temporal, hierarchical, etc.
    metadata: Dict[str, Any] = field(default_factory=dict)


class ContradictionPathGraph:
    """矛盾传播路径图"""

    def __init__(self):
        """初始化图"""
        self.nodes: Dict[str, GraphNode] = {}
        self.edges: List[GraphEdge] = []
        self.adjacency: Dict[str, List[str]] = defaultdict(list)  # 邻接表
        self.reverse_adjacency: Dict[str, List[str]] = defaultdict(list)  # 反向邻接表

    def add_node(self, node_id: str, node_type: str, label: str, metadata: Dict[str, Any] = None) -> GraphNode:
        """
        添加节点

        Args:
            node_id: 节点ID
            node_type: 节点类型
            label: 节点标签
            metadata: 元数据

        Returns:
            GraphNode 对象
        """
        if node_id in self.nodes:
            return self.nodes[node_id]

        node = GraphNode(
            id=node_id,
            type=node_type,
            label=label,
            metadata=metadata or {}
        )
        self.nodes[node_id] = node
        return node

    def add_edge(self, source_id: str, target_id: str, edge_type: str = "causal", metadata: Dict[str, Any] = None) -> GraphEdge:
        """
        添加边

        Args:
            source_id: 源节点ID
            target_id: 目标节点ID
            edge_type: 边类型
            metadata: 元数据

        Returns:
            GraphEdge 对象
        """
        edge = GraphEdge(
            source=source_id,
            target=target_id,
            type=edge_type,
            metadata=metadata or {}
        )
        self.edges.append(edge)
        self.adjacency[source_id].append(target_id)
        self.reverse_adjacency[target_id].append(source_id)
        return edge

    def add_contradiction_to_node(self, node_id: str, contradiction_id: str):
        """将矛盾关联到节点"""
        if node_id in self.nodes:
            self.nodes[node_id].contradictions.append(contradiction_id)

    def get_path_between(self, source_id: str, target_id: str) -> Optional[List[str]]:
        """
        获取两点之间的路径（BFS）

        Args:
            source_id: 起点
            target_id: 终点

        Returns:
            节点ID路径列表，None表示无路径
        """
        if source_id not in self.nodes or target_id not in self.nodes:
            return None

        if source_id == target_id:
            return [source_id]

        # BFS
        visited = {source_id}
        queue = [(source_id, [source_id])]

        while queue:
            current, path = queue.pop(0)
            for neighbor in self.adjacency[current]:
                if neighbor == target_id:
                    return path + [neighbor]
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((neighbor, path + [neighbor]))

        return None

    def get_downstream_nodes(self, node_id: str, max_depth: int = 5) -> List[str]:
        """
        获取下游节点（影响的节点）

        Args:
            node_id: 起点
            max_depth: 最大深度

        Returns:
            下游节点ID列表
        """
        if node_id not in self.nodes:
            return []

        visited = set()
        result = []
        queue = [(node_id, 0)]

        while queue:
            current, depth = queue.pop(0)
            if depth >= max_depth:
                continue

            for neighbor in self.adjacency[current]:
                if neighbor not in visited:
                    visited.add(neighbor)
                    result.append(neighbor)
                    queue.append((neighbor, depth + 1))

        return result

    def get_upstream_nodes(self, node_id: str, max_depth: int = 5) -> List[str]:
        """
        获取上游节点（影响该节点的节点）

        Args:
            node_id: 起点
            max_depth: 最大深度

        Returns:
            上游节点ID列表
        """
        if node_id not in self.nodes:
            return []

        visited = set()
        result = []
        queue = [(node_id, 0)]

        while queue:
            current, depth = queue.pop(0)
            if depth >= max_depth:
                continue

            for neighbor in self.reverse_adjacency[current]:
                if neighbor not in visited:
                    visited.add(neighbor)
                    result.append(neighbor)
                    queue.append((neighbor, depth + 1))

        return result

    def get_contradiction_path(self, contradiction_id: str) -> List[str]:
        """
        获取矛盾的传播路径

        Args:
            contradiction_id: 矛盾ID

        Returns:
            路径上的节点ID列表
        """
        path_nodes = []

        # 找到包含该矛盾的节点
        for node_id, node in self.nodes.items():
            if contradiction_id in node.contradictions:
                path_nodes.append(node_id)

        return path_nodes

    def get_all_paths_from_contradiction(self, contradiction_id: str, max_depth: int = 5) -> List[List[str]]:
        """
        获取从矛盾开始的所有传播路径

        Args:
            contradiction_id: 矛盾ID
            max_depth: 最大深度

        Returns:
            路径列表，每条路径是节点ID列表
        """
        all_paths = []

        # 找到包含该矛盾的起始节点
        start_nodes = self.get_contradiction_path(contradiction_id)
        if not start_nodes:
            return all_paths

        # 从每个起始节点开始BFS
        for start_node in start_nodes:
            paths = self._bfs_paths(start_node, max_depth)
            all_paths.extend(paths)

        return all_paths

    def _bfs_paths(self, start_node: str, max_depth: int) -> List[List[str]]:
        """BFS获取所有路径"""
        paths = []
        queue = [(start_node, [start_node])]

        while queue:
            current, path = queue.pop(0)
            if len(path) >= max_depth:
                paths.append(path)
                continue

            if not self.adjacency[current]:
                paths.append(path)
                continue

            for neighbor in self.adjacency[current]:
                if neighbor not in path:  # 避免循环
                    queue.append((neighbor, path + [neighbor]))

        return paths

    def calculate_path_score(self, path: List[str]) -> float:
        """
        计算路径分数（基于路径长度和节点类型）

        Args:
            path: 节点ID路径

        Returns:
            分数（0-10）
        """
        if not path:
            return 0.0

        # 基础分数：路径长度惩罚
        length_score = min(len(path) * 0.5, 3)  # 最多3分

        # 节点类型权重
        type_weights = {
            "diagnosis": 1.5,
            "treatment": 1.3,
            "examination": 1.2,
            "document": 1.0,
            "event": 1.0,
        }

        weighted_score = 0
        for node_id in path:
            if node_id in self.nodes:
                node_type = self.nodes[node_id].type
                weight = type_weights.get(node_type, 1.0)
                weighted_score += weight

        # 综合分数
        total_score = length_score + (weighted_score * 0.3)
        return min(total_score, 10.0)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "nodes": {
                node_id: {
                    "id": node.id,
                    "type": node.type,
                    "label": node.label,
                    "contradictions": node.contradictions,
                }
                for node_id, node in self.nodes.items()
            },
            "edges": [
                {
                    "source": edge.source,
                    "target": edge.target,
                    "type": edge.type,
                }
                for edge in self.edges
            ]
        }

    def clear(self):
        """清空图"""
        self.nodes.clear()
        self.edges.clear()
        self.adjacency.clear()
        self.reverse_adjacency.clear()


class PathAnalyzer:
    """路径分析器"""

    def __init__(self):
        """初始化分析器"""
        self.graph = ContradictionPathGraph()

    def build_graph_from_documents(self, documents: List[Any]) -> ContradictionPathGraph:
        """
        从文档构建路径图

        Args:
            documents: 文档列表

        Returns:
            ContradictionPathGraph 对象
        """
        self.graph.clear()

        # 为每个文档创建节点
        for doc in documents:
            doc_node = self.graph.add_node(
                node_id=doc.id,
                node_type="document",
                label=f"Document: {doc.id[-8:]}"
            )

            # 如果有诊断信息
            if hasattr(doc, 'diagnosis') and doc.diagnosis:
                diag_node = self.graph.add_node(
                    node_id=f"diag:{doc.id}",
                    node_type="diagnosis",
                    label=f"Diagnosis: {doc.diagnosis[:20]}"
                )
                self.graph.add_edge(doc_node.id, diag_node.id, "contains")

        return self.graph

    def trace_contradiction_impact(self, contradiction_id: str, max_depth: int = 5) -> Dict[str, Any]:
        """
        追踪矛盾影响

        Args:
            contradiction_id: 矛盾ID
            max_depth: 最大深度

        Returns:
            包含影响范围的字典
        """
        paths = self.graph.get_all_paths_from_contradiction(contradiction_id, max_depth)

        downstream_nodes = set()
        for path in paths:
            for node_id in path[1:]:  # 跳过起始节点
                downstream_nodes.add(node_id)

        return {
            "contradiction_id": contradiction_id,
            "paths": paths,
            "downstream_nodes": list(downstream_nodes),
            "downstream_count": len(downstream_nodes),
        }

    def calculate_risk_score(self, contradiction_id: str) -> float:
        """
        计算矛盾的风险评分

        Args:
            contradiction_id: 矛盾ID

        Returns:
            风险评分（0-10）
        """
        paths = self.graph.get_all_paths_from_contradiction(contradiction_id)

        if not paths:
            return 0.0

        # 取最长路径的分数
        max_score = 0
        for path in paths:
            score = self.graph.calculate_path_score(path)
            max_score = max(max_score, score)

        return max_score

    def get_contradiction_summary(self, contradiction_id: str) -> Dict[str, Any]:
        """
        获取矛盾摘要

        Args:
            contradiction_id: 矛盾ID

        Returns:
            包含矛盾信息的字典
        """
        path = self.graph.get_contradiction_path(contradiction_id)

        return {
            "contradiction_id": contradiction_id,
            "involved_nodes": path,
            "impact_analysis": self.trace_contradiction_impact(contradiction_id),
            "risk_score": self.calculate_risk_score(contradiction_id),
        }


def create_path_analyzer() -> PathAnalyzer:
    """创建路径分析器实例"""
    return PathAnalyzer()


if __name__ == "__main__":
    # 示例使用
    analyzer = create_path_analyzer()

    # 创建测试图
    graph = analyzer.graph
    doc1 = graph.add_node("doc1", "document", "Patient Record 1")
    diag1 = graph.add_node("diag1", "diagnosis", "Acute MI")
    tx1 = graph.add_node("tx1", "treatment", "Nitroglycerin")

    graph.add_edge(doc1.id, diag1.id, "contains")
    graph.add_edge(diag1.id, tx1.id, "indicates")

    # 添加矛盾
    contra1 = "contra1"
    diag1.contradictions.append(contra1)

    # 查询路径
    paths = graph.get_all_paths_from_contradiction(contra1)
    print(f"路径: {paths}")

    # 查询下游
    downstream = graph.get_downstream_nodes(diag1.id)
    print(f"下游节点: {downstream}")
