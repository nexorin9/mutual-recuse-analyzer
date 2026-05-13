"""
数据导入模块测试
测试 load_csv、validate_records、batch_import 功能
"""
import pytest
import csv
import os
from datetime import datetime
from pathlib import Path

from src.data_loader import (
    load_csv,
    validate_records,
    batch_import,
    normalize_field_name,
    normalize_org_name,
    clean_reason_text,
    parse_datetime,
    filter_by_time_range,
    merge_records
)
from src.models import ApplyRecord, RejectReasonCategory


# ============ Fixtures ============

@pytest.fixture
def sample_csv_file(tmp_path):
    """创建示例CSV文件用于测试"""
    csv_content = """apply_org,accept_org,item_code,item_name,reject_time,reject_reason_code,reject_reason_text
A医院,某三甲医院,CT001,CT头部平扫,2026-03-15 10:30:00,R01,该设备分辨率不符合互认标准
B医院,某三甲医院,MR001,MRI腰椎平扫,2026-03-15 14:20:00,R02,标本溶血，需重新采集
C诊所,某三甲医院,US001,超声腹部,2026-03-16 09:00:00,R03,医师不认可外院检查结果"""
    csv_file = tmp_path / "sample.csv"
    csv_file.write_text(csv_content, encoding='utf-8')
    return str(csv_file)


@pytest.fixture
def empty_csv_file(tmp_path):
    """创建空CSV文件"""
    csv_file = tmp_path / "empty.csv"
    csv_file.write_text("", encoding='utf-8')
    return str(csv_file)


@pytest.fixture
def csv_with_aliases(tmp_path):
    """创建使用字段别名格式的CSV"""
    csv_content = """申请机构,接收机构,项目代码,项目名称,拒绝时间,原因代码,拒绝原因
A医院,某三甲医院,CT001,CT头部平扫,2026-03-15 10:30:00,R01,该设备分辨率不符合
B医院,某三甲医院,MR001,MRI腰椎平扫,2026-03-15 14:20:00,R02,标本不合格"""
    csv_file = tmp_path / "aliases.csv"
    csv_file.write_text(csv_content, encoding='utf-8')
    return str(csv_file)


@pytest.fixture
def csv_with_missing_fields(tmp_path):
    """创建缺少必填字段的CSV"""
    csv_content = """apply_org,accept_org,item_code,item_name,reject_time,reject_reason_code,reject_reason_text
A医院,,CT001,CT头部平扫,2026-03-15 10:30:00,R01,该设备分辨率不符合互认标准
,某三甲医院,MR001,MRI腰椎平扫,2026-03-15 14:20:00,R02,标本溶血"""
    csv_file = tmp_path / "missing.csv"
    csv_file.write_text(csv_content, encoding='utf-8')
    return str(csv_file)


@pytest.fixture
def valid_records():
    """创建有效的记录列表"""
    return [
        ApplyRecord(
            apply_org="A医院",
            accept_org="某三甲医院",
            item_code="CT001",
            item_name="CT头部平扫",
            reject_time="2026-03-15 10:30:00",
            reject_reason_code="R01",
            reject_reason_text="该设备分辨率不符合互认标准"
        ),
        ApplyRecord(
            apply_org="B医院",
            accept_org="某三甲医院",
            item_code="MR001",
            item_name="MRI腰椎平扫",
            reject_time="2026-03-15 14:20:00",
            reject_reason_code="R02",
            reject_reason_text="标本溶血，需重新采集"
        )
    ]


# ============ 测试函数 ============

class TestNormalizeFieldName:
    """测试字段名标准化"""

    def test_standard_field_names(self):
        """标准字段名保持不变"""
        assert normalize_field_name('apply_org') == 'apply_org'
        assert normalize_field_name('reject_time') == 'reject_time'

    def test_chinese_aliases(self):
        """中文别名正确映射"""
        assert normalize_field_name('申请机构') == 'apply_org'
        assert normalize_field_name('接收机构') == 'accept_org'
        assert normalize_field_name('项目代码') == 'item_code'
        assert normalize_field_name('拒绝原因') == 'reject_reason_text'

    def test_unknown_field_unchanged(self):
        """未知字段名保持原样"""
        assert normalize_field_name('unknown_field') == 'unknown_field'


class TestNormalizeOrgName:
    """测试机构名称标准化"""

    def test_remove_spaces(self):
        """去除多余空格"""
        assert normalize_org_name("A  医院") == "A医院"
        assert normalize_org_name("B 医 院") == "B医院"

    def test_known_aliases(self):
        """已知别名正确映射"""
        assert normalize_org_name('县医院') == '县人民医院'
        assert normalize_org_name('市医院') == '市人民医院'

    def test_unknown_name_unchanged(self):
        """未知名称保持原样"""
        assert normalize_org_name("未知医院") == "未知医院"

    def test_empty_string(self):
        """空字符串处理"""
        assert normalize_org_name("") == ""


class TestCleanReasonText:
    """测试拒绝原因文本清洗"""

    def test_remove_extra_spaces(self):
        """去除多余空格"""
        assert clean_reason_text("设备  不符合  标准") == "设备 不符合 标准"

    def test_strip_whitespace(self):
        """去除首尾空白"""
        assert clean_reason_text("  设备不符合  ") == "设备不符合"

    def test_empty_string(self):
        """空字符串处理"""
        assert clean_reason_text("") == ""


class TestParseDatetime:
    """测试时间解析"""

    def test_standard_format(self):
        """标准格式解析"""
        result = parse_datetime("2026-03-15 10:30:00")
        assert result is not None
        assert result.year == 2026
        assert result.month == 3
        assert result.day == 15

    def test_date_only_format(self):
        """仅日期格式"""
        result = parse_datetime("2026-03-15")
        assert result is not None
        assert result.year == 2026
        assert result.month == 3

    def test_slash_format(self):
        """斜杠分隔格式"""
        result = parse_datetime("2026/03/15 10:30:00")
        assert result is not None

    def test_invalid_format(self):
        """无效格式返回None"""
        assert parse_datetime("invalid") is None
        assert parse_datetime("") is None

    def test_none_input(self):
        """None输入返回None"""
        assert parse_datetime(None) is None


class TestLoadCsv:
    """测试CSV加载"""

    def test_load_normal_csv(self, sample_csv_file):
        """读取正常CSV文件"""
        records = load_csv(sample_csv_file)
        assert len(records) == 3
        assert records[0].apply_org == "A医院"
        assert records[0].item_code == "CT001"

    def test_load_empty_file(self, empty_csv_file):
        """读取空文件返回空列表"""
        records = load_csv(empty_csv_file)
        assert len(records) == 0

    def test_load_csv_with_aliases(self, csv_with_aliases):
        """读取使用别名字段的CSV"""
        records = load_csv(csv_with_aliases)
        assert len(records) == 2
        # 验证别名正确映射
        assert records[0].apply_org == "A医院"

    def test_load_nonexistent_file(self):
        """读取不存在的文件抛出异常"""
        with pytest.raises(FileNotFoundError):
            load_csv("nonexistent.csv")


class TestValidateRecords:
    """测试记录校验"""

    def test_validate_valid_records(self, valid_records):
        """校验有效记录全部通过"""
        valid, errors = validate_records(valid_records)
        assert len(valid) == 2
        assert len(errors) == 0

    def test_validate_records_with_missing_apply_org(self):
        """校验缺少申请机构的记录"""
        records = [
            ApplyRecord(
                apply_org="",
                accept_org="某三甲医院",
                item_code="CT001",
                item_name="CT头部平扫",
                reject_time="2026-03-15 10:30:00",
                reject_reason_code="R01",
                reject_reason_text="设备不符合"
            )
        ]
        valid, errors = validate_records(records)
        assert len(valid) == 0
        assert len(errors) == 1

    def test_validate_records_with_invalid_time(self):
        """校验时间格式错误的记录"""
        records = [
            ApplyRecord(
                apply_org="A医院",
                accept_org="某三甲医院",
                item_code="CT001",
                item_name="CT头部平扫",
                reject_time="invalid-time",
                reject_reason_code="R01",
                reject_reason_text="设备不符合"
            )
        ]
        valid, errors = validate_records(records)
        assert len(valid) == 0
        assert len(errors) == 1


class TestBatchImport:
    """测试批量导入"""

    def test_batch_import_success(self, sample_csv_file):
        """成功导入返回正确统计"""
        report = batch_import(sample_csv_file)
        assert report['total_count'] == 3
        assert report['success_count'] == 3
        assert report['fail_count'] == 0
        assert report['success_rate'] == 100.0

    def test_batch_import_with_failures(self, csv_with_missing_fields):
        """导入失败时返回错误信息"""
        report = batch_import(csv_with_missing_fields)
        assert report['total_count'] == 2
        assert report['fail_count'] == 2
        assert len(report['errors']) == 2

    def test_batch_import_nonexistent_file(self):
        """导入不存在的文件返回错误报告"""
        report = batch_import("nonexistent.csv")
        assert report['total_count'] == 0
        assert report['success_count'] == 0
        assert len(report['errors']) > 0


class TestFilterByTimeRange:
    """测试时间范围筛选"""

    def test_filter_by_start_date(self, valid_records):
        """按开始时间筛选"""
        start = datetime(2026, 3, 15, 12, 0, 0)
        filtered = filter_by_time_range(valid_records, start_date=start)
        assert len(filtered) == 1
        assert filtered[0].apply_org == "B医院"

    def test_filter_by_end_date(self, valid_records):
        """按结束时间筛选"""
        end = datetime(2026, 3, 15, 12, 0, 0)
        filtered = filter_by_time_range(valid_records, end_date=end)
        assert len(filtered) == 1
        assert filtered[0].apply_org == "A医院"

    def test_filter_by_both_dates(self, valid_records):
        """按开始和结束时间筛选"""
        start = datetime(2026, 3, 15, 10, 0, 0)
        end = datetime(2026, 3, 15, 12, 0, 0)
        filtered = filter_by_time_range(valid_records, start_date=start, end_date=end)
        assert len(filtered) == 1

    def test_no_filter(self, valid_records):
        """不设置时间范围时返回全部"""
        filtered = filter_by_time_range(valid_records)
        assert len(filtered) == 2


class TestMergeRecords:
    """测试记录合并"""

    def test_merge_without_duplicates(self, valid_records):
        """合并无重复记录"""
        another_list = [
            ApplyRecord(
                apply_org="C医院",
                accept_org="某三甲医院",
                item_code="US001",
                item_name="超声腹部",
                reject_time="2026-03-17 09:00:00",
                reject_reason_code="R03",
                reject_reason_text="医师不信任"
            )
        ]
        merged = merge_records([valid_records, another_list])
        assert len(merged) == 3

    def test_merge_with_duplicates(self, valid_records):
        """合并时去除重复记录"""
        duplicate = [
            ApplyRecord(
                apply_org="A医院",
                accept_org="某三甲医院",
                item_code="CT001",
                item_name="CT头部平扫",
                reject_time="2026-03-15 10:30:00",
                reject_reason_code="R01",
                reject_reason_text="该设备分辨率不符合互认标准"
            )
        ]
        merged = merge_records([valid_records, duplicate])
        assert len(merged) == 2  # 去除了1条重复