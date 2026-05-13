"""
互认拒绝原因归因引擎 - 主入口
支持直接运行或模块导入
"""

import sys
import argparse
from pathlib import Path

# 版本信息
__version__ = "0.1.0"
__author__ = "Mutual Recuse Analyzer"
__description__ = "互认拒绝原因归因引擎 - 输入各机构上传的检查检验互认记录（CSV格式），自动将拒绝原因归类为「可整改因素」与「不可整改因素」，生成整改建议清单与HTML可视化报告"

from .cli import cli


def main():
    """主入口函数"""
    # 解析命令行参数
    parser = argparse.ArgumentParser(
        description=__description__,
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument('--version', '-v', action='version', version=f'%(prog)s {__version__}')
    parser.add_argument('--verbose', '-V', action='store_true', help='显示详细日志')
    parser.add_argument('--quiet', '-q', action='store_true', help='静默模式')
    parser.add_argument('command', nargs='?', help='子命令（import/analyze/report/config）')
    parser.add_argument('args', nargs='*', help='子命令参数')

    args = parser.parse_args()

    # 如果没有子命令，显示帮助
    if not args.command:
        # 显示 CLI 帮助
        cli.main(standalone_mode=False)
        return

    # 注入 verbose 和 quiet 到全局
    if hasattr(cli, 'make_context'):
        # 调用 CLI 主命令
        try:
            ctx = cli.make_context(args.command, args.args or [])
            if args.verbose:
                ctx.obj = ctx.obj or {}
                ctx.obj['verbose'] = True
            if args.quiet:
                ctx.obj = ctx.obj or {}
                ctx.obj['quiet'] = True
            cli.invoke(ctx)
        except SystemExit:
            raise
        except Exception as e:
            print(f"错误: {e}")
            sys.exit(1)
    else:
        cli.main()


def version():
    """显示版本信息"""
    print(f"{__description__}")
    print(f"版本: {__version__}")


def init_project():
    """初始化项目目录结构"""
    project_dir = Path(__file__).parent.parent

    # 创建必要目录
    dirs = ['data', 'templates', 'output', 'logs']
    for d in dirs:
        (project_dir / d).mkdir(exist_ok=True)

    # 创建示例数据（如果不存在）
    sample_data = project_dir / 'data' / 'sample_records.csv'
    if not sample_data.exists():
        # 创建空的示例数据
        sample_data.write_text(
            "申请机构,接收机构,项目代码,项目名称,拒绝时间,拒绝原因代码,拒绝原因文本\n",
            encoding='utf-8'
        )

    # 创建默认配置（如果不存在）
    config_file = project_dir / 'config.yaml'
    if not config_file.exists():
        from .config import create_default_config
        create_default_config(str(config_file))

    print("项目目录结构初始化完成")


if __name__ == '__main__':
    main()