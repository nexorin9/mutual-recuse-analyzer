"""
互认拒绝原因标准化引擎
将非结构化拒绝原因文本映射到标准分类
"""

import re
from typing import Dict, List, Tuple

from .models import RejectReasonCategory


class ReasonClassifier:
    """拒绝原因分类器 - 基于关键词词典的规则匹配"""

    def __init__(self):
        """初始化分类器，定义各分类的关键词词典"""
        # 设备相关关键词
        self._equipment_keywords: Dict[str, float] = {
            '分辨率': 0.9,
            '机型': 0.85,
            '老旧': 0.8,
            '设备': 0.7,
            '仪器': 0.7,
            '加装': 0.75,
            '校准': 0.7,
            '参数': 0.6,
            '品牌': 0.5,
            '型号': 0.6,
            '不符合': 0.8,
            '不匹配': 0.7,
            '不能互认': 0.9,
            '不支持': 0.7,
        }

        # 标本相关关键词
        self._specimen_keywords: Dict[str, float] = {
            '标本': 0.95,
            '不合格': 0.85,
            '污染': 0.9,
            '量少': 0.85,
            '溶血': 0.9,
            '凝血': 0.85,
            '稀释': 0.8,
            '保存': 0.7,
            '采集': 0.7,
            '送检': 0.6,
            '样本': 0.85,
            '失效': 0.8,
            '过期': 0.85,
        }

        # 医师不信任相关关键词
        self._doctor_distrust_keywords: Dict[str, float] = {
            '不认可': 0.9,
            '不信任': 0.9,
            '未做': 0.85,
            '初诊': 0.7,
            '外院': 0.6,
            '结果差异': 0.8,
            '重新检查': 0.7,
            '复查': 0.7,
            '不承认': 0.85,
            '质疑': 0.8,
            '怀疑': 0.7,
            '需确认': 0.7,
        }

        # 超出互认范围相关关键词
        self._out_of_scope_keywords: Dict[str, float] = {
            '不在互认': 0.95,
            '互认范围': 0.9,
            '不匹配': 0.7,
            '项目': 0.5,
            '未立项': 0.85,
            '未纳入': 0.85,
            '目录': 0.6,
            '超出': 0.8,
            '超过': 0.7,
            '不包括': 0.85,
            '非互认': 0.9,
            '自费': 0.7,
            '特殊': 0.6,
        }

        # 患者病情差异相关关键词
        self._patient_condition_keywords: Dict[str, float] = {
            '病情': 0.85,
            '患者': 0.6,
            '个体差异': 0.9,
            '特殊情况': 0.8,
            '体质': 0.8,
            '年龄': 0.7,
            '合并症': 0.85,
            '并发症': 0.85,
            '病程': 0.7,
            '变化': 0.6,
            '进展': 0.7,
            '危重': 0.8,
        }

        # 其他/无法分类关键词
        self._other_keywords: Dict[str, float] = {
            '其他': 0.5,
            '原因不明': 0.8,
            '无法确定': 0.8,
            '待查': 0.6,
            '不明确': 0.7,
        }

        # 关键词到分类的映射
        self._keyword_category_map: Dict[str, Tuple[RejectReasonCategory, float]] = {}

        self._build_keyword_map()

    def _build_keyword_map(self):
        """构建关键词到分类的映射表"""
        for keyword, weight in self._equipment_keywords.items():
            self._keyword_category_map[keyword] = (RejectReasonCategory.EQUIPMENT_MISMATCH, weight)

        for keyword, weight in self._specimen_keywords.items():
            existing = self._keyword_category_map.get(keyword)
            if existing is None or existing[1] < weight:
                self._keyword_category_map[keyword] = (RejectReasonCategory.SPECIMEN_UNQUALIFIED, weight)

        for keyword, weight in self._doctor_distrust_keywords.items():
            existing = self._keyword_category_map.get(keyword)
            if existing is None or existing[1] < weight:
                self._keyword_category_map[keyword] = (RejectReasonCategory.DOCTOR_DISTRUST, weight)

        for keyword, weight in self._out_of_scope_keywords.items():
            existing = self._keyword_category_map.get(keyword)
            if existing is None or existing[1] < weight:
                self._keyword_category_map[keyword] = (RejectReasonCategory.OUT_OF_SCOPE, weight)

        for keyword, weight in self._patient_condition_keywords.items():
            existing = self._keyword_category_map.get(keyword)
            if existing is None or existing[1] < weight:
                self._keyword_category_map[keyword] = (RejectReasonCategory.PATIENT_CONDITION, weight)

        for keyword, weight in self._other_keywords.items():
            existing = self._keyword_category_map.get(keyword)
            if existing is None or existing[1] < weight:
                self._keyword_category_map[keyword] = (RejectReasonCategory.OTHER, weight)

    def _clean_text(self, text: str) -> str:
        """清洗文本，便于匹配"""
        if not text:
            return ''
        text = text.lower()
        # 移除多余空格和标点
        text = re.sub(r'[\s,，、。.;;：:]+', ' ', text)
        return text.strip()

    def classify(self, reason_text: str) -> RejectReasonCategory:
        """
        将拒绝原因文本分类到标准分类

        Args:
            reason_text: 拒绝原因文本

        Returns:
            RejectReasonCategory 分类结果
        """
        category, _ = self.classify_with_confidence(reason_text)
        return category

    def classify_with_confidence(self, reason_text: str) -> Tuple[RejectReasonCategory, float]:
        """
        将拒绝原因文本分类到标准分类，并返回置信度

        Args:
            reason_text: 拒绝原因文本

        Returns:
            (RejectReasonCategory, confidence) 元组
        """
        if not reason_text or not reason_text.strip():
            return (RejectReasonCategory.OTHER, 0.0)

        cleaned_text = self._clean_text(reason_text)

        # 存储匹配到的分类和权重
        category_scores: Dict[RejectReasonCategory, float] = {}

        # 遍历关键词映射表进行匹配
        for keyword, (category, weight) in self._keyword_category_map.items():
            # 支持模糊匹配
            if keyword in cleaned_text:
                if category not in category_scores:
                    category_scores[category] = 0.0
                category_scores[category] += weight

        if not category_scores:
            return (RejectReasonCategory.OTHER, 0.0)

        # 选择得分最高的分类
        best_category = max(category_scores.keys(), key=lambda c: category_scores[c])
        best_score = category_scores[best_category]

        # 归一化置信度（最高为1.0）
        confidence = min(best_score / 10.0, 1.0)

        return (best_category, round(confidence, 2))

    def batch_classify(self, reason_texts: List[str]) -> List[RejectReasonCategory]:
        """
        批量分类拒绝原因文本

        Args:
            reason_texts: 拒绝原因文本列表

        Returns:
            分类结果列表
        """
        return [self.classify(text) for text in reason_texts]

    def batch_classify_with_confidence(
        self, reason_texts: List[str]
    ) -> List[Tuple[RejectReasonCategory, float]]:
        """
        批量分类拒绝原因文本（带置信度）

        Args:
            reason_texts: 拒绝原因文本列表

        Returns:
            (分类, 置信度) 元组列表
        """
        return [self.classify_with_confidence(text) for text in reason_texts]

    def get_unclassified_rate(self, reason_texts: List[str]) -> float:
        """
        计算未分类率（OTHER 类别的占比）

        Args:
            reason_texts: 拒绝原因文本列表

        Returns:
            未分类率（0.0 ~ 1.0）
        """
        if not reason_texts:
            return 0.0

        other_count = sum(
            1 for text in reason_texts
            if self.classify(text) == RejectReasonCategory.OTHER
        )

        return round(other_count / len(reason_texts), 4)

    def get_classification_stats(
        self, reason_texts: List[str]
    ) -> Dict[RejectReasonCategory, Dict[str, int | float]]:
        """
        获取分类统计信息

        Args:
            reason_texts: 拒绝原因文本列表

        Returns:
            各分类的数量和占比统计
        """
        total = len(reason_texts)
        if total == 0:
            return {}

        stats = {}
        for category in RejectReasonCategory:
            count = sum(
                1 for text in reason_texts
                if self.classify(text) == category
            )
            stats[category] = {
                'count': count,
                'percentage': round(count / total * 100, 2) if total > 0 else 0
            }

        return stats


def classify_reason(reason_text: str) -> RejectReasonCategory:
    """
    便捷函数：直接分类拒绝原因文本

    Args:
        reason_text: 拒绝原因文本

    Returns:
        RejectReasonCategory 分类结果
    """
    classifier = ReasonClassifier()
    return classifier.classify(reason_text)


def classify_reason_with_confidence(
    reason_text: str
) -> Tuple[RejectReasonCategory, float]:
    """
    便捷函数：直接分类拒绝原因文本（带置信度）

    Args:
        reason_text: 拒绝原因文本

    Returns:
        (RejectReasonCategory, confidence) 元组
    """
    classifier = ReasonClassifier()
    return classifier.classify_with_confidence(reason_text)