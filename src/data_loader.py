"""
互认记录数据导入模块
支持 CSV 导入、字段标准化、数据校验
"""
import csv
import re
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from pathlib import Path

from .models import ApplyRecord, RejectReasonCategory


# 字段名标准化映射（不同来源的字段名 → 标准字段名）
FIELD_NAME_MAPPING = {
    # 申请机构相关
    '申请机构': 'apply_org',
    '申请医院': 'apply_org',
    '送检机构': 'apply_org',
    '送检单位': 'apply_org',
    '机构名称': 'apply_org',
    'apply_org': 'apply_org',
    # 接收机构相关
    '接收机构': 'accept_org',
    '接收医院': 'accept_org',
    '检验机构': 'accept_org',
    'accept_org': 'accept_org',
    # 项目相关
    '项目代码': 'item_code',
    '检验代码': 'item_code',
    '项目编号': 'item_code',
    'item_code': 'item_code',
    '项目名称': 'item_name',
    '检验项目': 'item_name',
    'item_name': 'item_name',
    # 时间相关
    '拒绝时间': 'reject_time',
    '申请时间': 'reject_time',
    '时间': 'reject_time',
    'reject_time': 'reject_time',
    # 拒绝原因相关
    '原因代码': 'reject_reason_code',
    '拒绝原因代码': 'reject_reason_code',
    'reject_reason_code': 'reject_reason_code',
    '拒绝原因': 'reject_reason_text',
    '拒绝原因文本': 'reject_reason_text',
    '原因描述': 'reject_reason_text',
    'reject_reason_text': 'reject_reason_text',
}

# 机构名称标准化映射
ORG_NAME_NORMALIZATION = {
    '县医院': '县人民医院',
    '人民医院': '县人民医院',
    '市医院': '市人民医院',
    '中医院': '中医院',
    '附属医院': '附属医院',
    '医学院': '医学院',
}


def normalize_field_name(field_name: str) -> str:
    """将原始字段名映射为标准字段名"""
    return FIELD_NAME_MAPPING.get(field_name, field_name)


def normalize_org_name(name: str) -> str:
    """标准化机构名称，去除空格、统一后缀"""
    if not name:
        return ''
    name = name.strip()
    name = re.sub(r'\s+', '', name)
    return ORG_NAME_NORMALIZATION.get(name, name)


def clean_reason_text(text: str) -> str:
    """清洗拒绝原因文本"""
    if not text:
        return ''
    text = text.strip()
    # 移除多余空格
    text = re.sub(r'\s+', ' ', text)
    return text


def parse_datetime(time_str: str) -> Optional[datetime]:
    """解析时间字符串，支持多种格式"""
    if not time_str:
        return None
    time_str = str(time_str).strip()

    formats = [
        '%Y-%m-%d %H:%M:%S',
        '%Y-%m-%d %H:%M',
        '%Y-%m-%d',
        '%Y/%m/%d %H:%M:%S',
        '%Y/%m/%d %H:%M',
        '%Y/%m/%d',
    ]

    for fmt in formats:
        try:
            return datetime.strptime(time_str, fmt)
        except ValueError:
            continue

    return None


def load_csv(file_path: str) -> List[ApplyRecord]:
    """
    读取 CSV 文件并返回 ApplyRecord 列表

    Args:
        file_path: CSV 文件路径

    Returns:
        ApplyRecord 列表
    """
    records = []
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"文件不存在: {file_path}")

    # 检测文件编码
    encoding = detect_encoding(file_path)

    with open(path, 'r', encoding=encoding, newline='', errors='replace') as f:
        # 尝试自动检测分隔符，处理空文件情况
        sample = f.read(1024)
        if not sample.strip():
            # 空文件，返回空列表
            return []

        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=',;\t')
        except csv.Error:
            dialect = csv.excel  # 默认使用逗号分隔

        f.seek(0)

        reader = csv.DictReader(f, dialect=dialect)
        headers = reader.fieldnames

        # 标准化字段名
        standardized_headers = [normalize_field_name(h) if h else h for h in headers]

        for row_idx, row in enumerate(reader, start=2):
            try:
                # 使用标准化字段名获取值
                record_dict = {}
                for old_key, value in row.items():
                    if old_key:
                        new_key = normalize_field_name(old_key)
                        if new_key:
                            record_dict[new_key] = value

                # 处理机构名称
                if 'apply_org' in record_dict:
                    record_dict['apply_org'] = normalize_org_name(record_dict['apply_org'])
                if 'accept_org' in record_dict:
                    record_dict['accept_org'] = normalize_org_name(record_dict['accept_org'])

                # 处理拒绝原因文本
                if 'reject_reason_text' in record_dict:
                    record_dict['reject_reason_text'] = clean_reason_text(record_dict['reject_reason_text'])

                # 解析时间并转为标准字符串格式
                if 'reject_time' in record_dict:
                    parsed_time = parse_datetime(record_dict['reject_time'])
                    if parsed_time:
                        record_dict['reject_time'] = parsed_time.strftime('%Y-%m-%d %H:%M:%S')

                record = ApplyRecord(**record_dict)
                records.append(record)

            except Exception as e:
                # 跳过无效记录，继续处理
                continue

    return records


def detect_encoding(file_path: str) -> str:
    """检测文件编码"""
    encodings = ['utf-8', 'gbk', 'gb2312', 'gb18030', 'utf-16']

    for enc in encodings:
        try:
            with open(file_path, 'r', encoding=enc) as f:
                f.read(1024)
            return enc
        except UnicodeDecodeError:
            continue

    return 'utf-8'


def validate_records(records: List[ApplyRecord]) -> Tuple[List[ApplyRecord], List[Dict]]:
    """
    校验记录列表，返回有效记录和错误信息

    Args:
        records: ApplyRecord 列表

    Returns:
        (有效记录列表, 错误信息列表)
    """
    valid_records = []
    errors = []

    for idx, record in enumerate(records):
        validation_result = record.validate()
        if validation_result[0]:  # 校验通过
            valid_records.append(record)
        else:
            errors.append({
                'record_index': idx,
                'errors': validation_result[1]
            })

    return valid_records, errors


def batch_import(file_path: str) -> Dict:
    """
    批量导入 CSV 文件并返回导入报告

    Args:
        file_path: CSV 文件路径

    Returns:
        导入报告，包含成功数、失败数、错误列表
    """
    try:
        # 加载数据
        records = load_csv(file_path)
        total_count = len(records)

        # 校验数据
        valid_records, errors = validate_records(records)
        success_count = len(valid_records)
        fail_count = len(errors)

        # 生成导入报告
        report = {
            'total_count': total_count,
            'success_count': success_count,
            'fail_count': fail_count,
            'success_rate': round(success_count / total_count * 100, 2) if total_count > 0 else 0,
            'errors': errors,
            'records': valid_records
        }

        return report

    except Exception as e:
        return {
            'total_count': 0,
            'success_count': 0,
            'fail_count': 0,
            'success_rate': 0,
            'errors': [{'general_error': str(e)}],
            'records': []
        }


def filter_by_time_range(
    records: List[ApplyRecord],
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None
) -> List[ApplyRecord]:
    """
    按时间范围筛选记录

    Args:
        records: ApplyRecord 列表
        start_date: 开始时间
        end_date: 结束时间

    Returns:
        筛选后的记录列表
    """
    filtered = records

    if start_date:
        filtered = [
            r for r in filtered
            if r.reject_time and _parse_time_for_compare(r.reject_time, start_date) >= start_date
        ]

    if end_date:
        filtered = [
            r for r in filtered
            if r.reject_time and _parse_time_for_compare(r.reject_time, end_date) <= end_date
        ]

    return filtered


def _parse_time_for_compare(time_val, reference: datetime) -> datetime:
    """将时间值转换为 datetime 进行比较"""
    if isinstance(time_val, datetime):
        return time_val
    if isinstance(time_val, str):
        parsed = parse_datetime(time_val)
        if parsed:
            return parsed
    return reference  # fallback


def merge_records(record_lists: List[List[ApplyRecord]]) -> List[ApplyRecord]:
    """
    合并多个记录列表，自动检测并处理重复记录

    Args:
        record_lists: 多个 ApplyRecord 列表

    Returns:
        合并后的记录列表
    """
    all_records = []
    seen_keys = set()

    for record_list in record_lists:
        for record in record_list:
            # 创建唯一键（基于关键字段）
            time_str = record.reject_time.isoformat() if isinstance(record.reject_time, datetime) else (record.reject_time or '')
            key = (
                record.apply_org,
                record.accept_org,
                record.item_code,
                time_str,
                record.reject_reason_text
            )

            if key not in seen_keys:
                seen_keys.add(key)
                all_records.append(record)

    return all_records