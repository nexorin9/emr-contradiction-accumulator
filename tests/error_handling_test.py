"""
Tests for error handling and validation module
"""
import pytest
import sys
from pathlib import Path

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.exceptions import (
    ContradictionAccumulatorError,
    DataLoadError,
    DetectionError,
    PathNotFoundError,
    ConfigurationError,
    LLMError,
    ValidationError,
    raise_if,
    validate_file_exists,
    validate_not_empty
)


class TestExceptionClasses:
    """测试自定义异常类"""

    def test_contradiction_accumulator_error_base(self):
        """测试 ContradictionAccumulatorError 基类"""
        error = ContradictionAccumulatorError("Base error")
        assert isinstance(error, Exception)
        assert str(error) == "Base error"

    def test_data_load_error_inherits_base(self):
        """测试 DataLoadError 继承自基类"""
        error = DataLoadError("Data load error")
        assert isinstance(error, ContradictionAccumulatorError)
        assert isinstance(error, Exception)

    def test_detection_error_inherits_base(self):
        """测试 DetectionError 继承自基类"""
        error = DetectionError("Detection error")
        assert isinstance(error, ContradictionAccumulatorError)
        assert isinstance(error, Exception)

    def test_path_not_found_error_inherits_base(self):
        """测试 PathNotFoundError 继承自基类"""
        error = PathNotFoundError("Path not found error")
        assert isinstance(error, ContradictionAccumulatorError)
        assert isinstance(error, Exception)

    def test_configuration_error_inherits_base(self):
        """测试 ConfigurationError 继承自基类"""
        error = ConfigurationError("Configuration error")
        assert isinstance(error, ContradictionAccumulatorError)
        assert isinstance(error, Exception)

    def test_llm_error_inherits_base(self):
        """测试 LLMError 继承自基类"""
        error = LLMError("LLM error")
        assert isinstance(error, ContradictionAccumulatorError)
        assert isinstance(error, Exception)

    def test_validation_error_inherits_base(self):
        """测试 ValidationError 继承自基类"""
        error = ValidationError("Validation error")
        assert isinstance(error, ContradictionAccumulatorError)
        assert isinstance(error, Exception)


class TestRaiseIfFunction:
    """测试 raise_if 函数"""

    def test_raise_if_condition_true(self):
        """测试 raise_if 条件为真时抛出异常"""
        with pytest.raises(ValueError) as exc_info:
            raise_if(True, ValueError, "Condition is true")
        assert str(exc_info.value) == "Condition is true"

    def test_raise_if_condition_false(self):
        """测试 raise_if 条件为假时不抛出异常"""
        # 不应该抛出异常
        raise_if(False, ValueError, "This should not be raised")

    def test_raise_if_with_custom_exception(self):
        """测试 raise_if 自定义异常"""
        with pytest.raises(DataLoadError) as exc_info:
            raise_if(True, DataLoadError, "Custom error")
        assert "Custom error" in str(exc_info.value)


class TestValidateFileExists:
    """测试 validate_file_exists 函数"""

    def test_validate_file_exists_success(self):
        """测试 validate_file_exists 成功（文件存在）"""
        # 使用自身作为测试文件
        test_file = __file__
        # 不应该抛出异常
        validate_file_exists(test_file)

    def test_validate_file_exists_not_found(self):
        """测试 validate_file_exists 文件不存在"""
        with pytest.raises(PathNotFoundError) as exc_info:
            validate_file_exists("/path/to/nonexistent/file.txt")
        assert "文件不存在" in str(exc_info.value)
        assert "/path/to/nonexistent/file.txt" in str(exc_info.value)


class TestValidateNotEmpty:
    """测试 validate_not_empty 函数"""

    def test_validate_not_empty_success_string(self):
        """测试 validate_not_empty 成功（非空字符串）"""
        # 不应该抛出异常
        validate_not_empty("test string", "test_value")

    def test_validate_not_empty_success_list(self):
        """测试 validate_not_empty 成功（非空列表）"""
        # 不应该抛出异常
        validate_not_empty([1, 2, 3], "test_list")

    def test_validate_not_empty_success_dict(self):
        """测试 validate_not_empty 成功（非空字典）"""
        # 不应该抛出异常
        validate_not_empty({"key": "value"}, "test_dict")

    def test_validate_not_empty_none(self):
        """测试 validate_not_empty None 值"""
        with pytest.raises(ValidationError) as exc_info:
            validate_not_empty(None, "test_value")
        assert "不能为空" in str(exc_info.value)

    def test_validate_not_empty_empty_string(self):
        """测试 validate_not_empty 空字符串"""
        with pytest.raises(ValidationError) as exc_info:
            validate_not_empty("", "test_value")
        assert "不能为空" in str(exc_info.value)

    def test_validate_not_empty_empty_list(self):
        """测试 validate_not_empty 空列表"""
        with pytest.raises(ValidationError) as exc_info:
            validate_not_empty([], "test_list")
        assert "不能为空" in str(exc_info.value)

    def test_validate_not_empty_empty_dict(self):
        """测试 validate_not_empty 空字典"""
        with pytest.raises(ValidationError) as exc_info:
            validate_not_empty({}, "test_dict")
        assert "不能为空" in str(exc_info.value)

    def test_validate_not_empty_zero(self):
        """测试 validate_not_empty 0（应该通过，因为 0 is not None）"""
        # 0 应该通过验证（不是 None 或空容器）
        validate_not_empty(0, "test_value")

    def test_validate_not_empty_false(self):
        """测试 validate_not_empty False（应该通过）"""
        # False 应该通过验证
        validate_not_empty(False, "test_value")


class TestIntegration:
    """集成测试"""

    def test_exception_can_be_caught(self):
        """测试异常可以被捕获"""
        try:
            raise DataLoadError("Test error")
            assert False, "Should have raised exception"
        except DataLoadError as e:
            assert "Test error" in str(e)
        except ContradictionAccumulatorError:
            assert False, "Should catch specific exception first"

    def test_all_exceptions_inherit_base(self):
        """测试所有异常都继承自基类"""
        exceptions = [
            (DataLoadError("test"), DataLoadError),
            (DetectionError("test"), DetectionError),
            (PathNotFoundError("test"), PathNotFoundError),
            (ConfigurationError("test"), ConfigurationError),
            (LLMError("test"), LLMError),
            (ValidationError("test"), ValidationError),
        ]

        for error, error_class in exceptions:
            assert isinstance(error, ContradictionAccumulatorError), \
                f"{error_class.__name__} should inherit ContradictionAccumulatorError"

    def test_raise_if_with_all_exception_types(self):
        """测试 raise_if 与所有异常类型配合"""
        exception_types = [
            DataLoadError,
            DetectionError,
            PathNotFoundError,
            ConfigurationError,
            LLMError,
            ValidationError,
        ]

        for exc_type in exception_types:
            with pytest.raises(Exception) as exc_info:
                raise_if(True, exc_type, "Test message")
            assert isinstance(exc_info.value, exc_type), \
                f"Should raise {exc_type.__name__}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
