"""
互认拒绝原因分类器测试
"""

import pytest
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.reason_classifier import ReasonClassifier
from src.models import RejectReasonCategory


class TestClassify:
    """测试 classify() 方法"""

    def setup_method(self):
        """每个测试方法前初始化分类器"""
        self.classifier = ReasonClassifier()

    def test_equipment_keywords(self):
        """测试设备相关关键词分类"""
        test_cases = [
            ("设备分辨率不符合要求", RejectReasonCategory.EQUIPMENT_MISMATCH),
            ("机型太老旧无法互认", RejectReasonCategory.EQUIPMENT_MISMATCH),
            ("仪器校准参数不匹配", RejectReasonCategory.EQUIPMENT_MISMATCH),
            ("设备不支持该检查项目", RejectReasonCategory.EQUIPMENT_MISMATCH),
            ("加装的配件不符合互认标准", RejectReasonCategory.EQUIPMENT_MISMATCH),
        ]
        for text, expected in test_cases:
            assert self.classifier.classify(text) == expected, f"Failed for: {text}"

    def test_specimen_keywords(self):
        """测试标本相关关键词分类"""
        test_cases = [
            ("标本不合格", RejectReasonCategory.SPECIMEN_UNQUALIFIED),
            ("标本污染", RejectReasonCategory.SPECIMEN_UNQUALIFIED),
            ("标本量少无法检测", RejectReasonCategory.SPECIMEN_UNQUALIFIED),
            ("溶血标本", RejectReasonCategory.SPECIMEN_UNQUALIFIED),
            ("凝血标本无法使用", RejectReasonCategory.SPECIMEN_UNQUALIFIED),
            ("样本过期", RejectReasonCategory.SPECIMEN_UNQUALIFIED),
        ]
        for text, expected in test_cases:
            assert self.classifier.classify(text) == expected, f"Failed for: {text}"

    def test_doctor_distrust_keywords(self):
        """测试医师不信任相关关键词分类"""
        test_cases = [
            ("医师不认可外院结果", RejectReasonCategory.DOCTOR_DISTRUST),
            ("医师不信任该检查结果", RejectReasonCategory.DOCTOR_DISTRUST),
            ("患者未做该检查项目", RejectReasonCategory.DOCTOR_DISTRUST),
            ("初诊医师要求重新检查", RejectReasonCategory.DOCTOR_DISTRUST),
            ("结果差异大需重新检查", RejectReasonCategory.DOCTOR_DISTRUST),
            ("医师质疑检查结果", RejectReasonCategory.DOCTOR_DISTRUST),
        ]
        for text, expected in test_cases:
            assert self.classifier.classify(text) == expected, f"Failed for: {text}"

    def test_out_of_scope_keywords(self):
        """测试超出互认范围相关关键词分类"""
        test_cases = [
            ("不在互认目录范围内", RejectReasonCategory.OUT_OF_SCOPE),
            ("该项目不匹配互认范围", RejectReasonCategory.OUT_OF_SCOPE),
            ("检查项目未立项", RejectReasonCategory.OUT_OF_SCOPE),
            ("未纳入互认目录", RejectReasonCategory.OUT_OF_SCOPE),
            ("超出互认范围", RejectReasonCategory.OUT_OF_SCOPE),
            ("自费项目不在互认范围", RejectReasonCategory.OUT_OF_SCOPE),
        ]
        for text, expected in test_cases:
            assert self.classifier.classify(text) == expected, f"Failed for: {text}"

    def test_patient_condition_keywords(self):
        """测试患者病情差异相关关键词分类"""
        test_cases = [
            ("患者病情特殊", RejectReasonCategory.PATIENT_CONDITION),
            ("个体差异太大", RejectReasonCategory.PATIENT_CONDITION),
            ("患者年龄因素", RejectReasonCategory.PATIENT_CONDITION),
            ("合并症影响检查结果", RejectReasonCategory.PATIENT_CONDITION),
            ("患者病情危重", RejectReasonCategory.PATIENT_CONDITION),
            ("患者病程进展变化", RejectReasonCategory.PATIENT_CONDITION),
        ]
        for text, expected in test_cases:
            assert self.classifier.classify(text) == expected, f"Failed for: {text}"

    def test_other_keywords(self):
        """测试其他分类关键词"""
        test_cases = [
            ("其他原因", RejectReasonCategory.OTHER),
            ("原因不明", RejectReasonCategory.OTHER),
            ("无法确定具体原因", RejectReasonCategory.OTHER),
            ("待查", RejectReasonCategory.OTHER),
            ("不明确", RejectReasonCategory.OTHER),
        ]
        for text, expected in test_cases:
            assert self.classifier.classify(text) == expected, f"Failed for: {text}"

    def test_empty_text(self):
        """测试空文本处理"""
        assert self.classifier.classify("") == RejectReasonCategory.OTHER
        assert self.classifier.classify("   ") == RejectReasonCategory.OTHER
        assert self.classifier.classify(None) == RejectReasonCategory.OTHER

    def test_no_matching_keyword(self):
        """测试无匹配关键词时返回 OTHER"""
        test_texts = [
            "这是一个完全随机的文本",
            "没有任何分类关键词",
            "检查结果正常",
        ]
        for text in test_texts:
            assert self.classifier.classify(text) == RejectReasonCategory.OTHER, f"Failed for: {text}"

    def test_mixed_keywords(self):
        """测试多关键词冲突时的优先级"""
        # 同时包含设备和不信任关键词
        text = "设备老旧，医师不信任结果"
        result = self.classifier.classify(text)
        # 应该根据得分返回某一类
        assert result in [RejectReasonCategory.EQUIPMENT_MISMATCH, RejectReasonCategory.DOCTOR_DISTRUST]


class TestClassifyWithConfidence:
    """测试 classify_with_confidence() 方法"""

    def setup_method(self):
        """每个测试方法前初始化分类器"""
        self.classifier = ReasonClassifier()

    def test_confidence_range(self):
        """测试置信度在有效范围内"""
        test_texts = [
            "设备分辨率不符合要求",
            "标本不合格",
            "医师不认可",
            "",
            "随机文本",
        ]
        for text in test_texts:
            _, confidence = self.classifier.classify_with_confidence(text)
            assert 0.0 <= confidence <= 1.0, f"Confidence out of range for: {text}"

    def test_high_confidence_for_strong_keywords(self):
        """测试强关键词应有高置信度"""
        text = "设备分辨率不符合要求且机型老旧"
        _, confidence = self.classifier.classify_with_confidence(text)
        # 多重匹配应该比单个关键词置信度高
        assert confidence >= 0.3

    def test_low_confidence_for_weak_match(self):
        """测试弱匹配应有低置信度"""
        text = "某患者的检查"
        _, confidence = self.classifier.classify_with_confidence(text)
        # 只有弱匹配应该置信度较低
        assert confidence < 0.8

    def test_confidence_for_unclassified(self):
        """测试无法分类时的置信度"""
        text = "这是一段完全无关的文本内容"
        _, confidence = self.classifier.classify_with_confidence(text)
        assert confidence == 0.0

    def test_empty_text_confidence(self):
        """测试空文本的置信度"""
        _, confidence = self.classifier.classify_with_confidence("")
        assert confidence == 0.0
        _, confidence = self.classifier.classify_with_confidence(None)
        assert confidence == 0.0

    def test_confidence_ordering(self):
        """测试多关键词匹配时置信度比较"""
        # 多设备关键词应该比单个关键词置信度高
        single = "设备问题"
        double = "设备分辨率机型不符合要求"
        _, conf1 = self.classifier.classify_with_confidence(single)
        _, conf2 = self.classifier.classify_with_confidence(double)
        # double 的置信度应该 >= single（因为有更多匹配）
        assert conf2 >= conf1


class TestBatchClassify:
    """测试批量分类方法"""

    def setup_method(self):
        """每个测试方法前初始化分类器"""
        self.classifier = ReasonClassifier()

    def test_batch_classify_basic(self):
        """测试批量分类基本功能"""
        texts = [
            "设备分辨率不符合",
            "标本不合格",
            "医师不认可",
        ]
        results = self.classifier.batch_classify(texts)
        assert len(results) == 3
        assert all(isinstance(r, RejectReasonCategory) for r in results)

    def test_batch_classify_with_confidence(self):
        """测试批量分类带置信度"""
        texts = [
            "设备分辨率不符合",
            "标本不合格",
        ]
        results = self.classifier.batch_classify_with_confidence(texts)
        assert len(results) == 2
        for category, confidence in results:
            assert isinstance(category, RejectReasonCategory)
            assert 0.0 <= confidence <= 1.0

    def test_batch_classify_empty(self):
        """测试空列表处理"""
        results = self.classifier.batch_classify([])
        assert results == []
        results = self.classifier.batch_classify_with_confidence([])
        assert results == []


class TestStatistics:
    """测试统计方法"""

    def setup_method(self):
        """每个测试方法前初始化分类器"""
        self.classifier = ReasonClassifier()

    def test_unclassified_rate_basic(self):
        """测试未分类率计算基本功能"""
        texts = ["设备问题", "标本问题", "随机文本"]
        rate = self.classifier.get_unclassified_rate(texts)
        assert 0.0 <= rate <= 1.0

    def test_unclassified_rate_empty(self):
        """测试空列表的未分类率"""
        rate = self.classifier.get_unclassified_rate([])
        assert rate == 0.0

    def test_unclassified_rate_all_unclassified(self):
        """测试全部无法分类时的未分类率"""
        texts = ["随机文本", "完全无关", "没有任何关键词"]
        rate = self.classifier.get_unclassified_rate(texts)
        assert rate == 1.0

    def test_classification_stats_basic(self):
        """测试分类统计基本功能"""
        texts = ["设备问题", "标本问题", "医师不信任", "其他原因"]
        stats = self.classifier.get_classification_stats(texts)
        assert len(stats) == 6  # 6个分类
        for category in RejectReasonCategory:
            assert category in stats
            assert 'count' in stats[category]
            assert 'percentage' in stats[category]

    def test_classification_stats_empty(self):
        """测试空列表的分类统计"""
        stats = self.classifier.get_classification_stats([])
        assert stats == {}

    def test_classification_stats_sum(self):
        """测试分类统计占比总和"""
        texts = ["设备", "标本", "医师", "超出范围", "患者", "其他"] * 10
        stats = self.classifier.get_classification_stats(texts)
        total_percentage = sum(s['percentage'] for s in stats.values())
        # 允许浮点误差
        assert 99.9 <= total_percentage <= 100.1


if __name__ == '__main__':
    pytest.main([__file__, '-v'])