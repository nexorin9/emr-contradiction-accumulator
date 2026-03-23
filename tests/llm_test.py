"""
LLM tests
"""
import pytest
import json
from unittest.mock import Mock, patch, MagicMock

from src.llm import (
    LLMCaller,
    LLMContradictionDetector,
    create_llm_detector,
    get_default_detector
)


class TestLLMCaller:
    """测试 LLM 调用器"""

    def test_init_with_api_key(self):
        """使用 API key 初始化"""
        llm = LLMCaller(api_key="test-key", mock_mode=True)
        assert llm.api_key == "test-key"
        assert llm.mock_mode is True

    def test_init_with_env_api_key(self):
        """使用环境变量 API key 初始化"""
        import os
        os.environ["OPENAI_API_KEY"] = "env-key"
        try:
            llm = LLMCaller(mock_mode=True)
            assert llm.api_key == "env-key"
        finally:
            del os.environ["OPENAI_API_KEY"]

    def test_init_without_api_key(self):
        """没有 API key 初始化（模拟模式）"""
        llm = LLMCaller(mock_mode=True)
        # 模拟模式下不需要 API key
        assert llm.mock_mode is True

    def test_call_with_mock_mode(self):
        """模拟模式下调用"""
        llm = LLMCaller(mock_mode=True)
        response = llm.call("测试 prompt")
        assert response is not None
        result = json.loads(response)
        assert "has_contradiction" in result

    def test_call_with_mock_mode_contradiction_detection(self):
        """模拟模式下调用（矛盾检测）"""
        llm = LLMCaller(mock_mode=True)
        prompt = """
你是一个专业的医疗质控专家。请分析以下两段医疗记录是否存在语义上的矛盾。

**上下文:**
患者就诊记录

**记录1 (ID: doc1):**
诊断：急性心肌梗死

**记录2 (ID: doc2):**
心电图：ST段抬高

请判断是否存在矛盾，如果存在，请说明矛盾类型和原因。

输出格式（JSON，不含任何其他文本）:
{
    "has_contradiction": true/false,
    "contradiction_type": "TEMPORAL|NUMERICAL|LOGICAL|SEMANTIC|null",
    "explanation": "简要说明矛盾原因"
}
"""
        response = llm.call(prompt)
        assert response is not None
        result = json.loads(response)
        assert "has_contradiction" in result
        assert "explanation" in result

    def test_call_with_temperature(self):
        """调用时指定 temperature"""
        llm = LLMCaller(mock_mode=True)
        response = llm.call("测试", temperature=0.5)
        assert response is not None


class TestLLMContradictionDetector:
    """测试 LLM 矛盾检测器"""

    def test_init(self):
        """初始化检测器"""
        llm = LLMCaller(mock_mode=True)
        detector = LLMContradictionDetector(llm, enabled=True)
        assert detector.enabled is True
        assert detector.cache == {}
        assert detector.api_calls == 0
        assert detector.cache_hits == 0

    def test_check_semantic_contradiction_enabled(self):
        """启用状态下检查矛盾"""
        llm = LLMCaller(mock_mode=True)
        detector = LLMContradictionDetector(llm, enabled=True)
        result = detector.check_semantic_contradiction(
            text1="诊断：高血压",
            text2="血压：140/90mmHg",
            context="就诊记录",
            doc1_id="doc1",
            doc2_id="doc2"
        )
        assert result is not None
        assert "has_contradiction" in result

    def test_check_semantic_contradiction_disabled(self):
        """禁用状态下检查矛盾"""
        llm = LLMCaller(mock_mode=True)
        detector = LLMContradictionDetector(llm, enabled=False)
        result = detector.check_semantic_contradiction(
            text1="诊断：高血压",
            text2="血压：140/90mmHg",
            context="就诊记录"
        )
        assert result is None

    def test_check_semantic_contradiction_cache_hit(self):
        """缓存命中测试"""
        llm = LLMCaller(mock_mode=True)
        detector = LLMContradictionDetector(llm, enabled=True)

        # 首次调用
        result1 = detector.check_semantic_contradiction(
            text1="诊断：高血压",
            text2="血压：140/90mmHg"
        )

        # 第二次调用相同内容（应该使用缓存）
        result2 = detector.check_semantic_contradiction(
            text1="诊断：高血压",
            text2="血压：140/90mmHg"
        )

        assert result1 is not None
        assert result2 is not None
        assert detector.cache_hits >= 1
        assert detector.api_calls == 1  # 只调用了一次 API

    def test_detect_contradictions_with_documents(self):
        """检测文档中的矛盾"""
        llm = LLMCaller(mock_mode=True)
        detector = LLMContradictionDetector(llm, enabled=True)

        docs = [
            {"id": "doc1", "type": "EMP", "content": "诊断：急性心肌梗死"},
            {"id": "doc2", "type": "NURSING", "content": "患者主诉胸痛"},
            {"id": "doc3", "type": "LAB_REPORT", "content": "心电图：ST段抬高"},
        ]

        contradictions = detector.detect_contradictions(docs)
        # 模拟模式下不会返回矛盾
        assert isinstance(contradictions, list)

    def test_detect_contradictions_empty_list(self):
        """空文档列表测试"""
        llm = LLMCaller(mock_mode=True)
        detector = LLMContradictionDetector(llm, enabled=True)
        result = detector.detect_contradictions([])
        assert result == []

    def test_detect_contradictions_single_document(self):
        """单文档测试"""
        llm = LLMCaller(mock_mode=True)
        detector = LLMContradictionDetector(llm, enabled=True)
        result = detector.detect_contradictions([{"id": "doc1", "content": "test"}])
        assert result == []

    def test_detect_contradictions_disabled(self):
        """禁用状态下检测文档"""
        llm = LLMCaller(mock_mode=True)
        detector = LLMContradictionDetector(llm, enabled=False)
        docs = [
            {"id": "doc1", "type": "EMP", "content": "诊断：高血压"},
            {"id": "doc2", "type": "EMP", "content": "血压：140/90mmHg"},
        ]
        result = detector.detect_contradictions(docs)
        assert result == []

    def test_reset_stats(self):
        """重置统计信息"""
        llm = LLMCaller(mock_mode=True)
        detector = LLMContradictionDetector(llm, enabled=True)

        # 执行一些调用
        detector.check_semantic_contradiction("text1", "text2")
        detector.check_semantic_contradiction("text3", "text4")

        # 重置
        detector.reset_stats()

        assert detector.api_calls == 0
        assert detector.cache_hits == 0

    def test_get_stats(self):
        """获取统计信息"""
        llm = LLMCaller(mock_mode=True)
        detector = LLMContradictionDetector(llm, enabled=True)

        stats = detector.get_stats()
        assert "cache_hits" in stats
        assert "api_calls" in stats
        assert "cache_size" in stats

    def test_truncate_text(self):
        """文本截断测试"""
        llm = LLMCaller(mock_mode=True)
        detector = LLMContradictionDetector(llm, enabled=True)

        # 测试短文本
        short = "short text"
        assert detector._truncate_text(short, 100) == short

        # 测试长文本
        long = "a" * 2000
        truncated = detector._truncate_text(long, 100)
        assert len(truncated) == 103  # 100 + "..."
        assert truncated.endswith("...")


class TestCreateLLMDetector:
    """测试 create_llm_detector 函数"""

    def test_create_with_api_key(self):
        """使用 API key 创建"""
        detector = create_llm_detector(api_key="test-key", enabled=True)
        assert detector.enabled is True
        assert detector.llm.api_key == "test-key"

    def test_create_with_mock_mode(self):
        """使用模拟模式创建"""
        detector = create_llm_detector(mock_mode=True, enabled=True)
        assert detector.enabled is True
        assert detector.llm.mock_mode is True

    def test_create_default_detector(self):
        """创建默认检测器"""
        detector = create_llm_detector()
        assert detector.enabled is True


class TestDefaultDetector:
    """测试默认检测器"""

    def test_get_default_detector(self):
        """获取默认检测器"""
        # 清除全局实例
        import src.llm
        src.llm._default_detector = None

        detector = get_default_detector()
        assert detector is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
