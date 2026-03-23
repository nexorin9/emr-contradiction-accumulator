"""
CLI tool for emr-contradiction-accumulator
命令行工具：支持批量分析和单文件分析
"""
import click
import json
import sys
from pathlib import Path
from typing import Optional

from src.core.accumulator import ContradictionAccumulator, create_accumulator
from src.utils import get_logger, setup_logger

logger = get_logger(__name__)


@click.group()
@click.version_option(version="0.1.0", prog_name="emr-contradiction-accumulator")
def cli():
    """emr-contradiction-accumulator - 病历矛盾累积器"""
    pass


@cli.command()
@click.option('--input', '-i', 'input_path', required=True,
              type=click.Path(exists=True),
              help='输入文件或目录路径')
@click.option('--output', '-o', 'output_path', required=True,
              type=click.Path(),
              help='输出报告路径')
@click.option('--format', '-f', 'output_format', type=click.Choice(['json', 'text', 'markdown']),
              default='json', help='输出格式（默认：json）')
@click.option('--verbose', '-v', is_flag=True,
              help='详细输出模式')
@click.option('--batch', '-b', is_flag=True,
              help='批量处理模式（用于目录）')
def analyze(input_path: str, output_path: str, output_format: str, verbose: bool, batch: bool):
    """分析病历文件"""
    if verbose:
        setup_logger(level='DEBUG')
    else:
        setup_logger(level='INFO')

    accumulator = create_accumulator()

    # 检查是否为目录
    input_path_obj = Path(input_path)
    if input_path_obj.is_dir():
        if not batch:
            click.echo("错误：输入是目录，需要使用 --batch 参数进行批量处理")
            sys.exit(1)
        _process_directory(accumulator, input_path, output_path, output_format)
    else:
        _process_file(accumulator, input_path, output_path, output_format)


def _process_file(accumulator: ContradictionAccumulator, input_path: str,
                  output_path: str, output_format: str):
    """处理单个文件"""
    try:
        logger.info(f"分析文件: {input_path}")

        # 分析文件
        report = accumulator.analyze_file(input_path, output_format=output_format)

        # 写入输出
        output_path_obj = Path(output_path)
        if output_path_obj.suffix == '.json' or output_format == 'json':
            # JSON 输出
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(report, f, ensure_ascii=False, indent=2)
            click.echo(f"报告已写入: {output_path}")
        else:
            # 文本/Markdown 输出
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(report)
            click.echo(f"报告已写入: {output_path}")

        # 统计信息
        if isinstance(report, dict):
            click.echo(f"\n统计信息:")
            click.echo(f"  矛盾数量: {report.get('contradiction_count', 0)}")
            click.echo(f"  风险评分: {report.get('risk_score', 0):.1f}/10")

    except Exception as e:
        logger.error(f"处理文件时出错: {e}")
        if logger.getEffectiveLevel() == 'DEBUG':
            import traceback
            traceback.print_exc()
        sys.exit(1)


def _process_directory(accumulator: ContradictionAccumulator, input_dir: str,
                       output_dir: str, output_format: str):
    """处理目录"""
    from src.models import AnalysisReport
    import logging

    # 对于批量处理，使用 WARNING 级别以减少输出
    setup_logger(level='WARNING')
    silent_logger = get_logger(__name__)
    silent_logger.setLevel(logging.WARNING)

    input_path_obj = Path(input_dir)
    output_path_obj = Path(output_dir)

    # 创建输出目录
    output_path_obj.mkdir(parents=True, exist_ok=True)

    # 支持的文件扩展名
    valid_extensions = {'.json', '.csv', '.xlsx'}

    # 获取所有文件
    files = []
    for ext in valid_extensions:
        files.extend(input_path_obj.glob(f'*{ext}'))

    if not files:
        click.echo("未找到支持的文件")
        sys.exit(1)

    click.echo(f"找到 {len(files)} 个文件，开始处理...")

    all_reports = []
    success_count = 0
    error_count = 0

    for file_path in files:
        silent_logger.info(f"处理: {file_path.name}")
        try:
            # 加载并分析文档
            documents = accumulator.load_emr_data(str(file_path))
            reports = accumulator.analyze_documents(documents)
            combined_report = accumulator.accumulate_contradictions(reports)
            all_reports.append(combined_report)

            # 保存单个报告
            output_file = output_path_obj / f"{file_path.stem}.{output_format}"
            report_output = accumulator.generate_report(combined_report, output_format=output_format)
            if isinstance(report_output, dict):
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(report_output, f, ensure_ascii=False, indent=2)
            else:
                with open(output_file, 'w', encoding='utf-8') as f:
                    f.write(report_output)

            success_count += 1
            click.echo(f"  完成: {file_path.name}")

        except Exception as e:
            silent_logger.error(f"处理 {file_path.name} 时出错: {e}")
            error_count += 1

    # 生成汇总报告
    if all_reports:
        click.echo(f"\n生成汇总报告...")

        # 合并报告
        combined_report = accumulator.accumulate_contradictions(all_reports)

        if isinstance(combined_report, dict):
            summary = combined_report
        else:
            # 从 AnalysisReport 转换
            summary = accumulator.generate_report(combined_report, output_format='json')

        summary_path = output_path_obj / "summary.json"
        with open(summary_path, 'w', encoding='utf-8') as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)

        # 终端输出摘要
        click.echo(f"\n汇总报告: {summary_path}")
        click.echo(f"处理完成:")
        click.echo(f"  成功: {success_count}")
        click.echo(f"  失败: {error_count}")
        click.echo(f"\n汇总统计:")
        click.echo(f"  总文档数: {summary.get('document_count', summary.get('document_count', 0))}")
        click.echo(f"  总矛盾数: {summary.get('contradiction_count', 0)}")
        click.echo(f"  风险评分: {summary.get('risk_score', 0):.1f}/10")


@cli.command()
@click.option('--input', '-i', 'input_path', required=True,
              type=click.Path(exists=True),
              help='输入文件路径')
@click.option('--verbose', '-v', is_flag=True,
              help='详细输出模式')
def quick(input_path: str, verbose: bool):
    """快速分析（默认JSON输出到标准输出）"""
    # 日志自动输出到 stderr，不会干扰 stdout 的 JSON 输出
    accumulator = create_accumulator()

    try:
        report = accumulator.analyze_file(input_path, output_format='json')
        click.echo(json.dumps(report, ensure_ascii=False, indent=2))
    except Exception as e:
        import traceback
        if verbose:
            traceback.print_exc()
        sys.exit(1)


@cli.command()
def info():
    """显示工具信息"""
    click.echo("emr-contradiction-accumulator v0.1.0")
    click.echo("病历矛盾累积器 - 追踪病历中的矛盾传播路径")
    click.echo("\n功能:")
    click.echo("  - 分析电子病历中的时间、数值、逻辑矛盾")
    click.echo("  - 构建矛盾传播路径图")
    click.echo("  - 计算风险评分（0-10）")
    click.echo("  - 支持CLI和Web双模式")


if __name__ == '__main__':
    cli()
