"""
Utils package for emr-contradiction-accumulator
工具函数模块
"""
import logging
import os
from pathlib import Path
from typing import Optional


def get_logger(name: str, level: Optional[str] = None) -> logging.Logger:
    """
    获取logger实例

    Args:
        name: logger 名称
        level: 日志级别（DEBUG, INFO, WARNING, ERROR）

    Returns:
        logging.Logger 实例
    """
    import sys
    logger = logging.getLogger(name)

    if level is None:
        level = os.environ.get('LOG_LEVEL', 'INFO')

    # 设置级别
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    logger.setLevel(numeric_level)

    # 如果还没有 handler，添加一个
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stderr)  # 输出到 stderr
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    return logger


def setup_logger(level: str = "INFO", log_file: Optional[str] = None):
    """
    设置全局 logger

    Args:
        level: 日志级别
        log_file: 可选的日志文件路径
    """
    import sys
    numeric_level = getattr(logging, level.upper(), logging.INFO)

    # 根 logger
    root_logger = logging.getLogger()
    root_logger.setLevel(numeric_level)

    # 清空现有 handlers
    root_logger.handlers.clear()

    # 控制台 handler - 输出到 stderr 以避免干扰 stdout 的 JSON 输出
    console_handler = logging.StreamHandler(sys.stderr)
    console_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    console_handler.setFormatter(console_formatter)
    root_logger.addHandler(console_handler)

    # 文件 handler（可选）
    if log_file:
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        file_handler = logging.FileHandler(log_file, encoding='utf-8')
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        file_handler.setFormatter(file_formatter)
        root_logger.addHandler(file_handler)


def ensure_directory(path: str):
    """
    确保目录存在

    Args:
        path: 目录路径
    """
    Path(path).mkdir(parents=True, exist_ok=True)


def format_time_delta(seconds: float) -> str:
    """
    格式化时间间隔

    Args:
        seconds: 秒数

    Returns:
        格式化的时间字符串
    """
    if seconds < 60:
        return f"{seconds:.1f}秒"
    elif seconds < 3600:
        minutes = seconds / 60
        return f"{minutes:.1f}分钟"
    else:
        hours = seconds / 3600
        return f"{hours:.1f}小时"


if __name__ == "__main__":
    # 示例使用
    logger = get_logger("test")
    logger.info("测试日志")
    logger.debug("调试日志")
    logger.warning("警告日志")
