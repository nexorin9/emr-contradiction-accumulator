"""
Configuration management module
配置管理系统：支持规则可配置、阈值配置
"""
from src.config.config import (
    ConfigManager,
    ThresholdConfig,
    DetectorConfig,
    RuleConfig,
    create_config_manager,
    PRESETS,
    create_config_from_preset,
)

__all__ = [
    'ConfigManager',
    'ThresholdConfig',
    'DetectorConfig',
    'RuleConfig',
    'create_config_manager',
    'PRESETS',
    'create_config_from_preset',
]
