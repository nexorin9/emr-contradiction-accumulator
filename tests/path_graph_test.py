"""
Tests for path graph
"""
import pytest
from src.core.path_graph import (
    ContradictionPathGraph, PathAnalyzer,
    GraphNode, GraphEdge, create_path_analyzer
)


class TestGraphNode:
    """测试 GraphNode 类"""

    def test_create_node(self):
        """创建节点"""
        node = GraphNode(
            id="node1",
            type="document",
            label="Test Document"
        )
        assert node.id == "node1"
        assert node.type == "document"
        assert node.label == "Test Document"
        assert len(node.contradictions) == 0

    def test_node_with_metadata(self):
        """带元数据的节点"""
        node = GraphNode(
            id="node1",
            type="document",
            label="Test",
            metadata={"key": "value"}
        )
        assert node.metadata["key"] == "value"


class TestGraphEdge:
    """测试 GraphEdge 类"""

    def test_create_edge(self):
        """创建边"""
        edge = GraphEdge(
            source="node1",
            target="node2",
            type="causal"
        )
        assert edge.source == "node1"
        assert edge.target == "node2"
        assert edge.type == "causal"


class TestContradictionPathGraph:
    """测试 ContradictionPathGraph 类"""

    @pytest.fixture
    def graph(self):
        return ContradictionPathGraph()

    def test_add_node(self, graph):
        """添加节点"""
        node = graph.add_node("node1", "document", "Test Document")
        assert node.id == "node1"
        assert "node1" in graph.nodes

    def test_add_edge(self, graph):
        """添加边"""
        node1 = graph.add_node("node1", "document", "Doc 1")
        node2 = graph.add_node("node2", "diagnosis", "Heart Disease")
        edge = graph.add_edge(node1.id, node2.id, "contains")

        assert len(graph.edges) == 1
        assert edge.source == "node1"
        assert edge.target == "node2"

    def test_get_path_between(self, graph):
        """获取路径"""
        n1 = graph.add_node("n1", "doc", "Doc 1")
        n2 = graph.add_node("n2", "diag", "Diag 1")
        n3 = graph.add_node("n3", "tx", "Treatment")

        graph.add_edge(n1.id, n2.id)
        graph.add_edge(n2.id, n3.id)

        path = graph.get_path_between(n1.id, n3.id)
        assert path == ["n1", "n2", "n3"]

    def test_get_path_no_path(self, graph):
        """无路径"""
        n1 = graph.add_node("n1", "doc", "Doc 1")
        n2 = graph.add_node("n2", "doc", "Doc 2")

        path = graph.get_path_between(n1.id, n2.id)
        assert path is None

    def test_get_downstream_nodes(self, graph):
        """获取下游节点"""
        n1 = graph.add_node("n1", "doc", "Doc 1")
        n2 = graph.add_node("n2", "diag", "Diag 1")
        n3 = graph.add_node("n3", "tx", "Treatment")

        graph.add_edge(n1.id, n2.id)
        graph.add_edge(n2.id, n3.id)

        downstream = graph.get_downstream_nodes(n1.id)
        assert "n2" in downstream
        assert "n3" in downstream

    def test_get_upstream_nodes(self, graph):
        """获取上游节点"""
        n1 = graph.add_node("n1", "doc", "Doc 1")
        n2 = graph.add_node("n2", "diag", "Diag 1")

        graph.add_edge(n1.id, n2.id)

        upstream = graph.get_upstream_nodes(n2.id)
        assert "n1" in upstream

    def test_add_contradiction_to_node(self, graph):
        """添加矛盾到节点"""
        node = graph.add_node("node1", "document", "Doc 1")
        graph.add_contradiction_to_node("node1", "contra1")
        assert "contra1" in node.contradictions

    def test_to_dict(self, graph):
        """转换为字典"""
        node = graph.add_node("node1", "document", "Doc 1")
        result = graph.to_dict()

        assert "nodes" in result
        assert "edges" in result
        assert "node1" in result["nodes"]

    def test_clear(self, graph):
        """清空图"""
        node = graph.add_node("node1", "document", "Doc 1")
        graph.clear()
        assert len(graph.nodes) == 0
        assert len(graph.edges) == 0


class TestPathAnalyzer:
    """测试 PathAnalyzer 类"""

    @pytest.fixture
    def analyzer(self):
        return create_path_analyzer()

    def test_build_graph_from_documents(self, analyzer):
        """构建文档图"""
        # 使用模拟文档对象
        class MockDoc:
            id = "doc1"
            diagnosis = "Heart Disease"

        docs = [MockDoc()]
        graph = analyzer.build_graph_from_documents(docs)

        assert "doc1" in graph.nodes

    def test_trace_contradiction_impact(self, analyzer):
        """追踪矛盾影响"""
        result = analyzer.trace_contradiction_impact("contra1")
        assert "paths" in result
        assert "downstream_nodes" in result

    def test_calculate_risk_score(self, analyzer):
        """计算风险评分"""
        score = analyzer.calculate_risk_score("contra1")
        assert isinstance(score, float)
        assert 0 <= score <= 10

    def test_get_contradiction_summary(self, analyzer):
        """获取矛盾摘要"""
        summary = analyzer.get_contradiction_summary("contra1")
        assert "contradiction_id" in summary
        assert "risk_score" in summary


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
