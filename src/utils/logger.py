"""
Logger utility module
日志工具模块
"""
import logging
import os
import sys
from typing import Optional

# 日志级别
LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO').upper()

# 日志格式
LOG_FORMAT = logging.Formatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)


class StdoutFilter(logging.Filter):
    """过滤器：阻止日志输出到 stdout（仅允许输出到 stderr）"""

    def __init__(self):
        super().__init__()
        self.stderr_handler = None

    def filter(self, record):
        # 允许所有日志记录通过，但由 handler 决定输出目标
        return True


def get_logger(name: str, level: Optional[str] = None) -> logging.Logger:
    """
    获取配置好的 logger 实例

    Args:
        name: logger 名称（通常使用 __name__）
        level: 可选的日志级别（DEBUG, INFO, WARNING, ERROR）

    Returns:
        配置好的 logging.Logger 实例
    """
    logger = logging.getLogger(name)

    # 如果已经配置过，直接返回
    if logger.handlers:
        return logger

    # 设置默认级别
    if level is not None:
        logger.setLevel(getattr(logging, level.upper(), logging.INFO))
    else:
        logger.setLevel(getattr(logging, LOG_LEVEL, logging.INFO))

    # 控制台处理器 - 输出到 stderr 以避免干扰 stdout 的 JSON 输出
    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setLevel(logging.DEBUG)
    console_handler.setFormatter(LOG_FORMAT)
    logger.addHandler(console_handler)

    return logger


def setup_file_logging(log_file: str, max_bytes: int = 10 * 1024 * 1024, backup_count: int = 5, name: str = "file_logger"):
    """
    设置文件日志输出（可选，用于生产环境）

    Args:
        log_file: 日志文件路径
        max_bytes: 单个日志文件最大字节数
        backup_count: 保留的日志文件数量
        name: logger 名称
    """
    # 确保日志目录存在
    log_dir = os.path.dirname(log_file)
    if log_dir and not os.path.exists(log_dir):
        os.makedirs(log_dir, exist_ok=True)

    # 获取 logger
    logger = logging.getLogger(name)
    if not logger.handlers:
        logger.setLevel(logging.DEBUG)

    # 检查是否已添加文件 handler
    for handler in logger.handlers:
        if isinstance(handler, logging.FileHandler):
            # 如果已经是相同的文件，跳过
            if hasattr(handler, 'baseFilename') and handler.baseFilename == os.path.abspath(log_file):
                return
            # 否则移除旧 handler
            logger.removeHandler(handler)

    # 文件处理器（不使用轮转以避免 Windows 文件锁定问题）
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(LOG_FORMAT)
    logger.addHandler(file_handler)
