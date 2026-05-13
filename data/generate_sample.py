"""
示例数据生成脚本
生成模拟互认记录，便于用户快速测试和演示
"""

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path


# 机构列表
APPLY_ORGS = ['县人民医院', '市中医院', '市妇幼保健院', '区中心医院', '镇卫生院']
ACCEPT_ORGS = ['市人民医院', '医学院附属医院', '省人民医院']

# 项目列表
ITEMS = [
    ('CT001', 'CT头部平扫'),
    ('CT002', 'CT胸部平扫'),
    ('CT003', 'CT腹部平扫'),
    ('MRI001', 'MRI腰椎平扫'),
    ('MRI002', 'MRI头部平扫'),
    ('US001', '超声腹部'),
    ('US002', '超声甲状腺'),
    ('US003', '超声乳腺'),
    ('XRAY001', 'X光胸部正位'),
    ('LAB001', '血常规'),
    ('LAB002', '生化全套'),
    ('LAB003', '凝血功能'),
]

# 拒绝原因文本（按分类）
REJECT_REASONS = {
    'EQUIPMENT_MISMATCH': [
        '设备分辨率不符合互认标准',
        'CT机型老旧，不支持互认',
        '设备参数不一致，无法比对',
        '仪器校准过期',
        '设备品牌型号不匹配',
        '加装设备不在互认目录',
        '设备不支持DICOM标准',
    ],
    'SPECIMEN_UNQUALIFIED': [
        '标本溶血，影响结果准确性',
        '标本污染，需重新采集',
        '标本量少，无法完成检测',
        '标本保存不当，失效',
        '凝血标本，不合格',
        '标本采集时间超时',
        '送检样本过期',
    ],
    'DOCTOR_DISTRUST': [
        '医师不认可外院CT结果',
        '初诊结果与本院不符，需重新检查',
        '患者在外院做的MRI不信任',
        '结果差异较大，需要复查',
        '外院检查项目不全',
        '医师质疑检查质量',
        '需要本院复查确认',
    ],
    'OUT_OF_SCOPE': [
        '该项目不在互认目录范围',
        '检查项目未纳入医保互认',
        '互认范围不包括急诊项目',
        '特殊检查项目超出范围',
        '此项目属于自费项目',
        '未立项的检查项目',
        '超出互认时效',
    ],
    'PATIENT_CONDITION': [
        '患者病情存在个体差异',
        '患者年龄特殊，需重新评估',
        '合并症较多，不宜互认',
        '患者病情进展变化',
        '危重患者需密切监测',
        '患者体质特殊',
        '并发症导致无法互认',
    ],
    'OTHER': [
        '其他原因不明',
        '拒绝说明不明确',
        '无法确定具体原因',
        '待进一步核实',
        '患者主动要求',
    ],
}

# 各类原因的大致分布（百分比）
CATEGORY_DISTRIBUTION = {
    'EQUIPMENT_MISMATCH': 0.20,
    'SPECIMEN_UNQUALIFIED': 0.22,
    'DOCTOR_DISTRUST': 0.18,
    'OUT_OF_SCOPE': 0.20,
    'PATIENT_CONDITION': 0.12,
    'OTHER': 0.08,
}


def generate_records(count: int = 40) -> list:
    """生成模拟互认记录"""
    records = []

    # 计算每个分类的数量
    category_counts = {}
    remaining = count
    for cat, pct in list(CATEGORY_DISTRIBUTION.items())[:-1]:
        cat_count = int(count * pct)
        category_counts[cat] = cat_count
        remaining -= cat_count
    category_counts['OTHER'] = remaining

    # 生成记录
    for category, cat_count in category_counts.items():
        reasons = REJECT_REASONS[category]

        for _ in range(cat_count):
            item_code, item_name = random.choice(ITEMS)

            # 生成时间（近3个月分布）
            days_ago = random.randint(0, 90)
            reject_time = datetime.now() - timedelta(days=days_ago)
            time_str = reject_time.strftime('%Y-%m-%d %H:%M:%S')

            # 随机选择原因文本
            reject_reason_text = random.choice(reasons)
            reject_reason_code = f'R{category[:3]}{random.randint(100, 999)}'

            record = {
                '申请机构': random.choice(APPLY_ORGS),
                '接收机构': random.choice(ACCEPT_ORGS),
                '项目代码': item_code,
                '项目名称': item_name,
                '拒绝时间': time_str,
                '拒绝原因代码': reject_reason_code,
                '拒绝原因文本': reject_reason_text,
            }
            records.append(record)

    # 打乱顺序
    random.shuffle(records)
    return records


def save_to_csv(records: list, output_path: str):
    """保存记录到CSV文件"""
    if not records:
        return

    fieldnames = list(records[0].keys())

    with open(output_path, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)


def main():
    """主函数"""
    # 生成目录
    script_dir = Path(__file__).parent
    output_path = script_dir / 'sample_records.csv'

    print(f"正在生成示例数据...")

    # 生成记录
    records = generate_records(40)

    # 保存
    save_to_csv(records, str(output_path))

    print(f"已生成 {len(records)} 条模拟记录")
    print(f"保存到: {output_path}")

    # 打印统计
    print("\n数据分布统计:")
    category_counts = {}
    for record in records:
        for cat, reasons in REJECT_REASONS.items():
            if record['拒绝原因文本'] in reasons:
                category_counts[cat] = category_counts.get(cat, 0) + 1
                break

    for cat, count in sorted(category_counts.items(), key=lambda x: -x[1]):
        pct = count / len(records) * 100
        print(f"  {cat}: {count} 条 ({pct:.1f}%)")


if __name__ == '__main__':
    main()