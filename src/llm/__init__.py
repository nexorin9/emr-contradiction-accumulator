"""
LLM package for emr-contradiction-accumulator
LLM 集成模块（可选增强功能）
支持 OpenAI SDK 直接调用，无需 LangChain 依赖
"""
from typing import Optional, List, Dict, Any
import os
import json
import logging

logger = logging.getLogger(__name__)


class LLMCaller:
    """LLM 调用器（支持 OpenAI 兼容 API）"""

    def __init__(
        self,
        model: str = "gpt-3.5-turbo",
        api_key: Optional[str] = None,
        api_base: Optional[str] = None,
        mock_mode: bool = False
    ):
        """
        初始化 LLM 调用器

        Args:
            model: 模型名称
            api_key: API key（从环境变量或参数获取）
            api_base: API base URL（可选，用于自定义 API 端点）
            mock_mode: 是否启用模拟模式（无需真实 API key）
        """
        self.model = model
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY")
        self.api_base = api_base or os.environ.get("OPENAI_API_BASE", "https://api.openai.com/v1")
        self.mock_mode = mock_mode

        # 检查 API key（模拟模式除外）
        if not self.mock_mode and not self.api_key:
            logger.warning("未提供 API key，请设置 OPENAI_API_KEY 环境变量")

        # 初始化客户端
        self._client = None
        if not self.mock_mode:
            self._init_client()

    def _init_client(self):
        """初始化 OpenAI 客户端"""
        try:
            from openai import OpenAI
            if self.api_key:
                self._client = OpenAI(api_key=self.api_key, base_url=self.api_base)
            else:
                # 使用环境变量
                self._client = OpenAI(base_url=self.api_base)
        except ImportError:
            logger.warning("openai package 未安装，将使用模拟模式")
            self.mock_mode = True

    def call(self, prompt: str, temperature: float = 0.3) -> Optional[str]:
        """
        调用 LLM

        Args:
            prompt: 提示词
            temperature: 温度参数（0-1）

        Returns:
            LLM 响应，失败返回 None
        """
        # 模拟模式
        if self.mock_mode:
            logger.debug("LLM 调用器处于模拟模式，返回预设响应")
            return self._mock_response(prompt)

        if not self._client:
            logger.error("OpenAI 客户端未初始化")
            return None

        try:
            response = self._client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "你是一个专业的医疗质控专家。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=temperature,
                timeout=30
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"LLM 调用失败: {e}")
            return None

    def _mock_response(self, prompt: str) -> Optional[str]:
        """
        模拟响应（用于测试或无 API key 情况）

        Args:
            prompt: 提示词

        Returns:
            模拟的 JSON 响应
        """
        # 根据提示词内容返回不同的模拟响应
        prompt_lower = prompt.lower()

        if "是否存在语义上的矛盾" in prompt:
            # 检测矛盾的模拟响应
            return json.dumps({
                "has_contradiction": False,
                "contradiction_type": None,
                "explanation": "两段记录不矛盾，记录一致"
            }, ensure_ascii=False)

        if "总结" in prompt_lower or "分析" in prompt_lower:
            return json.dumps({
                "has_contradiction": False,
                "contradiction_type": None,
                "explanation": "无明显矛盾"
            }, ensure_ascii=False)

        # 默认响应
        return json.dumps({
            "has_contradiction": False,
            "contradiction_type": None,
            "explanation": "模拟模式：未检测到矛盾"
        }, ensure_ascii=False)


class LLMContradictionDetector:
    """LLM 矛盾检测器"""

    def __init__(self, llm: LLMCaller, enabled: bool = True):
        """
        初始化检测器

        Args:
            llm: LLM 调用器实例
            enabled: 是否启用 LLM 检测（False 时跳过 LLM 调用）
        """
        self.llm = llm
        self.enabled = enabled
        self.cache: Dict[str, str] = {}
        self.cache_hits = 0
        self.api_calls = 0

    def check_semantic_contradiction(
        self,
        text1: str,
        text2: str,
        context: str = "",
        doc1_id: str = "doc1",
        doc2_id: str = "doc2"
    ) -> Optional[Dict[str, Any]]:
        """
        检查两段文本的语义矛盾

        Args:
            text1: 第一段文本
            text2: 第二段文本
            context: 上下文信息
            doc1_id: 第一个文档 ID
            doc2_id: 第二个文档 ID

        Returns:
            矛盾信息字典，None 表示无矛盾或检测失败
        """
        # 检查缓存
        cache_key = f"{text1[:100]}:{text2[:100]}:{context[:100]}"
        if cache_key in self.cache:
            self.cache_hits += 1
            return json.loads(self.cache[cache_key])

        # 检测是否启用
        if not self.enabled:
            return None

        # 构造 prompt
        prompt = f"""你是一个专业的医疗质控专家。请分析以下两段医疗记录是否存在语义上的矛盾。

**上下文:**
{context}

**记录1 (ID: {doc1_id}):**
{self._truncate_text(text1, 1000)}

**记录2 (ID: {doc2_id}):**
{self._truncate_text(text2, 1000)}

请判断是否存在矛盾，如果存在，请说明矛盾类型和原因。

输出格式（JSON，不含任何其他文本）:
{{
    "has_contradiction": true/false,
    "contradiction_type": "TEMPORAL|NUMERICAL|LOGICAL|SEMANTIC|null",
    "explanation": "简要说明矛盾原因"
}}
"""

        self.api_calls += 1
        response = self.llm.call(prompt)

        if response:
            try:
                # 提取 JSON
                result = json.loads(response)
                self.cache[cache_key] = json.dumps(result, ensure_ascii=False)
                return result
            except (json.JSONDecodeError, TypeError) as e:
                logger.warning(f"解析 LLM 响应失败: {e}")
                return None

        return None

    def _truncate_text(self, text: str, max_len: int) -> str:
        """截断文本"""
        if len(text) <= max_len:
            return text
        return text[:max_len] + "..."

    def detect_contradictions(self, documents: List[Dict[str, str]]) -> List[Dict[str, Any]]:
        """
        检查文档间的语义矛盾

        Args:
            documents: 文档列表 [{id, content, type}]

        Returns:
            矛盾列表
        """
        contradictions = []

        if not self.enabled or len(documents) < 2:
            return contradictions

        # 比较所有文档对
        for i, doc1 in enumerate(documents):
            for doc2 in documents[i + 1:]:
                result = self.check_semantic_contradiction(
                    text1=doc1.get("content", ""),
                    text2=doc2.get("content", ""),
                    context=f"Document1 ID: {doc1.get('id')}, Type: {doc1.get('type')}",
                    doc1_id=doc1.get("id", f"doc{i}"),
                    doc2_id=doc2.get("id", f"doc{i+1}")
                )

                if result and result.get("has_contradiction"):
                    contradictions.append({
                        "type": result.get("contradiction_type", "SEMANTIC"),
                        "document1": doc1.get("id"),
                        "document2": doc2.get("id"),
                        "explanation": result.get("explanation")
                    })

        return contradictions

    def reset_stats(self):
        """重置统计信息"""
        self.cache_hits = 0
        self.api_calls = 0

    def get_stats(self) -> Dict[str, int]:
        """获取统计信息"""
        return {
            "cache_hits": self.cache_hits,
            "api_calls": self.api_calls,
            "cache_size": len(self.cache)
        }


def create_llm_detector(
    api_key: Optional[str] = None,
    enabled: bool = True,
    mock_mode: Optional[bool] = None
) -> LLMContradictionDetector:
    """
    创建 LLM 检测器实例

    Args:
        api_key: API key（可选）
        enabled: 是否启用 LLM 检测
        mock_mode: 是否启用模拟模式（None=自动检测，无API key时使用模拟模式）

    Returns:
        LLMContradictionDetector 实例
    """
    # 自动检测是否需要模拟模式
    if mock_mode is None:
        mock_mode = not bool(api_key and not os.environ.get("OPENAI_API_KEY"))

    llm = LLMCaller(
        model="gpt-3.5-turbo",
        api_key=api_key,
        mock_mode=mock_mode
    )
    return LLMContradictionDetector(llm, enabled=enabled)


# 默认检测器实例（延迟初始化）
_default_detector: Optional[LLMContradictionDetector] = None


def get_default_detector() -> Optional[LLMContradictionDetector]:
    """获取默认检测器实例（按需初始化）"""
    global _default_detector

    # 检查环境变量
    api_key = os.environ.get("OPENAI_API_KEY")

    if _default_detector is None:
        if api_key:
            # 使用真实 API
            _default_detector = create_llm_detector(api_key=api_key, enabled=True)
            logger.info("已初始化带 API key 的 LLM 检测器")
        else:
            # 使用模拟模式
            _default_detector = create_llm_detector(mock_mode=True, enabled=True)
            logger.info("已初始化模拟模式 LLM 检测器（无需真实 API key）")

    return _default_detector


if __name__ == "__main__":
    # 示例使用
    import sys

    # 配置日志
    logging.basicConfig(level=logging.INFO)

    # 测试模式（无需 API key）
    print("=== LLM 模块测试（模拟模式）===")

    detector = create_llm_detector(mock_mode=True, enabled=True)

    # 测试文档
    docs = [
        {"id": "doc1", "type": "EMP", "content": "诊断：急性心肌梗死"},
        {"id": "doc2", "type": "NURSING", "content": "患者主诉胸痛， Pulse 110bpm"},
        {"id": "doc3", "type": "LAB_REPORT", "content": "心电图：ST段抬高，T波倒置"},
    ]

    # 检测矛盾
    contradictions = detector.detect_contradictions(docs)
    print(f"\n发现 {len(contradictions)} 个语义矛盾:")
    for contra in contradictions:
        print(f"  - {contra['explanation']}")

    # 统计信息
    print(f"\n统计信息:")
    print(f"  缓存命中: {detector.cache_hits}")
    print(f"  API 调用: {detector.api_calls}")

    # 测试单对检测
    print("\n=== 单对检测测试 ===")
    result = detector.check_semantic_contradiction(
        text1="诊断：高血压",
        text2="血压：140/90mmHg",
        context="患者就诊记录",
        doc1_id="diag1",
        doc2_id="vital1"
    )
    print(f"结果: {result}")

    print("\n=== 测试完成 ===")
