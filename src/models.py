"""
互认记录数据模型与拒绝原因分类
"""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class RejectReasonCategory(Enum):
    """拒绝原因分类枚举"""
    EQUIPMENT_MISMATCH = "设备不符合"  # 设备分辨率、机型等原因
    SPECIMEN_UNQUALIFIED = "标本不合格"  # 标本污染、量少、溶血等
    DOCTOR_DISTRUST = "医师不信任"  # 医师不认可、不信任初诊结果
    OUT_OF_SCOPE = "超出互认范围"  # 项目不在互认目录
    PATIENT_CONDITION = "患者病情差异"  # 患者病情差异
    OTHER = "其他"  # 其他原因


class RectifiableTag(Enum):
    """可整改性标签"""
    RECTIFIABLE = "可整改"  # 可通过培训、设备升级等整改
    NON_RECTIFIABLE = "不可整改"  # 政策因素、患者个体差异等不可控因素


@dataclass
class ApplyRecord:
    """互认申请记录"""
    apply_org: str = ""  # 申请机构
    accept_org: str = ""  # 接诊机构
    item_code: str = ""  # 项目代码
    item_name: str = ""  # 项目名称
    reject_time: str = ""  # 拒绝时间，格式：YYYY-MM-DD HH:MM:SS
    reject_reason_code: str = ""  # 拒绝原因代码
    reject_reason_text: str = ""  # 拒绝原因文本

    def validate(self) -> tuple[bool, list[str]]:
        """
        校验必填字段和时间格式

        Returns:
            (is_valid, error_messages)
        """
        errors = []

        if not self.apply_org:
            errors.append("申请机构不能为空")
        if not self.accept_org:
            errors.append("接诊机构不能为空")
        if not self.item_code:
            errors.append("项目代码不能为空")
        if not self.item_name:
            errors.append("项目名称不能为空")
        if not self.reject_time:
            errors.append("拒绝时间不能为空")

        # 校验时间格式
        if self.reject_time:
            try:
                datetime.strptime(self.reject_time, "%Y-%m-%d %H:%M:%S")
            except ValueError:
                try:
                    datetime.strptime(self.reject_time, "%Y-%m-%d")
                except ValueError:
                    errors.append(f"拒绝时间格式错误：{self.reject_time}，期望格式：YYYY-MM-DD 或 YYYY-MM-DD HH:MM:SS")

        return len(errors) == 0, errors

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "apply_org": self.apply_org,
            "accept_org": self.accept_org,
            "item_code": self.item_code,
            "item_name": self.item_name,
            "reject_time": self.reject_time,
            "reject_reason_code": self.reject_reason_code,
            "reject_reason_text": self.reject_reason_text,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ApplyRecord":
        """从字典创建"""
        return cls(
            apply_org=data.get("apply_org", ""),
            accept_org=data.get("accept_org", ""),
            item_code=data.get("item_code", ""),
            item_name=data.get("item_name", ""),
            reject_time=data.get("reject_time", ""),
            reject_reason_code=data.get("reject_reason_code", ""),
            reject_reason_text=data.get("reject_reason_text", ""),
        )