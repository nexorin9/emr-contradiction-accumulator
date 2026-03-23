#!/usr/bin/env python
"""
Sample run script for emr-contradiction-accumulator
演示脚本：单文件分析
"""
import json
import sys
from pathlib import Path

# 添加项目根目录到路径（这样可以导入 src）
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.core.accumulator import create_accumulator


def main():
    """主函数"""
    # 创建累积器
    accumulator = create_accumulator()

    # 指定测试文件
    data_dir = Path(__file__).parent.parent / "data"
    test_file = data_dir / "example_patient1.json"

    if not test_file.exists():
        print(f"测试文件不存在: {test_file}")
        print("请先运行 scripts/create_example_data.py 创建示例数据")
        return

    print("=" * 60)
    print("emr-contradiction-accumulator 演示")
    print("=" * 60)
    print(f"\n测试文件: {test_file}")
    print("\n正在分析...\n")

    # 分析文件
    report = accumulator.analyze_file(str(test_file), output_format='json')

    # 打印结果
    print("分析结果:")
    print("-" * 60)
    print(json.dumps(report, ensure_ascii=False, indent=2))

    # 简要汇总
    print("\n" + "=" * 60)
    print("简要汇总:")
    print("=" * 60)
    print(f"患者ID: {report['patient_id']}")
    print(f"文档数量: {report['document_count']}")
    print(f"矛盾数量: {report['contradiction_count']}")
    print(f"风险评分: {report['risk_score']:.1f}/10")

    if report.get('metadata', {}).get('risk_details'):
        risk_details = report['metadata']['risk_details']
        print(f"风险等级: {risk_details['risk_level']}")
        print(f"最高严重度: {risk_details['max_severity']}/5")

    print("\n" + "=" * 60)
    print("完成!")
    print("=" * 60)


if __name__ == "__main__":
    main()
