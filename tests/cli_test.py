"""
Tests for CLI tool
"""
import pytest
import json
import tempfile
import os
import sys
from click.testing import CliRunner
from pathlib import Path

from src.cli.main import cli


class TestCLITool:
    """测试 CLI 工具"""

    @pytest.fixture
    def runner(self):
        return CliRunner()

    @pytest.fixture
    def sample_json_file(self, tmp_path):
        """创建示例 JSON 文件"""
        data = {
            "documents": [
                {
                    "id": "doc1",
                    "type": "EMP",
                    "patient_id": "P001",
                    "content": "主诉：发热3天。体温：38.5℃"
                },
                {
                    "id": "doc2",
                    "type": "NURSING",
                    "patient_id": "P001",
                    "content": "体温单：第1天 36.5℃，第2天 38.2℃"
                }
            ]
        }
        temp_file = tmp_path / "test.json"
        with open(temp_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False)
        return str(temp_file)

    def test_info_command(self, runner):
        """测试 info 命令"""
        result = runner.invoke(cli, ['info'])
        assert result.exit_code == 0
        assert "emr-contradiction-accumulator" in result.output
        assert "病历矛盾累积器" in result.output

    def test_analyze_single_file_json_output(self, runner, sample_json_file, tmp_path):
        """测试单文件分析 - JSON 输出"""
        output_file = tmp_path / "output.json"

        result = runner.invoke(cli, [
            'analyze',
            '--input', sample_json_file,
            '--output', str(output_file),
            '--format', 'json'
        ])

        assert result.exit_code == 0, f"Error: {result.output}"
        assert output_file.exists()
        assert "报告已写入" in result.output

        # 验证输出文件内容
        with open(output_file, 'r', encoding='utf-8') as f:
            report = json.load(f)
        assert "patient_id" in report
        assert "contradiction_count" in report
        assert "risk_score" in report

    def test_analyze_single_file_text_output(self, runner, sample_json_file, tmp_path):
        """测试单文件分析 - 文本输出"""
        output_file = tmp_path / "output.txt"

        result = runner.invoke(cli, [
            'analyze',
            '--input', sample_json_file,
            '--output', str(output_file),
            '--format', 'text'
        ])

        assert result.exit_code == 0, f"Error: {result.output}"
        assert output_file.exists()
        # 读取文件内容验证（日志在 stderr，文件内容正确）
        with open(output_file, 'r', encoding='utf-8') as f:
            content = f.read()
        assert "病历矛盾累积器分析报告" in content

    def test_analyze_single_file_markdown_output(self, runner, sample_json_file, tmp_path):
        """测试单文件分析 - Markdown 输出"""
        output_file = tmp_path / "output.md"

        result = runner.invoke(cli, [
            'analyze',
            '--input', sample_json_file,
            '--output', str(output_file),
            '--format', 'markdown'
        ])

        assert result.exit_code == 0, f"Error: {result.output}"
        assert output_file.exists()
        with open(output_file, 'r', encoding='utf-8') as f:
            content = f.read()
        assert "# 病历矛盾累积器分析报告" in content

    def test_analyze_with_verbose(self, runner, sample_json_file, tmp_path):
        """测试详细输出模式"""
        output_file = tmp_path / "output.json"

        result = runner.invoke(cli, [
            'analyze',
            '--input', sample_json_file,
            '--output', str(output_file),
            '--verbose'
        ])

        assert result.exit_code == 0, f"Error: {result.output}"

    def test_analyze_nonexistent_file(self, runner):
        """测试分析不存在的文件"""
        result = runner.invoke(cli, [
            'analyze',
            '--input', 'nonexistent.json',
            '--output', 'output.json'
        ])

        assert result.exit_code != 0

    def test_quick_command(self, runner, sample_json_file):
        """测试快速分析命令"""
        # 日志现在输出到 stderr，JSON 在 stdout 中
        # 使用 click.testing.CliRunner 自带的分离输出
        result = runner.invoke(cli, [
            'quick',
            '--input', sample_json_file
        ], catch_exceptions=False)

        assert result.exit_code == 0, f"Error: {result.output}"

        # 日志输出到 stderr，JSON 在 stdout 中
        # 直接从 stdout 解析 JSON
        output = json.loads(result.stdout)
        assert "patient_id" in output

    def test_quick_command_verbose(self, runner, sample_json_file):
        """测试快速分析命令（详细模式）"""
        result = runner.invoke(cli, [
            'quick',
            '--input', sample_json_file,
            '--verbose'
        ])

        assert result.exit_code == 0, f"Error: {result.output}"


class TestCLIWithExampleData:
    """使用示例数据测试 CLI"""

    @pytest.fixture
    def runner(self):
        return CliRunner()

    @pytest.fixture
    def example_data_dir(self):
        """返回示例数据目录"""
        return "C:/Users/intel/Desktop/Auto/XUNHUAN-MED3/projects/round_002_20260323_181504/emr-contradiction-accumulator/data"

    def test_analyze_example_patient1(self, runner, example_data_dir, tmp_path):
        """测试分析示例患者1"""
        input_file = os.path.join(example_data_dir, "example_patient1.json")
        output_file = tmp_path / "patient1_output.json"

        result = runner.invoke(cli, [
            'analyze',
            '--input', input_file,
            '--output', str(output_file),
            '--format', 'json'
        ])

        assert result.exit_code == 0, f"Error: {result.output}"
        assert output_file.exists()

    def test_analyze_example_patient2(self, runner, example_data_dir, tmp_path):
        """测试分析示例患者2"""
        input_file = os.path.join(example_data_dir, "example_patient2.json")
        output_file = tmp_path / "patient2_output.json"

        result = runner.invoke(cli, [
            'analyze',
            '--input', input_file,
            '--output', str(output_file),
            '--format', 'json'
        ])

        assert result.exit_code == 0, f"Error: {result.output}"
        assert output_file.exists()

    def test_analyze_example_patient3(self, runner, example_data_dir, tmp_path):
        """测试分析示例患者3（应无明显矛盾）"""
        input_file = os.path.join(example_data_dir, "example_patient3.json")
        output_file = tmp_path / "patient3_output.json"

        result = runner.invoke(cli, [
            'analyze',
            '--input', input_file,
            '--output', str(output_file),
            '--format', 'json'
        ])

        assert result.exit_code == 0, f"Error: {result.output}"
        assert output_file.exists()


class TestBatchProcessing:
    """测试批量处理功能"""

    @pytest.fixture
    def runner(self):
        return CliRunner()

    @pytest.fixture
    def temp_batch_dir(self, tmp_path):
        """创建包含多个 JSON 文件的临时目录"""
        # 创建目录
        data_dir = tmp_path / "batch_data"
        data_dir.mkdir()

        # 创建多个示例文件
        for i in range(3):
            data = {
                "documents": [
                    {
                        "id": f"doc_{i}_1",
                        "type": "EMP",
                        "patient_id": f"P{i:03d}",
                        "content": f"主诉：发热{i}天"
                    }
                ]
            }
            file_path = data_dir / f"patient_{i}.json"
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False)

        return str(data_dir)

    def test_batch_processing(self, runner, temp_batch_dir, tmp_path):
        """测试批量处理"""
        output_dir = tmp_path / "batch_output"

        result = runner.invoke(cli, [
            'analyze',
            '--input', temp_batch_dir,
            '--output', str(output_dir),
            '--batch'
        ])

        assert result.exit_code == 0, f"Error: {result.output}"
        assert output_dir.exists()
        # 检查是否有汇总报告
        summary_file = output_dir / "summary.json"
        assert summary_file.exists()

    def test_batch_processing_with_format(self, runner, temp_batch_dir, tmp_path):
        """测试批量处理（指定输出格式）"""
        output_dir = tmp_path / "batch_output_txt"

        result = runner.invoke(cli, [
            'analyze',
            '--input', temp_batch_dir,
            '--output', str(output_dir),
            '--format', 'text',
            '--batch'
        ])

        assert result.exit_code == 0, f"Error: {result.output}"
        assert output_dir.exists()

    def test_directory_without_batch_flag(self, runner, temp_batch_dir):
        """测试目录不使用 batch 标志（应报错）"""
        result = runner.invoke(cli, [
            'analyze',
            '--input', temp_batch_dir,
            '--output', 'output.json'
        ])

        assert result.exit_code != 0
        assert "需要使用 --batch 参数" in result.output


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
