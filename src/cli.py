"""
互认拒绝原因归因引擎 - CLI 工具
使用 click 框架实现命令行交互
"""

import sys
import click
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn
from rich.table import Table
from rich.panel import Panel
from rich import box

from .data_loader import batch_import, load_csv, validate_records
from .reason_classifier import ReasonClassifier
from .attribution_engine import AttributionEngine
from .statistics import StatisticsAggregator
from .recommendation import RecommendationGenerator
from .report_generator import ReportGenerator
from .config import ConfigManager

console = Console()


@click.group()
@click.option('--verbose', '-v', is_flag=True, help='显示详细日志')
@click.option('--quiet', '-q', is_flag=True, help='静默模式')
@click.pass_context
def cli(ctx, verbose, quiet):
    """互认拒绝原因归因引擎 - CLI 工具

    输入各机构上传的检查检验互认记录（CSV格式），自动将拒绝原因归类为
    「可整改因素」与「不可整改因素」，生成整改建议清单与HTML可视化报告。
    """
    ctx.ensure_object(dict)
    ctx.obj['verbose'] = verbose
    ctx.obj['quiet'] = quiet


@cli.command()
@click.option('-f', '--file', required=True, help='CSV文件路径')
@click.option('--validate', is_flag=True, help='仅校验数据，不导入')
@click.option('--encoding', default='utf-8', help='文件编码')
@click.pass_context
def import_data(ctx, file, validate, encoding):
    """导入互认记录数据"""
    if not ctx.obj['quiet']:
        console.print(f"[bold blue]正在导入数据:[/bold blue] {file}")

    try:
        # 显示进度
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console,
            disable=ctx.obj['quiet']
        ) as progress:
            task = progress.add_task("导入中...", total=100)

            # 导入数据
            result = batch_import(file)
            progress.update(task, advance=50)

            # 校验数据
            if validate:
                valid_records, errors = validate_records(result['records'])
                progress.update(task, advance=50)

                if errors:
                    console.print(f"[yellow]发现 {len(errors)} 条错误记录[/yellow]")
                    for err in errors[:5]:
                        console.print(f"  [red]行 {err['record_index']}:[/red] {err['errors']}")
                else:
                    console.print("[green]所有记录校验通过[/green]")

        # 显示导入结果
        if not ctx.obj['quiet']:
            table = Table(title="导入结果", box=box.ROUNDED)
            table.add_column("指标", style="cyan")
            table.add_column("数值", style="magenta")

            table.add_row("总记录数", str(result['total_count']))
            table.add_row("成功数", str(result['success_count']))
            table.add_row("失败数", str(result['fail_count']))
            table.add_row("成功率", f"{result['success_rate']}%")

            console.print(table)

        if result['fail_count'] > 0 and ctx.obj['verbose']:
            console.print("\n[bold yellow]错误详情:[/bold yellow]")
            for err in result['errors'][:10]:
                console.print(f"  {err}")

    except FileNotFoundError:
        console.print(f"[bold red]错误:[/bold red] 文件不存在: {file}")
        sys.exit(1)
    except Exception as e:
        console.print(f"[bold red]错误:[/bold red] {str(e)}")
        if ctx.obj['verbose']:
            import traceback
            console.print(traceback.format_exc())
        sys.exit(1)


@cli.command()
@click.option('--input', '-i', required=True, help='输入CSV文件路径')
@click.option('--config', '-c', default='config.yaml', help='配置文件路径')
@click.option('--output', '-o', default='output/report.html', help='输出报告路径')
@click.option('--format', '-f', default='html', type=click.Choice(['html', 'csv', 'json']), help='输出格式')
@click.pass_context
def analyze(ctx, input, config, output, format):
    """分析互认记录数据"""
    if not ctx.obj['quiet']:
        console.print(f"[bold blue]正在分析数据:[/bold blue] {input}")

    try:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            console=console,
            disable=ctx.obj['quiet']
        ) as progress:
            # 步骤1: 导入数据
            task1 = progress.add_task("导入数据...", total=4)
            import_result = batch_import(input)
            records = import_result['records']
            progress.update(task1, advance=1)

            if not ctx.obj['quiet']:
                console.print(f"  已导入 {len(records)} 条记录")

            # 步骤2: 分类统计
            task2 = progress.add_task("分类统计...", total=4)
            classifier = ReasonClassifier()
            stats_aggregator = StatisticsAggregator()
            stats = stats_aggregator.get_overall_stats(records)
            progress.update(task2, advance=1)

            # 步骤3: 生成建议
            task3 = progress.add_task("生成建议...", total=4)
            recommendation_gen = RecommendationGenerator()
            recommendations = recommendation_gen.generate(records, stats)
            progress.update(task3, advance=1)

            if not ctx.obj['quiet']:
                console.print(f"  生成 {len(recommendations)} 条整改建议")

            # 步骤4: 生成报告
            task4 = progress.add_task("生成报告...", total=4)

            # 确保输出目录存在
            Path(output).parent.mkdir(parents=True, exist_ok=True)

            generator = ReportGenerator()
            html_content = generator.generate_html_report(records, stats, recommendations, None)
            generator.save_report(html_content, output)
            progress.update(task4, advance=1)

        # 显示分析结果摘要
        if not ctx.obj['quiet']:
            console.print("\n[bold green]分析完成![/bold green]")

            # 统计摘要
            summary_table = Table(title="统计摘要", box=box.ROUNDED)
            summary_table.add_column("指标", style="cyan")
            summary_table.add_column("数值", style="magenta")

            summary_table.add_row("总记录数", str(stats['total']))
            summary_table.add_row("机构数", str(stats.get('org_count', 'N/A')))
            summary_table.add_row("项目数", str(stats.get('item_count', 'N/A')))

            console.print(summary_table)

            # 分类统计
            if 'reason_stats' in stats:
                category_table = Table(title="拒绝原因分类统计", box=box.ROUNDED)
                category_table.add_column("分类", style="cyan")
                category_table.add_column("数量", style="yellow", justify="right")
                category_table.add_column("占比", style="green", justify="right")

                from .models import RejectReasonCategory
                for category in RejectReasonCategory:
                    cat_info = stats['reason_stats'].get(category, {})
                    count = cat_info.get('count', 0)
                    pct = cat_info.get('percentage', 0)
                    if count > 0:
                        category_table.add_row(
                            category.value,
                            str(count),
                            f"{pct}%"
                        )

                console.print(category_table)

            console.print(f"\n报告已保存到: [bold cyan]{output}[/bold cyan]")

    except FileNotFoundError:
        console.print(f"[bold red]错误:[/bold red] 文件不存在: {input}")
        sys.exit(1)
    except Exception as e:
        console.print(f"[bold red]错误:[/bold red] {str(e)}")
        if ctx.obj['verbose']:
            import traceback
            console.print(traceback.format_exc())
        sys.exit(1)


@cli.command()
@click.option('--input', '-i', required=True, help='输入CSV文件路径')
@click.option('--template', '-t', default='templates/report.html', help='HTML模板路径')
@click.option('--output', '-o', required=True, help='输出报告路径')
@click.option('--config', '-c', help='配置文件路径')
@click.pass_context
def report(ctx, input, template, output, config):
    """生成HTML可视化报告"""
    if not ctx.obj['quiet']:
        console.print(f"[bold blue]正在生成报告...[/bold blue]")

    try:
        # 导入数据
        import_result = batch_import(input)
        records = import_result['records']

        # 生成统计和建议
        stats_aggregator = StatisticsAggregator()
        stats = stats_aggregator.get_overall_stats(records)

        recommendation_gen = RecommendationGenerator()
        recommendations = recommendation_gen.generate(records, stats)

        # 加载配置
        config_obj = None
        if config:
            config_manager = ConfigManager(config)
            config_obj = config_manager.to_dict()

        # 生成报告
        generator = ReportGenerator()
        html_content = generator.generate_html_report(records, stats, recommendations, config_obj)
        generator.save_report(html_content, output)

        if not ctx.obj['quiet']:
            console.print(f"[bold green]报告已生成:[/bold green] {output}")

    except Exception as e:
        console.print(f"[bold red]错误:[/bold red] {str(e)}")
        sys.exit(1)


@cli.group()
@click.pass_context
def config_cmd(ctx):
    """配置管理命令"""
    pass


@config_cmd.command('init')
@click.option('--path', '-p', default='config.yaml', help='配置文件路径')
@click.pass_context
def config_init(ctx, path):
    """初始化默认配置文件"""
    try:
        manager = ConfigManager()
        manager.save_config(manager.DEFAULT_CONFIG, path)
        console.print(f"[bold green]配置文件已创建:[/bold green] {path}")
    except Exception as e:
        console.print(f"[bold red]错误:[/bold red] {str(e)}")
        sys.exit(1)


@config_cmd.command('show')
@click.option('--path', '-p', default='config.yaml', help='配置文件路径')
@click.pass_context
def config_show(ctx, path):
    """显示当前配置"""
    try:
        manager = ConfigManager(path)
        config_dict = manager.to_dict()

        console.print(Panel(
            f"[bold]配置文件:[/bold] {path}\n\n"
            f"[cyan]拒绝原因分类:[/cyan]\n"
            + "\n".join([f"  - {k}" for k in config_dict.get('reason_keyword_map', {}).keys()])
            + f"\n\n[cyan]归因规则:[/cyan]\n"
            + "\n".join([f"  - {k}: {v}" for k, v in config_dict.get('attribution_rules', {}).items()]),
            title="当前配置"
        ))

    except FileNotFoundError:
        console.print(f"[bold yellow]配置文件不存在:[/bold yellow] {path}")
        console.print("使用 [cyan]config init[/cyan] 创建默认配置")
        sys.exit(1)
    except Exception as e:
        console.print(f"[bold red]错误:[/bold red] {str(e)}")
        sys.exit(1)


@config_cmd.command('validate')
@click.option('--path', '-p', default='config.yaml', help='配置文件路径')
@click.pass_context
def config_validate(ctx, path):
    """校验配置文件"""
    try:
        manager = ConfigManager(path)
        is_valid, error = manager.validate_config()

        if is_valid:
            console.print(f"[bold green]配置文件校验通过:[/bold green] {path}")
        else:
            console.print(f"[bold red]配置文件校验失败:[/bold red]")
            console.print(f"  错误: {error}")
            sys.exit(1)

    except FileNotFoundError:
        console.print(f"[bold red]错误:[/bold red] 文件不存在: {path}")
        sys.exit(1)


@config_cmd.command('edit')
@click.option('--path', '-p', default='config.yaml', help='配置文件路径')
@click.pass_context
def config_edit(ctx, path):
    """编辑配置文件（交互式）"""
    console.print("[bold yellow]交互式编辑尚未实现[/bold yellow]")
    console.print("请手动编辑配置文件或使用 config init 创建默认配置")


def main():
    """CLI 主入口"""
    cli(obj={})


if __name__ == '__main__':
    main()