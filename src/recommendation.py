"""
互认拒绝原因整改建议生成器
根据归因分析结果生成整改建议清单，针对可整改因素给出具体建议
"""

from dataclasses import dataclass
from typing import Dict, List

from .models import ApplyRecord, RejectReasonCategory, RectifiableTag
from .reason_classifier import ReasonClassifier
from .attribution_engine import AttributionEngine
from .statistics import StatisticsAggregator


@dataclass
class Recommendation:
    """整改建议"""
    priority: str  # 高/中/低
    problem_description: str  # 问题描述
    involved_orgs: List[str]  # 涉及机构
    involved_items: List[str]  # 涉及项目
    rectifiable_measures: str  # 整改措施
    expected_effect: str  # 预期效果
    category: str  # 所属分类


class RecommendationGenerator:
    """整改建议生成器"""

    # 整改建议模板字典
    RECTIFICATION_TEMPLATES: Dict[RejectReasonCategory, Dict] = {
        RejectReasonCategory.EQUIPMENT_MISMATCH: {
            "problem": "设备分辨率、机型等不符合互认要求，导致检查结果无法互认",
            "measures": "建议对相关设备进行升级、校准或参数调整，推动与互认标准对接；可联系设备厂商技术支持",
            "expected": "设备符合率提升，减少因设备问题导致的拒绝"
        },
        RejectReasonCategory.SPECIMEN_UNQUALIFIED: {
            "problem": "标本不合格（污染、量少、溶血、凝血等），影响检验结果准确性",
            "measures": "建议开展采样规范化培训，加强采样质量监控，完善标本保存运输流程，建立标本质量追溯机制",
            "expected": "标本合格率提升，减少因标本问题导致的拒绝"
        },
        RejectReasonCategory.DOCTOR_DISTRUST: {
            "problem": "医师不信任外院检查结果，对互认质量存疑，要求患者重新检查",
            "measures": "建议开展互认宣传培训，加强医患沟通，建立结果争议处理机制，制定互认操作规范",
            "expected": "医师信任度提升，互认率提高，减少不必要的重复检查"
        },
        RejectReasonCategory.OUT_OF_SCOPE: {
            "problem": "检查项目不在互认目录范围内，属于政策限定",
            "measures": "建议推动将相关项目纳入互认目录，或建立补充互认机制；可向医保办反馈推动政策完善",
            "expected": "扩大互认范围，减少因政策限制导致的拒绝"
        },
        RejectReasonCategory.PATIENT_CONDITION: {
            "problem": "患者病情存在个体差异，医师认为需要根据具体情况重新检查",
            "measures": "建议建立个案评估机制，在保障医疗安全前提下推动互认；完善病情变化时的处理流程",
            "expected": "在确保医疗安全的前提下提高互认率"
        },
        RejectReasonCategory.OTHER: {
            "problem": "拒绝原因不明确或存在其他特殊情况，无法归类",
            "measures": "建议进一步调查具体原因，明确拒绝依据后针对性改进；建议医院完善拒绝原因记录规范",
            "expected": "明确拒绝原因，制定针对性整改方案"
        }
    }

    def __init__(self):
        """初始化建议生成器"""
        self.classifier = ReasonClassifier()
        self.attribution_engine = AttributionEngine()
        self.aggregator = StatisticsAggregator()

    def generate(
        self, records: List[ApplyRecord], stats: Dict
    ) -> List[Recommendation]:
        """
        生成整改建议列表

        Args:
            records: 互认申请记录列表
            stats: 统计信息（包含 reason_stats、rectifiable_stats 等）

        Returns:
            整改建议列表
        """
        recommendations = []

        # 按拒绝原因分类统计
        reason_stats = stats.get('reason_stats', {})

        for category in RejectReasonCategory:
            category_info = reason_stats.get(category)
            if not category_info or category_info['count'] == 0:
                continue

            count = category_info['count']
            percentage = category_info['percentage']

            # 判断是否可整改
            tag = self.attribution_engine.attribute(ApplyRecord(), category)

            # 不可整改的跳过
            if tag == RectifiableTag.NON_RECTIFIABLE:
                continue

            # 获取模板
            template = self.RECTIFICATION_TEMPLATES.get(category)
            if not template:
                continue

            # 获取涉及机构和项目
            involved_orgs = self._get_orgs_for_category(records, category)
            involved_items = self._get_items_for_category(records, category)

            # 确定优先级
            priority = self._determine_priority(count, percentage)

            recommendation = Recommendation(
                priority=priority,
                problem_description=template['problem'],
                involved_orgs=involved_orgs,
                involved_items=involved_items,
                rectifiable_measures=template['measures'],
                expected_effect=template['expected'],
                category=category.value
            )
            recommendations.append(recommendation)

        return recommendations

    def generate_org_recommendations(
        self, org: str, org_records: List[ApplyRecord], stats: Dict
    ) -> List[Recommendation]:
        """
        针对特定机构生成整改建议

        Args:
            org: 机构名称
            org_records: 该机构的相关记录
            stats: 统计信息

        Returns:
            整改建议列表
        """
        recommendations = []

        # 按拒绝原因分类统计
        org_reason_stats: Dict[RejectReasonCategory, Dict] = {}
        for record in org_records:
            category = self.classifier.classify(record.reject_reason_text)
            if category not in org_reason_stats:
                org_reason_stats[category] = {'count': 0, 'percentage': 0}
            org_reason_stats[category]['count'] += 1

        total = len(org_records)
        for category, info in org_reason_stats.items():
            info['percentage'] = round(info['count'] / total * 100, 2) if total > 0 else 0

        for category, category_info in org_reason_stats.items():
            if category_info['count'] == 0:
                continue

            count = category_info['count']
            percentage = category_info['percentage']

            tag = self.attribution_engine.attribute(ApplyRecord(), category)
            if tag == RectifiableTag.NON_RECTIFIABLE:
                continue

            template = self.RECTIFICATION_TEMPLATES.get(category)
            if not template:
                continue

            involved_items = self._get_items_for_category(org_records, category)
            priority = self._determine_priority(count, percentage)

            recommendation = Recommendation(
                priority=priority,
                problem_description=template['problem'],
                involved_orgs=[org],
                involved_items=involved_items,
                rectifiable_measures=template['measures'],
                expected_effect=template['expected'],
                category=category.value
            )
            recommendations.append(recommendation)

        return recommendations

    def generate_priority_list(
        self, stats: Dict
    ) -> List[Recommendation]:
        """
        按影响程度排序的整改优先级清单

        Args:
            stats: 统计信息

        Returns:
            整改建议列表（按优先级排序）
        """
        # 按 count 和 percentage 综合排序
        reason_stats = stats.get('reason_stats', {})

        priority_list = []
        for category in RejectReasonCategory:
            category_info = reason_stats.get(category)
            if not category_info:
                continue

            count = category_info.get('count', 0)
            percentage = category_info.get('percentage', 0)

            if count == 0:
                continue

            tag = self.attribution_engine.attribute(ApplyRecord(), category)
            if tag == RectifiableTag.NON_RECTIFIABLE:
                continue

            template = self.RECTIFICATION_TEMPLATES.get(category)
            if not template:
                continue

            # 综合评分：数量占60%，占比占40%
            score = count * 0.6 + percentage * 0.4

            priority_list.append({
                'category': category,
                'count': count,
                'percentage': percentage,
                'score': score,
                'template': template
            })

        # 按综合评分排序
        priority_list.sort(key=lambda x: x['score'], reverse=True)

        recommendations = []
        for i, item in enumerate(priority_list):
            priority = '高' if i < 3 else ('中' if i < 6 else '低')

            recommendation = Recommendation(
                priority=priority,
                problem_description=item['template']['problem'],
                involved_orgs=[],
                involved_items=[],
                rectifiable_measures=item['template']['measures'],
                expected_effect=item['template']['expected'],
                category=item['category'].value
            )
            recommendations.append(recommendation)

        return recommendations

    def _get_orgs_for_category(
        self, records: List[ApplyRecord], category: RejectReasonCategory
    ) -> List[str]:
        """获取涉及指定分类的机构列表"""
        orgs = set()
        for record in records:
            if self.classifier.classify(record.reject_reason_text) == category:
                orgs.add(record.apply_org)
        return list(orgs)

    def _get_items_for_category(
        self, records: List[ApplyRecord], category: RejectReasonCategory
    ) -> List[str]:
        """获取涉及指定分类的项目列表"""
        items = set()
        for record in records:
            if self.classifier.classify(record.reject_reason_text) == category:
                items.add(record.item_name)
        return list(items)

    def _determine_priority(
        self, count: int, percentage: float
    ) -> str:
        """根据数量和占比确定优先级"""
        if count >= 10 or percentage >= 20:
            return '高'
        elif count >= 5 or percentage >= 10:
            return '中'
        else:
            return '低'

    def export_recommendations(
        self, recommendations: List[Recommendation], output_path: str
    ) -> None:
        """导出建议为结构化数据（CSV格式）"""
        import csv

        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([
                '优先级', '问题描述', '涉及机构', '涉及项目',
                '整改措施', '预期效果', '分类'
            ])

            for rec in recommendations:
                writer.writerow([
                    rec.priority,
                    rec.problem_description,
                    ';'.join(rec.involved_orgs),
                    ';'.join(rec.involved_items),
                    rec.rectifiable_measures,
                    rec.expected_effect,
                    rec.category
                ])
