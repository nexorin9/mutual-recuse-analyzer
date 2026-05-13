"""
互认记录统计聚合模块
按机构、按项目、按时间段聚合拒绝原因分布，生成多维度统计报表
"""

from collections import Counter, defaultdict
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from .models import ApplyRecord, RejectReasonCategory, RectifiableTag
from .reason_classifier import ReasonClassifier
from .attribution_engine import AttributionEngine


class StatisticsAggregator:
    """统计聚合器 - 生成多维度统计报表"""

    def __init__(self):
        """初始化统计聚合器"""
        self.classifier = ReasonClassifier()
        self.attribution_engine = AttributionEngine()

    def _classify_record(self, record: ApplyRecord) -> RejectReasonCategory:
        """对记录进行分类"""
        return self.classifier.classify(record.reject_reason_text)

    def _attribute_record(self, record: ApplyRecord, category: RejectReasonCategory) -> RectifiableTag:
        """对记录进行归因"""
        return self.attribution_engine.attribute(record, category)

    def by_reason_category(
        self, records: List[ApplyRecord]
    ) -> Dict[RejectReasonCategory, Dict[str, int | float]]:
        """
        按拒绝原因分类统计数量和占比

        Args:
            records: 互认申请记录列表

        Returns:
            Dict[RejectReasonCategory, {"count": int, "percentage": float}]
        """
        if not records:
            return {}

        total = len(records)
        category_counter = Counter()

        for record in records:
            category = self._classify_record(record)
            category_counter[category] += 1

        result = {}
        for category in RejectReasonCategory:
            count = category_counter.get(category, 0)
            result[category] = {
                'count': count,
                'percentage': round(count / total * 100, 2) if total > 0 else 0
            }

        return result

    def by_org(
        self, records: List[ApplyRecord]
    ) -> Dict[str, Dict[str, Dict[str, int | float]]]:
        """
        按申请机构统计各类原因分布

        Args:
            records: 互认申请记录列表

        Returns:
            Dict[org_name, {category: {"count": int, "percentage": float}}]
        """
        if not records:
            return {}

        # 按机构分组
        org_records: Dict[str, List[ApplyRecord]] = defaultdict(list)
        for record in records:
            org_records[record.apply_org].append(record)

        result = {}
        for org, org_recs in org_records.items():
            total = len(org_recs)
            category_counter = Counter()

            for record in org_recs:
                category = self._classify_record(record)
                category_counter[category] += 1

            org_stats = {}
            for category in RejectReasonCategory:
                count = category_counter.get(category, 0)
                org_stats[category.value] = {
                    'count': count,
                    'percentage': round(count / total * 100, 2) if total > 0 else 0
                }

            result[org] = {
                'total': total,
                'categories': org_stats
            }

        return result

    def by_item(
        self, records: List[ApplyRecord]
    ) -> Dict[str, Dict[str, Dict[str, int | float]]]:
        """
        按检查检验项目统计原因分布

        Args:
            records: 互认申请记录列表

        Returns:
            Dict[item_name, {category: {"count": int, "percentage": float}}]
        """
        if not records:
            return {}

        # 按项目分组
        item_records: Dict[str, List[ApplyRecord]] = defaultdict(list)
        for record in records:
            item_records[record.item_name].append(record)

        result = {}
        for item_name, item_recs in item_records.items():
            total = len(item_recs)
            category_counter = Counter()

            for record in item_recs:
                category = self._classify_record(record)
                category_counter[category] += 1

            item_stats = {}
            for category in RejectReasonCategory:
                count = category_counter.get(category, 0)
                item_stats[category.value] = {
                    'count': count,
                    'percentage': round(count / total * 100, 2) if total > 0 else 0
                }

            result[item_name] = {
                'total': total,
                'categories': item_stats
            }

        return result

    def by_time_period(
        self, records: List[ApplyRecord], freq: str = 'M'
    ) -> Dict[str, Dict[str, int | float]]:
        """
        按月/周统计趋势

        Args:
            records: 互认申请记录列表
            freq: 时间频率，'M'=月，'W'=周，'D'=日

        Returns:
            Dict[period, {category: {"count": int, "percentage": float}}]
        """
        if not records:
            return {}

        # 按时间段分组
        period_records: Dict[str, List[ApplyRecord]] = defaultdict(list)
        for record in records:
            if not record.reject_time:
                continue
            dt = self._parse_time(record.reject_time)
            if dt is None:
                continue

            if freq == 'M':
                period_key = dt.strftime('%Y-%m')
            elif freq == 'W':
                period_key = f"{dt.year}-W{dt.isocalendar()[1]:02d}"
            elif freq == 'D':
                period_key = dt.strftime('%Y-%m-%d')
            else:
                period_key = dt.strftime('%Y-%m')

            period_records[period_key].append(record)

        result = {}
        for period, period_recs in sorted(period_records.items()):
            total = len(period_recs)
            category_counter = Counter()

            for record in period_recs:
                category = self._classify_record(record)
                category_counter[category] += 1

            period_stats = {}
            for category in RejectReasonCategory:
                count = category_counter.get(category, 0)
                period_stats[category.value] = {
                    'count': count,
                    'percentage': round(count / total * 100, 2) if total > 0 else 0
                }

            result[period] = {
                'total': total,
                'categories': period_stats
            }

        return result

    def by_rectifiable(
        self, records: List[ApplyRecord]
    ) -> Dict[str, Dict[str, int | float]]:
        """
        按可整改/不可整改分类统计

        Args:
            records: 互认申请记录列表

        Returns:
            Dict[tag, {"count": int, "percentage": float}]
        """
        if not records:
            return {}

        total = len(records)
        tag_counter = Counter()

        for record in records:
            category = self._classify_record(record)
            tag = self._attribute_record(record, category)
            tag_counter[tag] += 1

        result = {}
        for tag in RectifiableTag:
            count = tag_counter.get(tag, 0)
            result[tag.value] = {
                'count': count,
                'percentage': round(count / total * 100, 2) if total > 0 else 0
            }

        return result

    def top_reject_reasons(
        self, records: List[ApplyRecord], n: int = 10
    ) -> List[Dict]:
        """
        TOP N 拒绝原因统计

        Args:
            records: 互认申请记录列表
            n: 返回前 n 条

        Returns:
            List[{"reason_text": str, "count": int, "percentage": float, "category": str}]
        """
        if not records:
            return []

        total = len(records)

        # 统计各拒绝原因文本的出现次数
        reason_counter = Counter()
        for record in records:
            reason_text = record.reject_reason_text.strip()
            if reason_text:
                reason_counter[reason_text] += 1

        # 获取 TOP N
        top_reasons = reason_counter.most_common(n)

        result = []
        for reason_text, count in top_reasons:
            # 获取该原因对应的分类
            category = self._classify_record(ApplyRecord(
                reject_reason_text=reason_text
            ))

            result.append({
                'reason_text': reason_text,
                'count': count,
                'percentage': round(count / total * 100, 2) if total > 0 else 0,
                'category': category.value
            })

        return result

    def cross_org_comparison(
        self, records: List[ApplyRecord]
    ) -> Dict[str, Dict[str, int | float | str]]:
        """
        跨机构对比分析

        Args:
            records: 互认申请记录列表

        Returns:
            Dict[org_name, {
                "total": int,
                "reject_count": int,
                "reject_rate": float,
                "rectifiable_count": int,
                "rectifiable_rate": float,
                "top_category": str
            }]
        """
        if not records:
            return {}

        # 按机构分组
        org_records: Dict[str, List[ApplyRecord]] = defaultdict(list)
        for record in records:
            org_records[record.apply_org].append(record)

        result = {}
        for org, org_recs in org_records.items():
            total = len(org_recs)

            # 统计各类别
            category_counter = Counter()
            rectifiable_count = 0

            for record in org_recs:
                category = self._classify_record(record)
                category_counter[category] += 1

                tag = self._attribute_record(record, category)
                if tag == RectifiableTag.RECTIFIABLE:
                    rectifiable_count += 1

            # 获取 TOP 类别
            top_category = category_counter.most_common(1)
            top_category_name = top_category[0][0].value if top_category else '无'

            # 计算拒绝率（此处假设所有记录都是被拒绝的）
            reject_count = total
            reject_rate = 100.0  # 所有记录都是拒绝记录
            rectifiable_rate = round(rectifiable_count / total * 100, 2) if total > 0 else 0

            result[org] = {
                'total': total,
                'reject_count': reject_count,
                'reject_rate': reject_rate,
                'rectifiable_count': rectifiable_count,
                'rectifiable_rate': rectifiable_rate,
                'top_category': top_category_name
            }

        # 按拒绝率排序
        sorted_result = dict(
            sorted(result.items(), key=lambda x: x[1]['reject_rate'], reverse=True)
        )

        return sorted_result

    def _parse_time(self, time_str: str) -> Optional[datetime]:
        """解析时间字符串"""
        if not time_str:
            return None

        formats = [
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%d %H:%M',
            '%Y-%m-%d',
        ]

        for fmt in formats:
            try:
                return datetime.strptime(time_str, fmt)
            except ValueError:
                continue

        return None

    def get_overall_stats(self, records: List[ApplyRecord]) -> Dict[str, any]:
        """
        获取整体统计信息（综合视图）

        Args:
            records: 互认申请记录列表

        Returns:
            包含各维度统计的汇总字典
        """
        total = len(records)
        if total == 0:
            return {
                'total': 0,
                'reason_stats': {},
                'rectifiable_stats': {},
                'org_count': 0,
                'item_count': 0
            }

        return {
            'total': total,
            'reason_stats': self.by_reason_category(records),
            'rectifiable_stats': self.by_rectifiable(records),
            'org_count': len(set(r.apply_org for r in records)),
            'item_count': len(set(r.item_name for r in records)),
            'top_reasons': self.top_reject_reasons(records, 5),
            'time_trend': self.by_time_period(records, 'M')
        }


def aggregate_stats(records: List[ApplyRecord]) -> Dict:
    """
    便捷函数：直接获取整体统计

    Args:
        records: 互认申请记录列表

    Returns:
        统计汇总字典
    """
    aggregator = StatisticsAggregator()
    return aggregator.get_overall_stats(records)
