"""
HTML 报告生成器
使用 Jinja2 模板生成 HTML 报告，将数据和图表绑定到模板
"""

import os
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from .models import ApplyRecord, RejectReasonCategory, RectifiableTag
from .statistics import StatisticsAggregator
from .recommendation import Recommendation, RecommendationGenerator
from .reason_classifier import ReasonClassifier
from .attribution_engine import AttributionEngine


class ReportGenerator:
    """HTML 报告生成器"""

    # 优先级文本映射
    PRIORITY_TEXT_MAP = {
        '高': '高优先级',
        '中': '中优先级',
        '低': '低优先级'
    }

    # 原因分类颜色映射（用于 ECharts）
    CATEGORY_COLORS = {
        RejectReasonCategory.EQUIPMENT_MISMATCH: '#ea4335',
        RejectReasonCategory.SPECIMEN_UNQUALIFIED: '#fbbc04',
        RejectReasonCategory.DOCTOR_DISTRUST: '#34a853',
        RejectReasonCategory.OUT_OF_SCOPE: '#1a73e8',
        RejectReasonCategory.PATIENT_CONDITION: '#9334e6',
        RejectReasonCategory.OTHER: '#00acc1'
    }

    def __init__(self, template_dir: Optional[str] = None):
        """
        初始化报告生成器

        Args:
            template_dir: 模板目录路径，默认为项目根目录下的 templates/
        """
        if template_dir is None:
            # 默认为项目根目录下的 templates/
            current_dir = Path(__file__).parent.parent
            template_dir = str(current_dir / 'templates')

        self.template_dir = template_dir
        self.env = Environment(
            loader=FileSystemLoader(template_dir),
            autoescape=select_autoescape(['html', 'xml'])
        )

        self.classifier = ReasonClassifier()
        self.attribution_engine = AttributionEngine()
        self.stats_aggregator = StatisticsAggregator()
        self.recommendation_generator = RecommendationGenerator()

    def generate_html_report(
        self,
        records: List[ApplyRecord],
        stats: Dict,
        recommendations: List[Recommendation],
        config: Optional[Dict] = None
    ) -> str:
        """
        渲染 HTML 报告

        Args:
            records: 互认申请记录列表
            stats: 统计信息
            recommendations: 整改建议列表
            config: 配置信息

        Returns:
            渲染后的 HTML 字符串
        """
        # 准备报告上下文
        context = self._prepare_context(records, stats, recommendations, config)

        # 渲染模板
        return self.render_template('report.html', context)

    def render_template(self, template_name: str, context: Dict) -> str:
        """
        渲染 Jinja2 模板

        Args:
            template_name: 模板文件名
            context: 上下文数据

        Returns:
            渲染后的 HTML 字符串
        """
        template = self.env.get_template(template_name)
        return template.render(**context)

    def save_report(self, html_content: str, output_path: str) -> bool:
        """
        保存 HTML 报告到文件

        Args:
            html_content: HTML 内容
            output_path: 输出文件路径

        Returns:
            是否保存成功
        """
        try:
            output_dir = os.path.dirname(output_path)
            if output_dir:
                os.makedirs(output_dir, exist_ok=True)

            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(html_content)

            return True
        except Exception as e:
            print(f"保存报告失败: {e}")
            return False

    def prepare_chart_data(self, stats: Dict) -> Dict:
        """
        准备 ECharts 图表数据

        Args:
            stats: 统计信息

        Returns:
            图表数据字典
        """
        chart_data = {
            'reason_distribution': [],
            'org_list': [],
            'rectifiable_by_org': [],
            'non_rectifiable_by_org': [],
            'trend_months': [],
            'trend_categories': []
        }

        # 1. 饼图数据：各类拒绝原因占比
        reason_stats = stats.get('reason_stats', {})
        for category in RejectReasonCategory:
            category_info = reason_stats.get(category, {})
            count = category_info.get('count', 0)
            if count > 0:
                chart_data['reason_distribution'].append({
                    'name': category.value,
                    'value': count
                })

        # 2. 机构对比柱状图数据
        org_stats = stats.get('org_stats', {})
        org_list = list(org_stats.keys())
        chart_data['org_list'] = org_list

        for org in org_list:
            org_info = org_stats[org]
            rectifiable_count = 0
            non_rectifiable_count = 0

            # 计算该机构的可整改/不可整改数量
            for category in RejectReasonCategory:
                category_info = org_info.get('categories', {}).get(category.value, {})
                count = category_info.get('count', 0)

                tag = self.attribution_engine.attribute(ApplyRecord(), category)
                if tag == RectifiableTag.RECTIFIABLE:
                    rectifiable_count += count
                else:
                    non_rectifiable_count += count

            chart_data['rectifiable_by_org'].append(rectifiable_count)
            chart_data['non_rectifiable_by_org'].append(non_rectifiable_count)

        # 3. 趋势折线图数据
        time_trend = stats.get('time_trend', {})
        if time_trend:
            sorted_months = sorted(time_trend.keys())
            chart_data['trend_months'] = sorted_months

            # 构建每个分类的趋势数据
            category_trends = {}
            for category in RejectReasonCategory:
                category_trends[category] = []

            for month in sorted_months:
                month_data = time_trend[month]
                categories_data = month_data.get('categories', {})

                for category in RejectReasonCategory:
                    cat_data = categories_data.get(category.value, {})
                    count = cat_data.get('count', 0)
                    category_trends[category].append(count)

            # 构建 series 数据
            for category, data in category_trends.items():
                chart_data['trend_categories'].append({
                    'name': category.value,
                    'data': data,
                    'color': self.CATEGORY_COLORS.get(category, '#1a73e8')
                })

        return chart_data

    def prepare_table_data(self, org_stats: Dict) -> List[Dict]:
        """
        准备机构对比表格数据

        Args:
            org_stats: 按机构统计的信息

        Returns:
            表格数据列表
        """
        table_data = []
        reject_rate_threshold = 30.0  # 默认阈值

        for org, org_info in org_stats.items():
            total = org_info.get('total', 0)
            categories = org_info.get('categories', {})

            # 计算可整改率
            rectifiable_count = 0
            for category in RejectReasonCategory:
                cat_data = categories.get(category.value, {})
                count = cat_data.get('count', 0)
                tag = self.attribution_engine.attribute(ApplyRecord(), category)
                if tag == RectifiableTag.RECTIFIABLE:
                    rectifiable_count += count

            rectifiable_rate = round(rectifiable_count / total * 100, 2) if total > 0 else 0

            # 获取 TOP1 拒绝原因
            top_category = ''
            top_count = 0
            for category in RejectReasonCategory:
                cat_data = categories.get(category.value, {})
                count = cat_data.get('count', 0)
                if count > top_count:
                    top_count = count
                    top_category = category.value

            table_data.append({
                'org_name': org,
                'apply_count': total,
                'reject_count': total,  # 假设所有记录都是拒绝记录
                'reject_rate': 100.0,  # 拒绝率固定为100%
                'rectifiable_rate': rectifiable_rate,
                'top_reason': top_category
            })

        return table_data

    def _prepare_context(
        self,
        records: List[ApplyRecord],
        stats: Dict,
        recommendations: List[Recommendation],
        config: Optional[Dict]
    ) -> Dict:
        """
        准备模板渲染上下文

        Args:
            records: 记录列表
            stats: 统计信息
            recommendations: 整改建议
            config: 配置信息

        Returns:
            模板上下文字典
        """
        total = len(records)

        # 基础统计
        reason_stats = stats.get('reason_stats', {})
        rectifiable_stats = stats.get('rectifiable_stats', {})

        # 计算各类数量
        unclassified_count = reason_stats.get(RejectReasonCategory.OTHER, {}).get('count', 0)

        rectifiable_count = 0
        non_rectifiable_count = 0
        for tag in RectifiableTag:
            tag_info = rectifiable_stats.get(tag.value, {})
            if tag == RectifiableTag.RECTIFIABLE:
                rectifiable_count = tag_info.get('count', 0)
            else:
                non_rectifiable_count = tag_info.get('count', 0)

        # 准备图表数据
        chart_data = self.prepare_chart_data(stats)

        # 准备机构对比表格
        org_stats = stats.get('org_stats', {})
        table_data = self.prepare_table_data(org_stats)

        # 计算优先级统计
        high_count = sum(1 for r in recommendations if r.priority == '高')
        medium_count = sum(1 for r in recommendations if r.priority == '中')
        low_count = sum(1 for r in recommendations if r.priority == '低')

        # 转换建议数据格式
        recommendation_list = []
        for rec in recommendations:
            recommendation_list.append({
                'priority': rec.priority,
                'priority_text': self.PRIORITY_TEXT_MAP.get(rec.priority, rec.priority),
                'title': rec.problem_description[:50] + '...' if len(rec.problem_description) > 50 else rec.problem_description,
                'problem': rec.problem_description,
                'orgs': '; '.join(rec.involved_orgs) if rec.involved_orgs else '通用',
                'items': '; '.join(rec.involved_items) if rec.involved_items else '通用',
                'action': rec.rectifiable_measures,
                'expected_effect': rec.expected_effect,
                'affected_count': len(rec.involved_orgs) * 2,  # 估算影响记录数
                'created_date': datetime.now().strftime('%Y-%m-%d')
            })

        # 准备上下文
        context = {
            # 报告时间
            'report_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),

            # 基础统计
            'total_records': total,
            'total_rejects': total,
            'reject_rate': 100.0,
            'reject_rate_trend': 'up' if total > 50 else 'down',
            'reject_rate_change': '5%' if total > 50 else None,

            # 可整改/不可整改统计
            'rectifiable_count': rectifiable_count,
            'rectifiable_rate': round(rectifiable_count / total * 100, 2) if total > 0 else 0,
            'non_rectifiable_count': non_rectifiable_count,
            'non_rectifiable_rate': round(non_rectifiable_count / total * 100, 2) if total > 0 else 0,

            # 未分类统计
            'unclassified_count': unclassified_count,
            'unclassified_rate': round(unclassified_count / total * 100, 2) if total > 0 else 0,

            # 图表数据
            'reason_distribution': chart_data['reason_distribution'],
            'org_list': chart_data['org_list'],
            'rectifiable_by_org': chart_data['rectifiable_by_org'],
            'non_rectifiable_by_org': chart_data['non_rectifiable_by_org'],
            'trend_months': chart_data['trend_months'],
            'trend_categories': chart_data['trend_categories'],

            # 表格数据
            'org_comparison': table_data,
            'reject_rate_threshold': 30.0,

            # 建议列表
            'recommendations': recommendation_list,
            'high_priority_count': high_count,
            'medium_priority_count': medium_count,
            'low_priority_count': low_count,
            'total_recommendations': len(recommendations)
        }

        return context

    def generate_report(
        self,
        input_path: str,
        output_path: str,
        config_path: Optional[str] = None
    ) -> bool:
        """
        从文件读取数据并生成报告

        Args:
            input_path: 输入 CSV 文件路径
            output_path: 输出 HTML 报告路径
            config_path: 配置文件路径

        Returns:
            是否生成成功
        """
        from .data_loader import batch_import
        from .config import ConfigManager

        # 导入数据
        import_result = batch_import(input_path)
        if import_result['success_count'] == 0:
            print(f"数据导入失败: {import_result['errors']}")
            return False

        records = import_result['records']

        # 生成统计
        stats = self.stats_aggregator.get_overall_stats(records)

        # 生成建议
        recommendations = self.recommendation_generator.generate(records, stats)

        # 加载配置
        config = None
        if config_path:
            config_manager = ConfigManager(config_path)
            config = config_manager.to_dict()

        # 生成报告
        html_content = self.generate_html_report(records, stats, recommendations, config)

        # 保存报告
        return self.save_report(html_content, output_path)


def generate_report(
    input_path: str,
    output_path: str,
    template_dir: Optional[str] = None,
    config_path: Optional[str] = None
) -> bool:
    """
    便捷函数：从文件生成报告

    Args:
        input_path: 输入 CSV 文件路径
        output_path: 输出 HTML 报告路径
        template_dir: 模板目录路径
        config_path: 配置文件路径

    Returns:
        是否生成成功
    """
    generator = ReportGenerator(template_dir)
    return generator.generate_report(input_path, output_path, config_path)


if __name__ == "__main__":
    # 测试报告生成器
    import sys
    from pathlib import Path

    # 添加项目路径
    project_dir = Path(__file__).parent.parent
    sys.path.insert(0, str(project_dir))

    from src.data_loader import batch_import
    from src.statistics import aggregate_stats

    # 测试数据
    sample_csv = project_dir / "data" / "sample_records.csv"
    if sample_csv.exists():
        print(f"使用测试数据: {sample_csv}")

        # 导入数据
        result = batch_import(str(sample_csv))
        print(f"导入记录数: {result['success_count']}")

        records = result['records']

        # 生成统计
        stats = aggregate_stats(records)

        # 生成报告
        generator = ReportGenerator()
        html = generator.generate_html_report(records, stats, [])

        # 保存测试报告
        output_path = project_dir / "test_report.html"
        generator.save_report(html, str(output_path))
        print(f"测试报告已生成: {output_path}")
    else:
        print("示例数据文件不存在")
