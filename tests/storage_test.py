"""
Storage module unit tests
报告存储模块单元测试
"""
import json
import os
import tempfile
import time
from datetime import datetime, timedelta

import pytest

from src.storage import (
    InMemoryReportStore,
    FileReportStore,
    ReportManager,
    ReportCleanup,
    create_report_store,
)


class TestInMemoryReportStore:
    """内存报告存储单元测试"""

    def test_save_and_get_report(self):
        """测试保存和获取报告"""
        store = InMemoryReportStore()
        report_id = "test_report_1"
        test_report = {"patient_id": "P001", "score": 5.0}

        store.save_report(report_id, test_report)
        retrieved = store.get_report(report_id)

        assert retrieved is not None
        assert retrieved["patient_id"] == "P001"
        assert retrieved["score"] == 5.0

    def test_get_nonexistent_report(self):
        """测试获取不存在的报告"""
        store = InMemoryReportStore()
        result = store.get_report("nonexistent_id")
        assert result is None

    def test_list_reports(self):
        """测试列出报告"""
        store = InMemoryReportStore()
        for i in range(5):
            store.save_report(f"report_{i}", {"index": i})

        reports = store.list_reports(limit=3)

        assert len(reports) == 3
        assert all("report_id" in r for r in reports)
        assert all("created_at" in r for r in reports)

    def test_clear_store(self):
        """测试清空存储"""
        store = InMemoryReportStore()
        store.save_report("report_1", {"test": "data"})
        store.save_report("report_2", {"test": "data"})

        store.clear()
        assert len(store._reports) == 0

    def test_max_size_eviction(self):
        """测试最大容量限制和自动清除"""
        store = InMemoryReportStore(max_size=2)
        store.save_report("report_1", {"data": 1})
        store.save_report("report_2", {"data": 2})
        store.save_report("report_3", {"data": 3})  # 应触发清除

        assert len(store._reports) == 2
        # 最旧的报告应被清除
        assert store.get_report("report_1") is None


class TestFileReportStore:
    """文件报告存储单元测试"""

    def test_save_and_get_report(self, tmp_path):
        """测试保存和获取报告"""
        store = FileReportStore(directory=str(tmp_path))
        report_id = "test_report_1"
        test_report = {"patient_id": "P001", "score": 5.0}

        store.save_report(report_id, test_report)
        retrieved = store.get_report(report_id)

        assert retrieved is not None
        assert retrieved["patient_id"] == "P001"
        assert retrieved["score"] == 5.0

    def test_get_nonexistent_report(self, tmp_path):
        """测试获取不存在的报告"""
        store = FileReportStore(directory=str(tmp_path))
        result = store.get_report("nonexistent_id")
        assert result is None

    def test_list_reports(self, tmp_path):
        """测试列出报告"""
        store = FileReportStore(directory=str(tmp_path))
        for i in range(3):
            store.save_report(f"report_{i}", {"index": i})

        reports = store.list_reports(limit=2)

        assert len(reports) == 2
        assert all("report_id" in r for r in reports)

    def test_clear_store(self, tmp_path):
        """测试清空存储"""
        store = FileReportStore(directory=str(tmp_path))
        store.save_report("report_1", {"data": 1})
        store.save_report("report_2", {"data": 2})

        store.clear()
        assert len(list(tmp_path.glob("*.json"))) == 0

    def test_directory_creation(self, tmp_path):
        """测试目录自动创建"""
        new_dir = tmp_path / "new_subdir"
        store = FileReportStore(directory=str(new_dir))
        store.save_report("report_1", {"data": 1})

        assert new_dir.exists()
        assert (new_dir / "report_1.json").exists()


class TestReportManager:
    """报告管理器单元测试"""

    def test_in_memory_mode(self):
        """测试内存模式"""
        manager = ReportManager(use_persistence=False)
        assert isinstance(manager._store, InMemoryReportStore)

        manager.save_report("report_1", {"test": "data"})
        report = manager.get_report("report_1")
        assert report is not None

    def test_file_mode(self, tmp_path):
        """测试文件模式"""
        manager = ReportManager(use_persistence=True)
        # FileReportStore uses default directory, we need to check file exists
        manager.save_report("report_1", {"test": "data", "metadata": {"created_at": datetime.now().isoformat()}})

        # Check file is created in defaults directory
        report = manager.get_report("report_1")
        assert report is not None
        assert report["test"] == "data"

    def test_list_reports(self):
        """测试列出报告"""
        manager = ReportManager(use_persistence=False)
        for i in range(3):
            manager.save_report(f"report_{i}", {"index": i})

        reports = manager.list_reports()
        assert len(reports) == 3

    def test_clear(self):
        """测试清空"""
        manager = ReportManager(use_persistence=False)
        manager.save_report("report_1", {"data": 1})
        manager.clear()

        assert manager.get_report("report_1") is None


class TestReportCleanup:
    """报告清理器单元测试"""

    def test_is_expired(self):
        """测试过期检查"""
        cleanup = ReportCleanup(max_age_seconds=3600)

        # Recent report should not be expired
        recent_time = datetime.now().isoformat()
        assert not cleanup.is_expired(recent_time)

        # Old report should be expired
        old_time = (datetime.now() - timedelta(hours=2)).isoformat()
        assert cleanup.is_expired(old_time)

    def test_cleanup_in_memory(self):
        """测试清理内存存储 - 过期报告被清除"""
        cleanup = ReportCleanup(max_age_seconds=3600)  # 1小时过期

        store = InMemoryReportStore()
        # 手动创建一个很旧的报告（2小时前）
        very_old_time = (datetime.now() - timedelta(hours=2)).isoformat()
        store._reports["old_report"] = {"report": {"data": 2}, "created_at": very_old_time}

        cleanup.cleanup_in_memory(store)

        # old_report 应该被移除
        assert store.get_report("old_report") is None  # Expired

        # 添加一个新报告
        store.save_report("new_report", {"data": 3})
        assert store.get_report("new_report") is not None  # Should exist

    def test_cleanup_file_store(self, tmp_path):
        """测试清理文件存储 - 过期文件被删除"""
        cleanup = ReportCleanup(max_age_seconds=3600)  # 1小时过期

        store = FileReportStore(directory=str(tmp_path))

        # 创建一个过期的文件（2小时前）
        old_file = tmp_path / "old.json"
        old_time = (datetime.now() - timedelta(hours=2)).isoformat()
        old_file.write_text(json.dumps({"data": 2, "metadata": {"created_at": old_time}}))

        # 创建一个新文件
        store.save_report("new", {"data": 1, "metadata": {"created_at": datetime.now().isoformat()}})

        cleanup.cleanup_file_store(store)

        # old 文件应该被移除，new 文件应该保留
        assert (tmp_path / "new.json").exists()
        assert not (tmp_path / "old.json").exists()

    def test_cleanup_old_file_store(self, tmp_path):
        """测试清理超出数量限制的旧文件"""
        cleanup = ReportCleanup(max_age_seconds=3600, max_count=2)

        store = FileReportStore(directory=str(tmp_path))
        for i in range(5):
            store.save_report(f"report_{i}", {"data": i})

        cleanup.cleanup_old_file_store(store)

        # Only max_count should remain
        remaining_files = list(tmp_path.glob("*.json"))
        assert len(remaining_files) == 2
