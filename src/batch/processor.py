"""
Batch processor module
批量处理器：支持进度显示、错误恢复和断点续跑
"""

import os
import json
import hashlib
from typing import List, Dict, Any, Optional, Callable, Tuple
from pathlib import Path
from datetime import datetime
from dataclasses import dataclass, field, asdict
import time

from src.core.accumulator import ContradictionAccumulator, create_accumulator
from src.utils.logger import get_logger
from src.exceptions import raise_if, ValidationError, DataLoadError

logger = get_logger(__name__)


@dataclass
class BatchProgress:
    """批量处理进度信息"""
    total: int = 0
    processed: int = 0
    successful: int = 0
    failed: int = 0
    skipped: int = 0
    current_file: str = ""
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    elapsed_seconds: float = 0.0
    errors: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "total": self.total,
            "processed": self.processed,
            "successful": self.successful,
            "failed": self.failed,
            "skipped": self.skipped,
            "current_file": self.current_file,
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "elapsed_seconds": self.elapsed_seconds,
            "errors": self.errors
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'BatchProgress':
        """从字典恢复"""
        progress = cls(
            total=data.get("total", 0),
            processed=data.get("processed", 0),
            successful=data.get("successful", 0),
            failed=data.get("failed", 0),
            skipped=data.get("skipped", 0),
            current_file=data.get("current_file", ""),
            errors=data.get("errors", [])
        )
        if data.get("start_time"):
            progress.start_time = datetime.fromisoformat(data["start_time"])
        if data.get("end_time"):
            progress.end_time = datetime.fromisoformat(data["end_time"])
        progress.elapsed_seconds = data.get("elapsed_seconds", 0.0)
        return progress


@dataclass
class BatchResult:
    """批量处理结果"""
    progress: BatchProgress = field(default_factory=BatchProgress)
    reports: List[Dict[str, Any]] = field(default_factory=list)
    failed_files: List[Dict[str, Any]] = field(default_factory=list)
    checkpoint_data: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "progress": self.progress.to_dict(),
            "reports": self.reports,
            "failed_files": self.failed_files,
            "checkpoint_data": self.checkpoint_data
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'BatchResult':
        """从字典恢复"""
        return cls(
            progress=BatchProgress.from_dict(data.get("progress", {})),
            reports=data.get("reports", []),
            failed_files=data.get("failed_files", []),
            checkpoint_data=data.get("checkpoint_data", {})
        )


class CheckpointManager:
    """断点续管管理器：保存和恢复处理状态"""

    def __init__(self, checkpoint_dir: str = "data/checkpoints"):
        self.checkpoint_dir = Path(checkpoint_dir)
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)

    def get_checkpoint_file(self, batch_id: str) -> Path:
        """获取断点文件路径"""
        return self.checkpoint_dir / f"batch_{batch_id}.json"

    def save_checkpoint(self, batch_id: str, progress: BatchProgress, reports: List[Dict],
                        failed_files: List[Dict], checkpoint_data: Dict[str, Any]) -> None:
        """保存断点"""
        checkpoint_file = self.get_checkpoint_file(batch_id)
        data = {
            "batch_id": batch_id,
            "progress": progress.to_dict(),
            "reports": reports,
            "failed_files": failed_files,
            "checkpoint_data": checkpoint_data,
            "saved_at": datetime.now().isoformat()
        }
        with open(checkpoint_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        logger.debug(f"断点已保存: {checkpoint_file}")

    def load_checkpoint(self, batch_id: str) -> Optional[Dict[str, Any]]:
        """加载断点"""
        checkpoint_file = self.get_checkpoint_file(batch_id)
        if not checkpoint_file.exists():
            return None
        with open(checkpoint_file, 'r', encoding='utf-8') as f:
            return json.load(f)

    def clear_checkpoint(self, batch_id: str) -> bool:
        """清除断点"""
        checkpoint_file = self.get_checkpoint_file(batch_id)
        if checkpoint_file.exists():
            checkpoint_file.unlink()
            return True
        return False

    def get_all_checkpoints(self) -> List[Dict[str, Any]]:
        """获取所有断点"""
        checkpoints = []
        for f in self.checkpoint_dir.glob("batch_*.json"):
            try:
                with open(f, 'r', encoding='utf-8') as file:
                    data = json.load(file)
                    data["_file"] = str(f)
                    checkpoints.append(data)
            except Exception as e:
                logger.warning(f"读取断点文件失败 {f}: {e}")
        return checkpoints

    def get_pending_batches(self) -> List[str]:
        """获取待处理批次（未完成的断点）"""
        pending = []
        for cp in self.get_all_checkpoints():
            progress = cp.get("progress", {})
            if progress.get("processed", 0) < progress.get("total", 0):
                pending.append(cp.get("batch_id", ""))
        return pending


class BatchProcessor:
    """批量处理器：处理多份病历，支持进度显示和错误恢复"""

    def __init__(self, accumulator: Optional[ContradictionAccumulator] = None,
                 checkpoint_dir: str = "data/checkpoints"):
        """
        初始化批量处理器

        Args:
            accumulator: 矛盾累积器实例，如果为None则自动创建
            checkpoint_dir: 断点文件目录
        """
        self.accumulator = accumulator or create_accumulator()
        self.checkpoint_manager = CheckpointManager(checkpoint_dir)
        self._progress_callback: Optional[Callable[[BatchProgress], None]] = None
        self._current_batch_id: str = ""

    def set_progress_callback(self, callback: Callable[[BatchProgress], None]) -> None:
        """
        设置进度回调函数

        Args:
            callback: 回调函数，接收 BatchProgress 参数
        """
        self._progress_callback = callback

    def _notify_progress(self, progress: BatchProgress) -> None:
        """通知进度更新"""
        if self._progress_callback:
            try:
                self._progress_callback(progress)
            except Exception as e:
                logger.warning(f"进度回调执行失败: {e}")

    def _generate_batch_id(self) -> str:
        """生成批次ID"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        random_part = hashlib.md5(str(time.time()).encode()).hexdigest()[:6]
        return f"{timestamp}_{random_part}"

    def _get_files_to_process(self, sources: List[str], checkpoint: Optional[Dict]) -> List[str]:
        """
        获取需要处理的文件列表（支持断点续传）

        Args:
            sources: 文件路径列表
            checkpoint: 断点数据（如果有）

        Returns:
            需要处理的文件路径列表
        """
        if not checkpoint:
            return sources

        # 从断点中获取已处理的文件
        processed_files = set()
        for report in checkpoint.get("reports", []):
            if "source_file" in report:
                processed_files.add(report["source_file"])

        # 返回未处理的文件
        return [f for f in sources if f not in processed_files]

    def process_files(self, file_paths: List[str], batch_id: Optional[str] = None,
                      resume: bool = False) -> BatchResult:
        """
        批量处理文件

        Args:
            file_paths: 文件路径列表
            batch_id: 批次ID，如果为None则自动生成
            resume: 是否断点续传

        Returns:
            BatchResult 处理结果
        """
        batch_id = batch_id or self._generate_batch_id()
        self._current_batch_id = batch_id

        logger.info(f"开始批量处理，批次ID: {batch_id}, 文件数量: {len(file_paths)}")

        # 初始化进度
        progress = BatchProgress(
            total=len(file_paths),
            start_time=datetime.now()
        )

        # 尝试加载断点
        checkpoint = None
        if resume:
            checkpoint = self.checkpoint_manager.load_checkpoint(batch_id)
            if checkpoint:
                logger.info(f"找到断点，恢复处理: {batch_id}")
                progress = BatchProgress.from_dict(checkpoint.get("progress", {}))

        # 获取需要处理的文件
        files_to_process = self._get_files_to_process(file_paths, checkpoint)
        if checkpoint and len(files_to_process) == 0:
            # 全部已处理，直接返回断点数据
            logger.info("所有文件已处理完毕")
            progress.end_time = datetime.now()
            progress.elapsed_seconds = (progress.end_time - progress.start_time).total_seconds()
            self.checkpoint_manager.clear_checkpoint(batch_id)
            return BatchResult(
                progress=progress,
                reports=checkpoint.get("reports", []),
                failed_files=checkpoint.get("failed_files", [])
            )

        # 加载已处理的报告和失败文件
        reports = checkpoint.get("reports", []) if checkpoint else []
        failed_files = checkpoint.get("failed_files", []) if checkpoint else []

        # 处理文件
        for i, file_path in enumerate(files_to_process):
            progress.current_file = file_path
            progress.processed = len(reports) + len(failed_files) + i + 1

            try:
                # 分析文件
                result = self.accumulator.analyze_file(file_path, output_format="json")

                # 记录源文件路径
                if isinstance(result, dict):
                    result["source_file"] = file_path
                    result["processed_at"] = datetime.now().isoformat()

                reports.append(result)
                progress.successful += 1

                logger.debug(f"处理成功: {file_path}")

            except Exception as e:
                # 记录错误
                error_info = {
                    "file": file_path,
                    "error": str(e),
                    "error_type": type(e).__name__,
                    "timestamp": datetime.now().isoformat()
                }
                failed_files.append(error_info)
                progress.errors.append(error_info)
                progress.failed += 1

                logger.error(f"处理失败: {file_path}: {e}")

            # 更新进度
            progress.elapsed_seconds = (datetime.now() - progress.start_time).total_seconds()
            self._notify_progress(progress)

        # 处理完成
        progress.end_time = datetime.now()
        progress.elapsed_seconds = (progress.end_time - progress.start_time).total_seconds()
        progress.processed = progress.total

        # 清除断点
        self.checkpoint_manager.clear_checkpoint(batch_id)

        logger.info(f"批量处理完成: {batch_id}, 成功: {progress.successful}, 失败: {progress.failed}")

        return BatchResult(
            progress=progress,
            reports=reports,
            failed_files=failed_files,
            checkpoint_data={"batch_id": batch_id}
        )

    def process_directory(self, directory: str, pattern: str = "*.json",
                          batch_id: Optional[str] = None, resume: bool = False) -> BatchResult:
        """
        批量处理目录下的文件

        Args:
            directory: 目录路径
            pattern: 文件匹配模式
            batch_id: 批次ID
            resume: 是否断点续传

        Returns:
            BatchResult
        """
        dir_path = Path(directory)
        raise_if(not dir_path.exists(), ValidationError, f"目录不存在: {directory}")
        raise_if(not dir_path.is_dir(), ValidationError, f"不是目录: {directory}")

        # 获取文件列表
        file_paths = [str(f) for f in dir_path.glob(pattern)]
        raise_if(len(file_paths) == 0, ValidationError, f"未找到匹配的文件: {directory}/{pattern}")

        logger.info(f"目录批量处理: {directory}, 匹配到 {len(file_paths)} 个文件")

        return self.process_files(file_paths, batch_id, resume)

    def save_results(self, result: BatchResult, output_dir: str = "data/results") -> Path:
        """
        保存处理结果

        Args:
            result: BatchResult
            output_dir: 输出目录

        Returns:
            保存的文件路径
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = output_path / f"batch_result_{timestamp}.json"

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(result.to_dict(), f, ensure_ascii=False, indent=2)

        logger.info(f"结果已保存: {output_file}")
        return output_file

    def get_checkpoint_manager(self) -> CheckpointManager:
        """获取断点管理器"""
        return self.checkpoint_manager

    def get_pending_batches(self) -> List[str]:
        """获取待处理批次"""
        return self.checkpoint_manager.get_pending_batches()


def create_processor(accumulator: Optional[ContradictionAccumulator] = None,
                     checkpoint_dir: str = "data/checkpoints") -> BatchProcessor:
    """
    创建批量处理器实例

    Args:
        accumulator: 矛盾累积器实例
        checkpoint_dir: 断点文件目录

    Returns:
        BatchProcessor 实例
    """
    return BatchProcessor(accumulator, checkpoint_dir)
