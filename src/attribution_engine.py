"""
互认拒绝原因归因判断引擎
根据拒绝原因分类判断「可整改」vs「不可整改」
"""

from typing import Dict, List, Optional, Tuple

import yaml

from .models import ApplyRecord, RejectReasonCategory, RectifiableTag


class AttributionEngine:
    """归因判断引擎 - 判断拒绝原因是否可整改"""

    # 默认归因规则映射
    DEFAULT_ATTRIBUTION_RULES: Dict[RejectReasonCategory, Tuple[RectifiableTag, str]] = {
        RejectReasonCategory.EQUIPMENT_MISMATCH: (
            RectifiableTag.RECTIFIABLE,
            "设备不符合可通过设备升级、校准或参数调整解决"
        ),
        RejectReasonCategory.SPECIMEN_UNQUALIFIED: (
            RectifiableTag.RECTIFIABLE,
            "标本不合格可通过规范采样流程、培训采样人员解决"
        ),
        RejectReasonCategory.DOCTOR_DISTRUST: (
            RectifiableTag.RECTIFIABLE,
            "医师不信任可通过开展互认宣传培训、沟通协调解决"
        ),
        RejectReasonCategory.OUT_OF_SCOPE: (
            RectifiableTag.NON_RECTIFIABLE,
            "超出互认范围属于政策因素，医院无法自行整改，需推动政策调整"
        ),
        RejectReasonCategory.PATIENT_CONDITION: (
            RectifiableTag.NON_RECTIFIABLE,
            "患者病情差异属于个体因素，不可控，无法通过医院内部整改解决"
        ),
        RejectReasonCategory.OTHER: (
            RectifiableTag.NON_RECTIFIABLE,
            "其他原因需人工评估判断，暂标记为不可整改"
        ),
    }

    def __init__(self, config_path: Optional[str] = None):
        """
        初始化归因引擎

        Args:
            config_path: 配置文件路径，如果为None则使用默认规则
        """
        self._attribution_rules: Dict[RejectReasonCategory, Tuple[RectifiableTag, str]] = (
            self.DEFAULT_ATTRIBUTION_RULES.copy()
        )

        if config_path:
            self._load_config(config_path)

    def _load_config(self, config_path: str) -> None:
        """
        从配置文件加载归因规则

        Args:
            config_path: 配置文件路径
        """
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)

            if not config or 'attribution_rules' not in config:
                return

            attribution_rules = config.get('attribution_rules', {})
            for category_str, rule in attribution_rules.items():
                # 将字符串枚举名转换为枚举
                try:
                    category = RejectReasonCategory[category_str.upper()]
                except KeyError:
                    continue

                rectifiable = rule.get('rectifiable', True)
                reason = rule.get('reason', '')

                tag = RectifiableTag.RECTIFIABLE if rectifiable else RectifiableTag.NON_RECTIFIABLE
                self._attribution_rules[category] = (tag, reason)

        except (FileNotFoundError, yaml.YAMLError, KeyError):
            # 配置文件不存在或格式错误，使用默认规则
            pass

    def attribute(self, record: ApplyRecord, category: RejectReasonCategory) -> RectifiableTag:
        """
        根据分类判断可整改性

        Args:
            record: 互认申请记录
            category: 拒绝原因分类

        Returns:
            RectifiableTag: 可整改性标签
        """
        result, _ = self.attribute_with_reason(record, category)
        return result

    def attribute_with_reason(
        self, record: ApplyRecord, category: RejectReasonCategory
    ) -> Tuple[RectifiableTag, str]:
        """
        根据分类判断可整改性，并返回判断依据

        Args:
            record: 互认申请记录
            category: 拒绝原因分类

        Returns:
            (RectifiableTag, str): 可整改性标签和判断依据
        """
        if category not in self._attribution_rules:
            return (RectifiableTag.NON_RECTIFIABLE, "未知分类，需人工评估")

        return self._attribution_rules[category]

    def batch_attribute(
        self, records: List[ApplyRecord], categories: List[RejectReasonCategory]
    ) -> List[Tuple[RectifiableTag, str]]:
        """
        批量归因

        Args:
            records: 互认申请记录列表
            categories: 对应的拒绝原因分类列表

        Returns:
            List[(RectifiableTag, str)]: 归因结果列表
        """
        if len(records) != len(categories):
            raise ValueError("records 和 categories 长度必须一致")

        return [self.attribute_with_reason(record, cat) for record, cat in zip(records, categories)]

    def get_attribution_stats(
        self, results: List[Tuple[RectifiableTag, str]]
    ) -> Dict[str, Dict[str, int]]:
        """
        获取归因统计信息

        Args:
            results: 归因结果列表

        Returns:
            统计信息字典
        """
        rectifiable_count = sum(
            1 for tag, _ in results if tag == RectifiableTag.RECTIFIABLE
        )
        non_rectifiable_count = len(results) - rectifiable_count

        total = len(results) if results else 1

        return {
            'rectifiable': {
                'count': rectifiable_count,
                'percentage': round(rectifiable_count / total * 100, 2) if total > 0 else 0
            },
            'non_rectifiable': {
                'count': non_rectifiable_count,
                'percentage': round(non_rectifiable_count / total * 100, 2) if total > 0 else 0
            }
        }

    def set_custom_rule(
        self, category: RejectReasonCategory, tag: RectifiableTag, reason: str
    ) -> None:
        """
        设置自定义归因规则（运行时修改）

        Args:
            category: 拒绝原因分类
            tag: 可整改性标签
            reason: 判断依据
        """
        self._attribution_rules[category] = (tag, reason)


def attribute(record: ApplyRecord, category: RejectReasonCategory) -> RectifiableTag:
    """
    便捷函数：直接判断可整改性

    Args:
        record: 互认申请记录
        category: 拒绝原因分类

    Returns:
        RectifiableTag: 可整改性标签
    """
    engine = AttributionEngine()
    return engine.attribute(record, category)


def attribute_with_reason(
    record: ApplyRecord, category: RejectReasonCategory
) -> Tuple[RectifiableTag, str]:
    """
    便捷函数：直接判断可整改性（带原因）

    Args:
        record: 互认申请记录
        category: 拒绝原因分类

    Returns:
        (RectifiableTag, str): 可整改性标签和判断依据
    """
    engine = AttributionEngine()
    return engine.attribute_with_reason(record, category)