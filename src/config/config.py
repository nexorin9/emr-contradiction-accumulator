"""
Configuration management core module
配置管理核心：实现配置加载、管理、热更新等功能
"""
import os
import json
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field, asdict
from datetime import datetime
import yaml

from src.utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class ThresholdConfig:
    """Threshold configuration dataclass"""
    # 时间矛盾检测阈值
    time_span_threshold_days: int = 2  # 时间跨度阈值（天）
    early_normal_temp_threshold: float = 37.5  # 早期正常体温阈值

    # 数值矛盾检测阈值
    bp_high_threshold: float = 140.0  # 高血压阈值（收缩压）
    bp_critical_threshold: float = 180.0  # 高血压危象阈值
    temp_fever_threshold: float = 38.0  # 发热阈值
    hr_tachycardia_threshold: float = 100.0  # 心动过速阈值

    # 风险评分阈值
    risk_low_threshold: float = 3.0  # 低风险阈值
    risk_medium_threshold: float = 5.0  # 中风险阈值
    risk_high_threshold: float = 7.0  # 高风险阈值

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ThresholdConfig':
        """从字典创建实例"""
        return cls(**data)


@dataclass
class DetectorConfig:
    """Detector configuration dataclass"""
    # 各检测器启用状态
    enable_temporal_detector: bool = True
    enable_numerical_detector: bool = True
    enable_logical_detector: bool = True

    # 检测器参数
    temporal_detector_params: Dict[str, Any] = field(default_factory=dict)
    numerical_detector_params: Dict[str, Any] = field(default_factory=dict)
    logical_detector_params: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'enable_temporal_detector': self.enable_temporal_detector,
            'enable_numerical_detector': self.enable_numerical_detector,
            'enable_logical_detector': self.enable_logical_detector,
            'temporal_detector_params': self.temporal_detector_params,
            'numerical_detector_params': self.numerical_detector_params,
            'logical_detector_params': self.logical_detector_params,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'DetectorConfig':
        """从字典创建实例"""
        return cls(**data)


@dataclass
class RuleConfig:
    """Rule configuration dataclass"""
    # 基础评分规则
    base_scores: Dict[str, float] = field(default_factory=lambda: {
        'TEMPORAL': 3.0,
        'NUMERICAL': 4.0,
        'LOGICAL': 5.0,
        'SEMANTIC': 4.5,
    })

    # 严重程度权重
    severity_weights: Dict[int, float] = field(default_factory=lambda: {
        1: 0.5,
        2: 0.7,
        3: 1.0,
        4: 1.3,
        5: 1.5,
    })

    # 风险评分参数
    path_length_weight: float = 0.3
    path_length_max_score: float = 3.0
    impact_weight: float = 0.5
    impact_max_score: float = 3.0
    count_factor_max: float = 1.0

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'base_scores': self.base_scores,
            'severity_weights': self.severity_weights,
            'path_length_weight': self.path_length_weight,
            'path_length_max_score': self.path_length_max_score,
            'impact_weight': self.impact_weight,
            'impact_max_score': self.impact_max_score,
            'count_factor_max': self.count_factor_max,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'RuleConfig':
        """从字典创建实例"""
        return cls(**data)


class ConfigManager:
    """
    Configuration Manager for EMR Contradiction Accumulator

    功能：
    - 加载配置文件（YAML/JSON）
    - 管理配置项（阈值、检测器、规则）
    - 支持环境变量覆盖
    - 提供配置验证
    - 支持配置热更新（后续扩展）
    """

    # 默认配置
    DEFAULTS = {
        'threshold': {
            'time_span_threshold_days': 2,
            'early_normal_temp_threshold': 37.5,
            'bp_high_threshold': 140.0,
            'bp_critical_threshold': 180.0,
            'temp_fever_threshold': 38.0,
            'hr_tachycardia_threshold': 100.0,
            'risk_low_threshold': 3.0,
            'risk_medium_threshold': 5.0,
            'risk_high_threshold': 7.0,
        },
        'detector': {
            'enable_temporal_detector': True,
            'enable_numerical_detector': True,
            'enable_logical_detector': True,
        },
        'rule': {
            'base_scores': {
                'TEMPORAL': 3.0,
                'NUMERICAL': 4.0,
                'LOGICAL': 5.0,
                'SEMANTIC': 4.5,
            },
            'severity_weights': {
                1: 0.5,
                2: 0.7,
                3: 1.0,
                4: 1.3,
                5: 1.5,
            },
        },
    }

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize ConfigManager

        Args:
            config_path: 配置文件路径（可选）
        """
        self._threshold = ThresholdConfig()
        self._detector = DetectorConfig()
        self._rule = RuleConfig()
        self._metadata = {
            'created_at': datetime.now().isoformat(),
            'updated_at': datetime.now().isoformat(),
            'config_source': 'default',
        }
        self._env_overrides = {}

        # Load from file if specified
        if config_path:
            self.load_config(config_path)

        # Apply environment variable overrides
        self._apply_env_overrides()

    def _apply_env_overrides(self):
        """从环境变量应用覆盖"""
        # 时间阈值
        env_time = os.getenv('CONTRADICTOR_TIME_THRESHOLD_DAYS')
        if env_time:
            try:
                self._threshold.time_span_threshold_days = int(env_time)
                self._env_overrides['time_span_threshold_days'] = env_time
            except ValueError:
                logger.warning(f"Invalid env value for TIME_THRESHOLD_DAYS: {env_time}")

        # BP阈值
        env_bp_high = os.getenv('CONTRADICTOR_BP_HIGH_THRESHOLD')
        if env_bp_high:
            try:
                self._threshold.bp_high_threshold = float(env_bp_high)
                self._env_overrides['bp_high_threshold'] = env_bp_high
            except ValueError:
                logger.warning(f"Invalid env value for BP_HIGH_THRESHOLD: {env_bp_high}")

        # 温度阈值
        env_temp = os.getenv('CONTRADICTOR_TEMP_THRESHOLD')
        if env_temp:
            try:
                self._threshold.temp_fever_threshold = float(env_temp)
                self._env_overrides['temp_fever_threshold'] = env_temp
            except ValueError:
                logger.warning(f"Invalid env value for TEMP_THRESHOLD: {env_temp}")

        # 检测器开关
        env_temp_det = os.getenv('CONTRADICTOR_DISABLE_TEMPORAL_DETECTOR')
        if env_temp_det and env_temp_det.lower() in ('1', 'true', 'yes'):
            self._detector.enable_temporal_detector = False
            self._env_overrides['enable_temporal_detector'] = 'false'

        env_num_det = os.getenv('CONTRADICTOR_DISABLE_NUMERICAL_DETECTOR')
        if env_num_det and env_num_det.lower() in ('1', 'true', 'yes'):
            self._detector.enable_numerical_detector = False
            self._env_overrides['enable_numerical_detector'] = 'false'

        env_log_det = os.getenv('CONTRADICTOR_DISABLE_LOGICAL_DETECTOR')
        if env_log_det and env_log_det.lower() in ('1', 'true', 'yes'):
            self._detector.enable_logical_detector = False
            self._env_overrides['enable_logical_detector'] = 'false'

    def load_config(self, config_path: str) -> bool:
        """
        Load configuration from file

        Args:
            config_path: 配置文件路径（YAML/JSON）

        Returns:
            True if successful, False otherwise
        """
        if not os.path.exists(config_path):
            logger.error(f"Config file not found: {config_path}")
            return False

        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                # Determine file type by extension
                if config_path.endswith('.yaml') or config_path.endswith('.yml'):
                    config = yaml.safe_load(f) or {}
                elif config_path.endswith('.json'):
                    config = json.load(f)
                else:
                    # Try YAML first, then JSON
                    f.seek(0)
                    try:
                        config = yaml.safe_load(f) or {}
                    except:
                        f.seek(0)
                        config = json.load(f)

            # Apply configuration
            self._apply_config(config)
            self._metadata['config_source'] = config_path
            self._metadata['updated_at'] = datetime.now().isoformat()

            logger.info(f"Loaded configuration from: {config_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to load config from {config_path}: {e}")
            return False

    def _apply_config(self, config: Dict[str, Any]):
        """Apply configuration dictionary"""
        # Apply threshold config
        if 'threshold' in config:
            try:
                self._threshold = ThresholdConfig.from_dict(config['threshold'])
            except Exception as e:
                logger.warning(f"Failed to apply threshold config: {e}")

        # Apply detector config
        if 'detector' in config:
            try:
                self._detector = DetectorConfig.from_dict(config['detector'])
            except Exception as e:
                logger.warning(f"Failed to apply detector config: {e}")

        # Apply rule config
        if 'rule' in config:
            try:
                self._rule = RuleConfig.from_dict(config['rule'])
            except Exception as e:
                logger.warning(f"Failed to apply rule config: {e}")

    def validate(self) -> List[str]:
        """
        Validate configuration

        Returns:
            List of validation errors (empty if valid)
        """
        errors = []

        # Validate threshold ranges
        if self._threshold.time_span_threshold_days < 1:
            errors.append("time_span_threshold_days must be >= 1")

        if self._threshold.early_normal_temp_threshold < 36.0 or self._threshold.early_normal_temp_threshold > 38.0:
            errors.append("early_normal_temp_threshold must be between 36.0 and 38.0")

        if self._threshold.bp_high_threshold < 120.0 or self._threshold.bp_high_threshold > 160.0:
            errors.append("bp_high_threshold must be between 120.0 and 160.0")

        # Validate detector settings
        if not (self._detector.enable_temporal_detector or
                self._detector.enable_numerical_detector or
                self._detector.enable_logical_detector):
            errors.append("At least one detector must be enabled")

        # Validate rule scores
        for score in self._rule.base_scores.values():
            if score < 0 or score > 10:
                errors.append(f"Base score must be between 0 and 10: {score}")
                break

        return errors

    # Getters
    @property
    def threshold(self) -> ThresholdConfig:
        """Get threshold configuration"""
        return self._threshold

    @property
    def detector(self) -> DetectorConfig:
        """Get detector configuration"""
        return self._detector

    @property
    def rule(self) -> RuleConfig:
        """Get rule configuration"""
        return self._rule

    @property
    def metadata(self) -> Dict[str, Any]:
        """Get configuration metadata"""
        return self._metadata.copy()

    # Convenience methods
    def is_detector_enabled(self, detector_name: str) -> bool:
        """
        Check if a detector is enabled

        Args:
            detector_name: 'temporal', 'numerical', or 'logical'

        Returns:
            True if enabled
        """
        if detector_name == 'temporal':
            return self._detector.enable_temporal_detector
        elif detector_name == 'numerical':
            return self._detector.enable_numerical_detector
        elif detector_name == 'logical':
            return self._detector.enable_logical_detector
        return False

    def get_base_score(self, contradiction_type: str) -> float:
        """
        Get base score for contradiction type

        Args:
            contradiction_type: 'TEMPORAL', 'NUMERICAL', etc.

        Returns:
            Base score
        """
        return self._rule.base_scores.get(contradiction_type, 3.0)

    def get_severity_weight(self, severity: int) -> float:
        """
        Get severity weight

        Args:
            severity: 1-5

        Returns:
            Weight
        """
        return self._rule.severity_weights.get(severity, 1.0)

    def get_risk_thresholds(self) -> Dict[str, float]:
        """
        Get risk level thresholds

        Returns:
            Dict with 'low', 'medium', 'high' thresholds
        """
        return {
            'low': self._threshold.risk_low_threshold,
            'medium': self._threshold.risk_medium_threshold,
            'high': self._threshold.risk_high_threshold,
        }

    # Export methods
    def to_dict(self) -> Dict[str, Any]:
        """Export configuration as dictionary"""
        return {
            'threshold': self._threshold.to_dict(),
            'detector': self._detector.to_dict(),
            'rule': self._rule.to_dict(),
            'metadata': self._metadata,
            'env_overrides': self._env_overrides.copy(),
        }

    def to_yaml(self) -> str:
        """Export configuration as YAML string"""
        return yaml.dump(self.to_dict(), allow_unicode=True, default_flow_style=False)

    def save_config(self, output_path: str):
        """
        Save current configuration to file

        Args:
            output_path: Output file path (YAML format)
        """
        # Ensure directory exists
        os.makedirs(os.path.dirname(output_path) or '.', exist_ok=True)

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(self.to_yaml())

        logger.info(f"Saved configuration to: {output_path}")


def create_config_manager(config_path: Optional[str] = None) -> ConfigManager:
    """
    Create a ConfigManager instance

    Args:
        config_path: Optional path to configuration file

    Returns:
        ConfigManager instance
    """
    return ConfigManager(config_path)


# Predefined configuration presets
PRESETS = {
    'strict': {
        'threshold': {
            'time_span_threshold_days': 1,
            'early_normal_temp_threshold': 37.3,
            'bp_high_threshold': 130.0,
            'temp_fever_threshold': 37.5,
        },
        'detector': {
            'enable_temporal_detector': True,
            'enable_numerical_detector': True,
            'enable_logical_detector': True,
        },
        'rule': {
            'base_scores': {
                'TEMPORAL': 4.0,
                'NUMERICAL': 4.5,
                'LOGICAL': 5.5,
            },
        },
    },
    'balanced': {
        'threshold': {
            'time_span_threshold_days': 2,
            'early_normal_temp_threshold': 37.5,
            'bp_high_threshold': 140.0,
            'temp_fever_threshold': 38.0,
        },
        'detector': {
            'enable_temporal_detector': True,
            'enable_numerical_detector': True,
            'enable_logical_detector': True,
        },
        'rule': {
            'base_scores': {
                'TEMPORAL': 3.0,
                'NUMERICAL': 4.0,
                'LOGICAL': 5.0,
            },
        },
    },
    'relaxed': {
        'threshold': {
            'time_span_threshold_days': 3,
            'early_normal_temp_threshold': 37.8,
            'bp_high_threshold': 150.0,
            'temp_fever_threshold': 38.5,
        },
        'detector': {
            'enable_temporal_detector': True,
            'enable_numerical_detector': True,
            'enable_logical_detector': True,
        },
        'rule': {
            'base_scores': {
                'TEMPORAL': 2.0,
                'NUMERICAL': 3.0,
                'LOGICAL': 4.0,
            },
        },
    },
}


def create_config_from_preset(preset_name: str) -> ConfigManager:
    """
    Create a ConfigManager from a predefined preset

    Args:
        preset_name: 'strict', 'balanced', or 'relaxed'

    Returns:
        ConfigManager instance with preset configuration
    """
    if preset_name not in PRESETS:
        raise ValueError(f"Unknown preset: {preset_name}. Available: {list(PRESETS.keys())}")

    manager = ConfigManager()
    manager._apply_config(PRESETS[preset_name])
    manager._metadata['config_source'] = f'preset:{preset_name}'
    manager._metadata['updated_at'] = datetime.now().isoformat()

    return manager
