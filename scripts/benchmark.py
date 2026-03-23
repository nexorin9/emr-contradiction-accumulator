"""
Performance benchmark script for EMR Contradiction Accumulator

Usage:
    python scripts/benchmark.py [--iterations N] [--output file.json]
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.core.accumulator import create_accumulator
from src.utils import setup_logger


def load_example_data():
    """加载示例数据"""
    # 直接使用示例数据
    example_data = {
        "patient_id": "P001",
        "documents": [
            {
                "id": "doc1",
                "type": "EMP",
                "patient_id": "P001",
                "timestamp": "2024-01-15 08:00:00",
                "content": "主诉：胸痛3天，加剧1小时。现病史：患者3天前无明显诱因出现胸痛..."
            },
            {
                "id": "doc2",
                "type": "EMP",
                "patient_id": "P001",
                "timestamp": "2024-01-15 09:30:00",
                "content": "体温38.5℃，血压180/110mmHg，心率110bpm"
            },
            {
                "id": "doc3",
                "type": "OPER_RECORD",
                "patient_id": "P001",
                "timestamp": "2024-01-15 10:00:00",
                "content": "诊断：急性心肌梗死。医嘱：扩冠治疗..."
            },
            {
                "id": "doc4",
                "type": "NURSING",
                "patient_id": "P001",
                "timestamp": "2024-01-16 08:00:00",
                "content": "第2天：体温37.2℃，血压160/95mmHg，心率95bpm"
            }
        ]
    }
    return example_data


def benchmark_data_loading(iterations=10):
    """Benchmark 数据加载性能"""
    data = load_example_data()
    accumulator = create_accumulator()

    times = []
    for _ in range(iterations):
        start = time.perf_counter()
        accumulator.load_emr_data(data)
        end = time.perf_counter()
        times.append(end - start)

    return {
        "name": "data_loading",
        "iterations": iterations,
        "min_ms": min(times) * 1000,
        "max_ms": max(times) * 1000,
        "avg_ms": sum(times) / len(times) * 1000,
        "total_ms": sum(times) * 1000
    }


def benchmark_single_document_analysis(iterations=10):
    """Benchmark 单文档分析性能（使用 analyze_documents）"""
    data = load_example_data()
    accumulator = create_accumulator()

    # 获取单个文档对象
    docs = accumulator.load_emr_data(data)
    single_doc = docs[:1]  # 只取第一个文档

    times = []
    for i in range(iterations):
        start = time.perf_counter()
        accumulator.analyze_documents(single_doc)
        end = time.perf_counter()
        times.append(end - start)

    return {
        "name": "single_document_analysis",
        "iterations": iterations,
        "min_ms": min(times) * 1000,
        "max_ms": max(times) * 1000,
        "avg_ms": sum(times) / len(times) * 1000,
        "total_ms": sum(times) * 1000
    }


def benchmark_full_analysis(iterations=10):
    """Benchmark 完整分析性能"""
    data = load_example_data()
    accumulator = create_accumulator()

    times = []
    for _ in range(iterations):
        start = time.perf_counter()
        accumulator.analyze_file(data)
        end = time.perf_counter()
        times.append(end - start)

    return {
        "name": "full_analysis",
        "iterations": iterations,
        "min_ms": min(times) * 1000,
        "max_ms": max(times) * 1000,
        "avg_ms": sum(times) / len(times) * 1000,
        "total_ms": sum(times) * 1000
    }


def benchmark_contradiction_accumulation(iterations=10):
    """Benchmark 矛盾累积性能"""
    data = load_example_data()
    accumulator = create_accumulator()

    # 使用 analyze_documents 获取 AnalysisReport 列表
    docs = accumulator.load_emr_data(data)
    reports = accumulator.analyze_documents(docs)

    times = []
    for _ in range(iterations):
        start = time.perf_counter()
        accumulator.accumulate_contradictions(reports)
        end = time.perf_counter()
        times.append(end - start)

    return {
        "name": "contradiction_accumulation",
        "iterations": iterations,
        "min_ms": min(times) * 1000,
        "max_ms": max(times) * 1000,
        "avg_ms": sum(times) / len(times) * 1000,
        "total_ms": sum(times) * 1000
    }


def run_benchmark(iterations=10, output_file=None):
    """运行所有基准测试"""
    print("=" * 60)
    print("EMR Contradiction Accumulator - Performance Benchmark")
    print("=" * 60)
    print()

    results = []

    # 运行基准测试
    tests = [
        ("数据加载", lambda: benchmark_data_loading(iterations)),
        ("单文档分析", lambda: benchmark_single_document_analysis(iterations)),
        ("完整分析", lambda: benchmark_full_analysis(iterations)),
        ("矛盾累积", lambda: benchmark_contradiction_accumulation(iterations)),
    ]

    for name, test_func in tests:
        print(f"Running: {name}...")
        try:
            result = test_func()
            results.append(result)
            print(f"  Done: avg={result['avg_ms']:.2f}ms")
        except Exception as e:
            print(f"  Error: {e}")

    # 生成汇总报告
    summary = {
        "benchmark_name": "EMR Contradiction Accumulator Performance",
        "iterations": iterations,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "results": results
    }

    # 计算总时间
    total_time = sum(r["total_ms"] for r in results)
    summary["total_time_ms"] = total_time

    print()
    print("=" * 60)
    print("Summary")
    print("=" * 60)
    for result in results:
        print(f"{result['name']}: avg={result['avg_ms']:.2f}ms "
              f"(min={result['min_ms']:.2f}ms, max={result['max_ms']:.2f}ms)")
    print(f"Total: {total_time:.2f}ms")
    print()

    # 保存结果
    if output_file:
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)
        print(f"Results saved to: {output_path}")

    return summary


def main():
    parser = argparse.ArgumentParser(
        description="EMR Contradiction Accumulator Performance Benchmark"
    )
    parser.add_argument(
        "--iterations", "-n",
        type=int,
        default=10,
        help="Number of iterations for each test (default: 10)"
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        help="Output file path for results (JSON format)"
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Enable verbose output"
    )

    args = parser.parse_args()

    # 设置日志
    if args.verbose:
        setup_logger(level="DEBUG")

    try:
        run_benchmark(iterations=args.iterations, output_file=args.output)
    except KeyboardInterrupt:
        print("\nBenchmark interrupted by user.")
        sys.exit(1)


if __name__ == "__main__":
    main()
