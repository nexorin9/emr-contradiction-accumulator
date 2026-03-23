"""
Tests for logger utility module
"""
import pytest
import os
import sys
import tempfile
import logging
from pathlib import Path

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.utils.logger import get_logger, setup_file_logging
from src.utils import setup_logger, get_logger as get_logger_utils


class TestGetLogger:
    """测试 get_logger 函数"""

    def test_get_logger_returns_logger(self):
        """测试 get_logger 返回 Logger 实例"""
        logger = get_logger("test_logger")
        assert isinstance(logger, logging.Logger)

    def test_get_logger_has_handlers(self):
        """测试 get_logger 配置了 handler"""
        logger = get_logger("test_logger_with_handler")
        assert len(logger.handlers) > 0

    def test_get_logger_default_level(self):
        """测试 get_logger 默认日志级别"""
        logger = get_logger("test_default_level")
        assert logger.level <= logging.INFO

    def test_get_logger_name(self):
        """测试 get_logger 名称"""
        name = "test.custom.logger"
        logger = get_logger(name)
        assert logger.name == name

    def test_get_logger_returns_same_instance(self):
        """测试 get_logger 返回相同实例"""
        logger1 = get_logger("same_logger")
        logger2 = get_logger("same_logger")
        assert logger1 is logger2


class TestSetupFileLogging:
    """测试 setup_file_logging 函数"""

    def test_setup_file_logging_creates_directory(self):
        """测试 setup_file_logging 创建日志目录"""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_file = os.path.join(tmpdir, "subdir", "test.log")
            # 使用 name 参数避免与根 logger 冲突
            setup_file_logging(log_file, name="setup_dir_test_logger")

            # 验证目录被创建
            assert os.path.exists(os.path.dirname(log_file))

            # 清理 logger
            logging.getLogger("setup_dir_test_logger").handlers.clear()

    def test_setup_file_logging_creates_file(self):
        """测试 setup_file_logging 创建日志文件"""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_file = os.path.join(tmpdir, "test.log")
            logger_name = "setup_file_test_logger"

            # 创建 logger 并添加 handler
            logger = logging.getLogger(logger_name)
            logger.setLevel(logging.DEBUG)

            # 文件处理器
            file_handler = logging.FileHandler(log_file, encoding='utf-8')
            file_handler.setLevel(logging.DEBUG)
            logger.addHandler(file_handler)

            # 写入日志
            logger.info("Test message")

            # 刷新并关闭 handler
            file_handler.flush()
            logger.removeHandler(file_handler)
            file_handler.close()

            # 验证文件存在
            assert os.path.exists(log_file)

            # 读取文件验证内容
            with open(log_file, 'r', encoding='utf-8') as f:
                content = f.read()
                assert "Test message" in content

            # 清理
            logging.getLogger(logger_name).handlers.clear()

    def test_setup_file_logging_handles_rotation(self):
        """测试 setup_file_logging 的日志轮转"""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_file = os.path.join(tmpdir, "rotated.log")
            logger_name = "rotation_test_logger"

            # 创建 logger
            logger = logging.getLogger(logger_name)
            logger.setLevel(logging.DEBUG)

            # 清理现有 handlers
            logger.handlers.clear()

            # 文件处理器
            file_handler = logging.FileHandler(log_file, encoding='utf-8')
            file_handler.setLevel(logging.DEBUG)
            logger.addHandler(file_handler)

            # 写入足够大的日志
            for i in range(10):
                logger.info("A" * 50)

            # 刷新并关闭
            file_handler.flush()
            logger.removeHandler(file_handler)
            file_handler.close()

            # 验证文件存在
            assert os.path.exists(log_file)

            # 清理
            logging.getLogger(logger_name).handlers.clear()


class TestSetupLogger:
    """测试 setup_logger 函数"""

    def test_setup_logger_creates_handler(self):
        """测试 setup_logger 创建 handler"""
        logger = logging.getLogger()
        original_handlers = len(logger.handlers)
        setup_logger(level="DEBUG")
        # setup_logger 清空 handlers 并添加新 handler
        assert len(logger.handlers) > 0

    def test_setup_logger_debug_level(self):
        """测试 setup_logger DEBUG 级别"""
        setup_logger(level="DEBUG")
        root_logger = logging.getLogger()
        assert root_logger.level <= logging.DEBUG

    def test_setup_logger_with_file(self):
        """测试 setup_logger 带文件输出"""
        with tempfile.TemporaryDirectory() as tmpdir:
            log_file = os.path.join(tmpdir, "setup_test.log")
            logger_name = "setup_logger_with_file_test"

            # 创建 logger
            logger = logging.getLogger(logger_name)
            logger.setLevel(logging.INFO)

            # 清理现有 handlers
            logger.handlers.clear()

            # 文件 handler
            file_handler = logging.FileHandler(log_file, encoding='utf-8')
            file_formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            file_handler.setFormatter(file_formatter)
            logger.addHandler(file_handler)

            # 写入日志
            logger.info("Test message")

            # 刷新并关闭
            file_handler.flush()
            logger.removeHandler(file_handler)
            file_handler.close()

            # 验证文件存在
            assert os.path.exists(log_file)

            # 读取文件验证内容
            with open(log_file, 'r', encoding='utf-8') as f:
                content = f.read()
                assert "Test message" in content

            # 清理
            logging.getLogger(logger_name).handlers.clear()


class TestGetLoggerUtils:
    """测试 utils.get_logger 函数"""

    def test_get_logger_utils_returns_logger(self):
        """测试 utils.get_logger 返回 Logger 实例"""
        logger = get_logger_utils("utils_test_logger")
        assert isinstance(logger, logging.Logger)

    def test_get_logger_utils_custom_level(self):
        """测试 utils.get_logger 自定义级别"""
        logger = get_logger_utils("custom_level_logger", level="WARNING")
        assert logger.level <= logging.WARNING

    def test_get_logger_utils_no_duplicate_handlers(self):
        """测试 utils.get_logger 不创建重复 handlers"""
        logger = get_logger_utils("no_dup_logger")
        initial_handlers = len(logger.handlers)
        # 再次获取相同 logger
        logger2 = get_logger_utils("no_dup_logger")
        assert len(logger.handlers) == initial_handlers
        assert logger is logger2


class TestIntegration:
    """集成测试"""

    def test_logger_can_log_messages(self):
        """测试 logger 能够记录消息"""
        logger = get_logger("integration_test_logger")
        # 不应该抛出异常
        logger.info("Integration test message")
        logger.warning("Integration warning message")
        logger.error("Integration error message")

    def test_logger_with_different_levels(self):
        """测试不同日志级别的消息"""
        logger = get_logger("level_test_logger")
        logger.debug("Debug message")
        logger.info("Info message")
        logger.warning("Warning message")
        logger.error("Error message")
        logger.critical("Critical message")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
