"""
配置管理模块
支持 YAML 配置文件管理，允许用户自定义拒绝原因分类映射和归因规则
"""

import os
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import yaml


class ConfigManager:
    """配置管理器"""

    DEFAULT_CONFIG = {
        "reason_keyword_map": {
            "EQUIPMENT_MISMATCH": {
                "keywords": ["分辨率", "机型", "老旧", "设备", "仪器", "加装", "校准"],
                "weight": 0.85
            },
            "SPECIMEN_UNQUALIFIED": {
                "keywords": ["标本", "不合格", "污染", "量少", "溶血", "凝血", "稀释"],
                "weight": 0.85
            },
            "DOCTOR_DISTRUST": {
                "keywords": ["不认可", "不信任", "未做", "初诊", "外院", "结果差异"],
                "weight": 0.8
            },
            "OUT_OF_SCOPE": {
                "keywords": ["不在互认", "互认范围", "未立项", "未纳入", "目录"],
                "weight": 0.85
            },
            "PATIENT_CONDITION": {
                "keywords": ["病情", "个体差异", "体质", "年龄", "合并症", "并发症"],
                "weight": 0.8
            },
            "OTHER": {
                "keywords": ["其他", "原因不明", "无法确定", "待查"],
                "weight": 0.5
            }
        },
        "attribution_rules": {
            "EQUIPMENT_MISMATCH": "RECTIFIABLE",
            "SPECIMEN_UNQUALIFIED": "RECTIFIABLE",
            "DOCTOR_DISTRUST": "RECTIFIABLE",
            "OUT_OF_SCOPE": "NON_RECTIFIABLE",
            "PATIENT_CONDITION": "NON_RECTIFIABLE",
            "OTHER": "NON_RECTIFIABLE"
        },
        "time_thresholds": {
            "default_range_days": 90,
            "warning_threshold_days": 30
        },
        "output_format": {
            "html_template": "report.html",
            "chart_type": "echarts",
            "language": "zh_CN",
            "anonymize_by_default": False
        }
    }

    def __init__(self, config_path: Optional[str] = None):
        """
        初始化配置管理器

        Args:
            config_path: 配置文件路径，若为 None 则使用默认配置
        """
        self.config_path = config_path
        self._config: Dict[str, Any] = {}
        if config_path and os.path.exists(config_path):
            self._config = self.load_config(config_path)
        else:
            self._config = self.DEFAULT_CONFIG.copy()

    def load_config(self, path: Optional[str] = None) -> Dict[str, Any]:
        """
        从 YAML 文件加载配置

        Args:
            path: 配置文件路径，若为 None 则使用 self.config_path

        Returns:
            配置字典
        """
        load_path = path or self.config_path
        if not load_path:
            raise ValueError("未指定配置文件路径")

        if not os.path.exists(load_path):
            raise FileNotFoundError(f"配置文件不存在: {load_path}")

        with open(load_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        if config is None:
            config = {}

        self._config = config
        return config

    def save_config(self, config: Optional[Dict[str, Any]] = None, path: Optional[str] = None) -> bool:
        """
        保存配置到 YAML 文件

        Args:
            config: 配置字典，若为 None 则使用当前配置
            path: 保存路径，若为 None 则使用 self.config_path

        Returns:
            是否保存成功
        """
        save_config = config or self._config
        save_path = path or self.config_path

        if not save_path:
            raise ValueError("未指定保存路径")

        # 确保目录存在
        os.makedirs(os.path.dirname(save_path), exist_ok=True)

        with open(save_path, 'w', encoding='utf-8') as f:
            yaml.safe_dump(save_config, f, allow_unicode=True, default_flow_style=False, sort_keys=False)

        return True

    def validate_config(self, config: Optional[Dict[str, Any]] = None) -> Tuple[bool, str]:
        """
        校验配置合法性

        Args:
            config: 配置字典，若为 None 则使用当前配置

        Returns:
            (is_valid, error_message) 元组
        """
        validate_config = config or self._config

        if not isinstance(validate_config, dict):
            return False, "配置必须是字典类型"

        # 检查必需的配置节
        required_sections = ["reason_keyword_map", "attribution_rules"]
        for section in required_sections:
            if section not in validate_config:
                return False, f"缺少必需的配置节: {section}"

        # 校验 reason_keyword_map 结构
        reason_map = validate_config.get("reason_keyword_map", {})
        if not isinstance(reason_map, dict):
            return False, "reason_keyword_map 必须是字典类型"

        valid_categories = [
            "EQUIPMENT_MISMATCH", "SPECIMEN_UNQUALIFIED", "DOCTOR_DISTRUST",
            "OUT_OF_SCOPE", "PATIENT_CONDITION", "OTHER"
        ]
        for category, keywords_config in reason_map.items():
            if category not in valid_categories:
                return False, f"无效的分类: {category}，有效值为: {valid_categories}"
            if not isinstance(keywords_config, dict):
                return False, f"分类 {category} 的配置必须是字典类型"
            if "keywords" not in keywords_config:
                return False, f"分类 {category} 缺少 keywords 字段"
            if not isinstance(keywords_config["keywords"], list):
                return False, f"分类 {category} 的 keywords 必须是列表"

        # 校验 attribution_rules 结构
        attribution = validate_config.get("attribution_rules", {})
        if not isinstance(attribution, dict):
            return False, "attribution_rules 必须是字典类型"

        valid_attribution_values = ["RECTIFIABLE", "NON_RECTIFIABLE"]
        for category, value in attribution.items():
            if category not in valid_categories:
                return False, f"归因规则中存在无效分类: {category}"
            if value not in valid_attribution_values:
                return False, f"分类 {category} 的归因值无效: {value}，有效值为: {valid_attribution_values}"

        return True, ""

    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置值

        Args:
            key: 配置键，支持点号分隔的嵌套键（如 "reason_keyword_map.EQUIPMENT_MISMATCH"）
            default: 默认值

        Returns:
            配置值
        """
        keys = key.split(".")
        value = self._config
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        return value

    def set(self, key: str, value: Any) -> None:
        """
        设置配置值

        Args:
            key: 配置键，支持点号分隔的嵌套键
            value: 配置值
        """
        keys = key.split(".")
        config = self._config
        for k in keys[:-1]:
            if k not in config:
                config[k] = {}
            config = config[k]
        config[keys[-1]] = value

    def to_dict(self) -> Dict[str, Any]:
        """返回配置字典的副本"""
        import copy
        return copy.deepcopy(self._config)


def create_default_config(path: str) -> bool:
    """
    在指定路径创建默认配置文件

    Args:
        path: 配置文件路径

    Returns:
        是否创建成功
    """
    manager = ConfigManager()
    return manager.save_config(manager.DEFAULT_CONFIG, path)


if __name__ == "__main__":
    # 测试配置管理器
    import tempfile

    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8') as f:
        temp_path = f.name

    try:
        # 测试创建默认配置
        manager = ConfigManager()
        manager.save_config(path=temp_path)
        print(f"默认配置已保存到: {temp_path}")

        # 测试加载配置
        manager2 = ConfigManager(config_path=temp_path)
        print(f"加载的配置: {manager2.to_dict()}")

        # 测试校验
        is_valid, error = manager2.validate_config()
        print(f"配置校验结果: valid={is_valid}, error={error}")

    finally:
        os.unlink(temp_path)