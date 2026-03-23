"""
Exceptions package for emr-contradiction-accumulator
自定义异常类
"""


class ContradictionAccumulatorError(Exception):
    """矛盾累积器基础异常"""
    pass


class DataLoadError(ContradictionAccumulatorError):
    """数据加载异常"""
    pass


class DetectionError(ContradictionAccumulatorError):
    """检测异常"""
    pass


class PathNotFoundError(ContradictionAccumulatorError):
    """路径未找到异常"""
    pass


class ConfigurationError(ContradictionAccumulatorError):
    """配置异常"""
    pass


class LLMError(ContradictionAccumulatorError):
    """LLM 调用异常"""
    pass


class ValidationError(ContradictionAccumulatorError):
    """验证异常"""
    pass


def raise_if(condition, error_class, message):
    """
    如果条件满足则抛出异常

    Args:
        condition: 条件
        error_class: 异常类
        message: 错误消息
    """
    if condition:
        raise error_class(message)


def validate_file_exists(file_path: str):
    """
    验证文件存在

    Args:
        file_path: 文件路径

    Raises:
        PathNotFoundError: 文件不存在时
    """
    from pathlib import Path
    if not Path(file_path).exists():
        raise PathNotFoundError(f"文件不存在: {file_path}")


def validate_not_empty(value, name: str):
    """
    验证值不为空

    Args:
        value: 值
        name: 名称

    Raises:
        ValidationError: 值为空时
    """
    if value is None or (hasattr(value, '__len__') and len(value) == 0):
        raise ValidationError(f"{name} 不能为空")
