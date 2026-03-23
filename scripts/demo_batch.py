#!/usr/bin/env python
"""
Batch processing demo script for emr-contradiction-accumulator
批量分析演示
"""
import json
import sys
from pathlib import Path

# 添加项目根目录到路径（这样可以导入 src）
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.core.accumulator import create_accumulator


def main():
    """主函数 - 批量处理演示"""
    # 创建累积器
    accumulator = create_accumulator()

    # 指定数据目录
    data_dir = Path(__file__).parent.parent / "data"

    if not data_dir.exists():
        print(f"数据目录不存在: {data_dir}")
        return

    # 获取所有 JSON 文件
    json_files = sorted(data_dir.glob("example_patient*.json"))

    if not json_files:
        print("未找到示例数据文件")
        print("请先确保 data/example_patient*.json 存在")
        return

    print("=" * 60)
    print("emr-contradiction-accumulator 批量分析演示")
    print("=" * 60)
    print(f"\n数据目录: {data_dir}")
    print(f"找到 {len(json_files)} 个文件\n")

    # 分析所有文件
    all_reports = []
    for json_file in json_files:
        print(f"处理: {json_file.name}...")
        try:
            # 使用 analyze_documents 和 accumulate_contradictions 获取原始报告对象
            documents = accumulator.load_emr_data(str(json_file))
            reports = accumulator.analyze_documents(documents)
            combined_report = accumulator.accumulate_contradictions(reports)
            all_reports.append(combined_report)
            print(f"  完成: {combined_report.contradiction_count} 个矛盾, 风险评分: {combined_report.risk_score:.1f}")
        except Exception as e:
            print(f"  错误: {e}")

    # 生成汇总报告
    print("\n生成汇总报告...")
    combined_report = accumulator.accumulate_contradictions(all_reports)

    if isinstance(combined_report, dict):
        summary = combined_report
    else:
        summary = accumulator.generate_report(combined_report, output_format='json')

    # 打印汇总
    print("\n" + "=" * 60)
    print("汇总结果:")
    print("=" * 60)
    print(f"总患者数: {len(all_reports)}")
    print(f"总文档数: {summary.get('document_count', 0)}")
    print(f"总矛盾数: {summary.get('contradiction_count', 0)}")
    print(f"综合风险评分: {summary.get('risk_score', 0):.1f}/10")

    if summary.get('metadata', {}).get('risk_details'):
        risk_details = summary['metadata']['risk_details']
        print(f"风险等级: {risk_details['risk_level']}")
        print(f"矛盾类型分布:")
        for breakdown in risk_details.get('contradiction_breakdown', []):
            print(f"  {breakdown['type']}: {breakdown['count']} ({breakdown['percentage']:.1f}%)")

    # 保存汇总报告
    output_dir = Path(__file__).parent.parent / "output"
    output_dir.mkdir(exist_ok=True)
    output_file = output_dir / "batch_summary.json"

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(f"\n汇总报告已保存: {output_file}")
    print("=" * 60)
    print("完成!")
    print("=" * 60)


if __name__ == "__main__":
    main()
