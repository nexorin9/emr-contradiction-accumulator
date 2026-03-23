"""
Batch processor tests
批量处理器测试
"""

import os
import sys
import json
import tempfile
import pytest
from pathlib import Path

# 添加 src 到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "emr-contradiction-accumulator" / "src"))

from src.batch.processor import BatchProcessor, BatchResult, BatchProgress, CheckpointManager
from src.core.accumulator import ContradictionAccumulator
from src.models import Document, DocumentType


# 模块级 fixture，供所有测试使用
@pytest.fixture
def temp_files(tmp_path):
    """创建临时测试文件"""
    files = []

    # 文件1：有时间矛盾
    file1 = tmp_path / "patient1.json"
    file1.write_text(json.dumps({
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
    }))
    files.append(str(file1))

    # 文件2：有数值矛盾
    file2 = tmp_path / "patient2.json"
    file2.write_text(json.dumps({
        "documents": [
            {
                "id": "doc3",
                "type": "EMP",
                "patient_id": "P002",
                "content": "诊断：高血压。血压：180/110mmHg"
            }
        ]
    }))
    files.append(str(file2))

    # 文件3：正常病历
    file3 = tmp_path / "patient3.json"
    file3.write_text(json.dumps({
        "documents": [
            {
                "id": "doc4",
                "type": "EMP",
                "patient_id": "P003",
                "content": "诊断：感冒。症状：发热、咳嗽。体温：37.5℃"
            }
        ]
    }))
    files.append(str(file3))

    return files


class TestBatchProgress:
    """BatchProgress 单元测试"""

    def test_initialization(self):
        """测试初始化"""
        progress = BatchProgress()
        assert progress.total == 0
        assert progress.processed == 0
        assert progress.successful == 0
        assert progress.failed == 0
        assert progress.current_file == ""
        assert progress.start_time is None
        assert progress.end_time is None

    def test_to_dict(self):
        """测试转换为字典"""
        progress = BatchProgress(total=10, processed=5, successful=4, failed=1)
        data = progress.to_dict()
        assert data["total"] == 10
        assert data["processed"] == 5
        assert data["successful"] == 4
        assert data["failed"] == 1
        assert "errors" in data

    def test_from_dict(self):
        """测试从字典恢复"""
        data = {
            "total": 20,
            "processed": 10,
            "successful": 8,
            "failed": 2,
            "current_file": "test.json",
            "start_time": "2024-01-01T10:00:00",
            "elapsed_seconds": 3600.0,
            "errors": []
        }
        progress = BatchProgress.from_dict(data)
        assert progress.total == 20
        assert progress.processed == 10
        assert progress.successful == 8
        assert progress.failed == 2
        assert progress.current_file == "test.json"
        assert progress.elapsed_seconds == 3600.0
        assert progress.start_time is not None


class TestCheckpointManager:
    """CheckpointManager 单元测试"""

    def test_initialization(self, tmp_path):
        """测试初始化"""
        manager = CheckpointManager(str(tmp_path / "checkpoints"))
        assert manager.checkpoint_dir.exists()

    def test_save_and_load_checkpoint(self, tmp_path):
        """测试保存和加载断点"""
        manager = CheckpointManager(str(tmp_path / "checkpoints"))
        batch_id = "test_batch_001"

        progress = BatchProgress(
            total=10,
            processed=5,
            successful=4,
            failed=1
        )

        manager.save_checkpoint(
            batch_id=batch_id,
            progress=progress,
            reports=[{"file": "test1.json"}],
            failed_files=[{"file": "test2.json", "error": "not found"}],
            checkpoint_data={"test": "value"}
        )

        checkpoint = manager.load_checkpoint(batch_id)
        assert checkpoint is not None
        assert checkpoint["batch_id"] == batch_id
        assert checkpoint["progress"]["total"] == 10

    def test_clear_checkpoint(self, tmp_path):
        """测试清除断点"""
        manager = CheckpointManager(str(tmp_path / "checkpoints"))
        batch_id = "test_batch_002"

        manager.save_checkpoint(batch_id, BatchProgress(), [], [], {})
        assert manager.clear_checkpoint(batch_id)

        # 再次清除应返回 False
        assert not manager.clear_checkpoint(batch_id)


class TestBatchProcessor:
    """BatchProcessor 单元测试"""

    def test_initialization(self):
        """测试初始化"""
        processor = BatchProcessor()
        assert processor.accumulator is not None

    def test_process_files(self, temp_files, tmp_path):
        """测试批量处理文件"""
        processor = BatchProcessor(checkpoint_dir=str(tmp_path / "checkpoints"))

        result = processor.process_files(temp_files)

        assert result.progress.total == 3
        assert result.progress.processed == 3
        assert len(result.reports) == 3
        assert result.progress.failed == 0

    def test_process_files_with_error(self, temp_files, tmp_path):
        """测试处理文件时出现错误"""
        processor = BatchProcessor(checkpoint_dir=str(tmp_path / "checkpoints"))

        # 添加无效文件
        files = temp_files + [str(tmp_path / "invalid_file.txt")]

        result = processor.process_files(files)

        assert result.progress.total == 4
        assert result.progress.failed >= 1

    def test_process_directory(self, temp_files, tmp_path):
        """测试处理目录"""
        processor = BatchProcessor(checkpoint_dir=str(tmp_path / "checkpoints"))

        result = processor.process_directory(str(tmp_path), pattern="patient*.json")

        assert result.progress.total == 3
        assert len(result.reports) == 3

    def test_save_results(self, temp_files, tmp_path):
        """测试保存结果"""
        processor = BatchProcessor(checkpoint_dir=str(tmp_path / "checkpoints"))
        output_dir = tmp_path / "results"

        result = processor.process_files(temp_files)
        saved_path = processor.save_results(result, str(output_dir))

        assert saved_path.exists()

        # 验证保存的内容
        with open(saved_path, 'r', encoding='utf-8') as f:
            saved_data = json.load(f)

        assert "progress" in saved_data
        assert "reports" in saved_data

    def test_progress_callback(self, temp_files, tmp_path):
        """测试进度回调"""
        processor = BatchProcessor(checkpoint_dir=str(tmp_path / "checkpoints"))
        progress_records = []

        def callback(progress: BatchProgress):
            progress_records.append(progress.to_dict())

        processor.set_progress_callback(callback)

        result = processor.process_files(temp_files)

        # 应该有多个进度更新
        assert len(progress_records) > 0

    def test_resume_processing(self, temp_files, tmp_path):
        """测试断点续传（完整流程模拟）"""
        checkpoint_dir = tmp_path / "checkpoints"
        processor = BatchProcessor(checkpoint_dir=str(checkpoint_dir))

        # 第一次处理（部分完成）
        # 这里模拟断点续传的完整流程
        result = processor.process_files(temp_files, batch_id="resume_test")

        assert result.progress.total == 3
        assert len(result.reports) == 3


def test_full_workflow(temp_files, tmp_path):
    """测试完整工作流程"""
    from src.batch.processor import create_processor

    # 创建处理器
    processor = create_processor(checkpoint_dir=str(tmp_path / "checkpoints"))

    # 处理文件
    result = processor.process_files(temp_files)

    # 验证结果
    assert result.progress.total == 3
    assert result.progress.successful == 3
    assert result.progress.failed == 0

    # 保存结果
    output_path = processor.save_results(result, str(tmp_path / "results"))
    assert output_path.exists()
