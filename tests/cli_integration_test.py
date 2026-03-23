#!/usr/bin/env python
"""
CLI integration tests for emr-contradiction-accumulator
命令行工具集成测试
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

# 项目目录
project_root = Path(__file__).parent.parent
data_dir = project_root / "data"
output_dir = project_root / "output"


@pytest.fixture
def demo_file():
    """示例数据文件路径"""
    return data_dir / "example_patient1.json"


@pytest.fixture
def temp_output_dir(tmp_path):
    """临时输出目录"""
    return tmp_path / "output"


def run_cli(args: list, use_subcommand: bool = True):
    """运行 CLI 命令

    Args:
        args: CLI 参数列表
        use_subcommand: 是否自动添加子命令（analyze）。对于 global options（--version, --help）设为 False
    """
    # Global options 不能放在子命令后面
    global_options = {'--version', '--help'}

    cmd = [sys.executable, "-m", "src.cli.main"]

    # 如果没有 global options 且 args 以 subcommand 开头，则不额外添加 analyze
    if use_subcommand and args and not any(arg in global_options for arg in args):
        # 如果 args 不包含子命令，自动添加 analyze
        if not any(arg in ['analyze', 'quick', 'info'] for arg in args):
            cmd.append('analyze')

    cmd.extend(args)
    result = subprocess.run(cmd, capture_output=True, text=True, cwd=project_root, encoding='utf-8', errors='ignore')
    return result


class TestCLIAnalyzeCommand:
    """测试 analyze 命令"""

    def test_analyze_single_file_json_output(self, demo_file, tmp_path):
        """测试单文件分析 - JSON 输出"""
        output_file = tmp_path / "report.json"
        result = run_cli(["--input", str(demo_file), "--output", str(output_file)])

        assert result.returncode == 0, f"CLI 执行失败: {result.stderr}"
        assert output_file.exists(), "输出文件未创建"

        # 验证 JSON 格式
        with open(output_file, encoding='utf-8') as f:
            report = json.load(f)

        assert "patient_id" in report
        assert "document_count" in report
        assert "contradiction_count" in report
        assert "risk_score" in report

    def test_analyze_single_file_text_output(self, demo_file, tmp_path):
        """测试单文件分析 - Text 输出"""
        output_file = tmp_path / "report.txt"
        result = run_cli(["--input", str(demo_file), "--output", str(output_file), "--format", "text"])

        assert result.returncode == 0, f"CLI 执行失败: {result.stderr}"
        assert output_file.exists(), "输出文件未创建"

        content = output_file.read_text(encoding='utf-8')
        assert "患者ID" in content or "patient_id" in content.lower()

    def test_analyze_single_file_markdown_output(self, demo_file, tmp_path):
        """测试单文件分析 - Markdown 输出"""
        output_file = tmp_path / "report.md"
        result = run_cli(["--input", str(demo_file), "--output", str(output_file), "--format", "markdown"])

        assert result.returncode == 0, f"CLI 执行失败: {result.stderr}"
        assert output_file.exists(), "输出文件未创建"

        content = output_file.read_text(encoding='utf-8')
        assert "# " in content  # Markdown 标题

    def test_analyze_without_batch_flag_should_fail_for_directory(self, tmp_path):
        """测试目录输入 Without --batch 标志应失败"""
        result = run_cli(["--input", str(data_dir), "--output", str(tmp_path / "output.json")])

        assert result.returncode != 0
        assert "目录" in result.stdout or "error" in result.stdout.lower()

    def test_analyze_directory_with_batch_flag(self, tmp_path):
        """测试目录输入 With --batch 标志"""
        output_dir = tmp_path / "output"
        result = run_cli(["--input", str(data_dir), "--output", str(output_dir), "--batch"])

        assert result.returncode == 0, f"CLI 执行失败: {result.stderr}"
        assert output_dir.exists(), "输出目录未创建"

        # 验证至少有一个报告文件
        json_files = list(output_dir.glob("*.json"))
        assert len(json_files) > 0, "未生成任何报告文件"

    def test_verbose_mode(self, demo_file, tmp_path):
        """测试详细输出模式"""
        output_file = tmp_path / "report.json"
        result = run_cli(["--input", str(demo_file), "--output", str(output_file), "--verbose"])

        assert result.returncode == 0, f"CLI 执行失败: {result.stderr}"
        # 详细模式应该输出更多日志信息
        assert result.stdout or result.stderr


class TestCLIQuickCommand:
    """测试 quick 命令"""

    def test_quick_command_json_output(self, demo_file):
        """测试 quick 命令 - JSON 输出到 stdout"""
        result = run_cli(["quick", "--input", str(demo_file)])

        assert result.returncode == 0, f"CLI 执行失败: {result.stderr}"

        # 解析 stdout 中的 JSON
        try:
            report = json.loads(result.stdout)
        except json.JSONDecodeError:
            pytest.fail(f"stdout 不是有效的 JSON: {result.stdout}")

        assert "patient_id" in report
        assert "contradiction_count" in report

    def test_quick_command_with_verbose(self, demo_file):
        """测试 quick 命令 With verbose 模式"""
        result = run_cli(["quick", "--input", str(demo_file), "--verbose"])

        assert result.returncode == 0, f"CLI 执行失败: {result.stderr}"


class TestCLIInfoCommand:
    """测试 info 命令"""

    def test_info_command(self):
        """测试 info 命令输出"""
        result = run_cli(["info"])

        assert result.returncode == 0
        assert "emr-contradiction-accumulator" in result.stdout
        assert "矛盾" in result.stdout or "contradiction" in result.stdout.lower()


class TestCLIVersion:
    """测试版本信息"""

    def test_version_output(self):
        """测试版本号输出"""
        result = run_cli(["--version"])

        assert result.returncode == 0
        assert "0.1.0" in result.stdout


class TestCLIHelp:
    """测试帮助信息"""

    def test_help_output(self):
        """测试帮助输出"""
        result = run_cli(["--help"])

        assert result.returncode == 0
        assert "analyze" in result.stdout
        assert "quick" in result.stdout
        assert "info" in result.stdout
