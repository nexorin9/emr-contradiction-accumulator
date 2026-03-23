"""
Storage module for reports
报告存储模块
"""
import os
from typing import Dict, Any, Optional, List
from pathlib import Path
from datetime import datetime


class InMemoryReportStore:
    """内存报告存储（临时缓存）"""

    def __init__(self, max_size: int = 1000):
        self._reports: Dict[str, Any] = {}
        self._max_size = max_size

    def save_report(self, report_id: str, report: Any):
        """保存报告"""
        if len(self._reports) >= self._max_size:
            # 移除最旧的报告
            oldest_id = list(self._reports.keys())[0]
            del self._reports[oldest_id]

        self._reports[report_id] = {
            "report": report,
            "created_at": datetime.now().isoformat()
        }

    def get_report(self, report_id: str) -> Optional[Any]:
        """获取报告"""
        data = self._reports.get(report_id)
        return data["report"] if data else None

    def list_reports(self, limit: int = 10) -> List[Dict[str, Any]]:
        """列出报告"""
        reports = []
        for report_id, data in list(self._reports.items())[-limit:]:
            reports.append({
                "report_id": report_id,
                "created_at": data["created_at"]
            })
        return reports

    def clear(self):
        """清空存储"""
        self._reports.clear()


class FileReportStore:
    """文件报告存储（持久化）"""

    def __init__(self, directory: str = "reports"):
        self._directory = Path(directory)
        self._directory.mkdir(parents=True, exist_ok=True)

    def save_report(self, report_id: str, report: Any):
        """保存报告"""
        import json
        report_path = self._directory / f"{report_id}.json"

        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

    def get_report(self, report_id: str) -> Optional[Any]:
        """获取报告"""
        import json
        report_path = self._directory / f"{report_id}.json"

        if report_path.exists():
            with open(report_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        return None

    def list_reports(self, limit: int = 10) -> List[Dict[str, Any]]:
        """列出报告"""
        reports = []
        report_files = sorted(
            self._directory.glob("*.json"),
            key=lambda x: x.stat().st_mtime,
            reverse=True
        )[:limit]

        for report_file in report_files:
            reports.append({
                "report_id": report_file.stem,
                "created_at": datetime.fromtimestamp(report_file.stat().st_mtime).isoformat()
            })
        return reports

    def clear(self):
        """清空存储"""
        import shutil
        shutil.rmtree(self._directory)
        self._directory.mkdir(parents=True, exist_ok=True)


class ReportManager:
    """报告管理器（统一接口）"""

    def __init__(self, use_persistence: bool = False):
        if use_persistence:
            self._store = FileReportStore()
        else:
            self._store = InMemoryReportStore()

    def save_report(self, report_id: str, report: Any):
        """保存报告"""
        self._store.save_report(report_id, report)

    def get_report(self, report_id: str) -> Optional[Any]:
        """获取报告"""
        return self._store.get_report(report_id)

    def list_reports(self, limit: int = 10) -> List[Dict[str, Any]]:
        """列出报告"""
        return self._store.list_reports()

    def clear(self):
        """清空存储"""
        self._store.clear()


def create_report_store(use_persistence: bool = False):
    """创建报告存储实例"""
    return ReportManager(use_persistence=use_persistence)


class ReportCleanup:
    """报告清理器 - 处理过期报告"""

    def __init__(self, max_age_seconds: int = 3600, max_count: int = 100):
        """
        初始化清理器

        Args:
            max_age_seconds: 最大保存时间（秒），默认1小时
            max_count: 最大保留报告数量
        """
        self._max_age_seconds = max_age_seconds
        self._max_count = max_count

    def is_expired(self, created_at: str) -> bool:
        """检查报告是否过期"""
        from datetime import datetime
        created = datetime.fromisoformat(created_at)
        age = (datetime.now() - created).total_seconds()
        return age > self._max_age_seconds

    def cleanup_in_memory(self, store: InMemoryReportStore):
        """清理内存存储中的过期报告"""
        expired_ids = []
        for report_id, data in store._reports.items():
            if self.is_expired(data["created_at"]):
                expired_ids.append(report_id)

        for report_id in expired_ids:
            del store._reports[report_id]

    def cleanup_file_store(self, store: FileReportStore):
        """清理文件存储中的过期报告"""
        import json
        import os

        expired_files = []
        now = datetime.now()

        for report_file in store._directory.glob("*.json"):
            try:
                with open(report_file, 'r', encoding='utf-8') as f:
                    report = json.load(f)

                # 检查创建时间
                created_at = report.get("metadata", {}).get("created_at")
                if created_at:
                    if self.is_expired(created_at):
                        expired_files.append(report_file)
                else:
                    # 没有时间戳，按文件修改时间检查
                    age = (now - datetime.fromtimestamp(report_file.stat().st_mtime)).total_seconds()
                    if age > self._max_age_seconds:
                        expired_files.append(report_file)
            except Exception:
                # 文件损坏，删除
                expired_files.append(report_file)

        for report_file in expired_files:
            try:
                report_file.unlink()
            except Exception:
                pass

    def cleanup_old_file_store(self, store: FileReportStore):
        """清理文件存储中超出数量限制的旧报告"""
        import json

        report_files = list(store._directory.glob("*.json"))
        if len(report_files) <= self._max_count:
            return

        # 按修改时间排序，删除最旧的
        report_files.sort(key=lambda x: x.stat().st_mtime)
        to_delete = report_files[:len(report_files) - self._max_count]

        for report_file in to_delete:
            try:
                report_file.unlink()
            except Exception:
                pass


def create_report_cleanup(max_age_seconds: int = 3600, max_count: int = 100):
    """创建报告清理器实例"""
    return ReportCleanup(max_age_seconds=max_age_seconds, max_count=max_count)
