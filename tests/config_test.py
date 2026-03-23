"""
Tests for configuration management module
配置管理模块单元测试
"""
import os
import pytest
import tempfile
from pathlib import Path

from src.config import (
    ConfigManager,
    ThresholdConfig,
    DetectorConfig,
    RuleConfig,
    create_config_manager,
    PRESETS,
    create_config_from_preset,
)


class TestThresholdConfig:
    """Test ThresholdConfig class"""

    def test_default_values(self):
        """Test default threshold values"""
        config = ThresholdConfig()
        assert config.time_span_threshold_days == 2
        assert config.early_normal_temp_threshold == 37.5
        assert config.bp_high_threshold == 140.0
        assert config.bp_critical_threshold == 180.0
        assert config.temp_fever_threshold == 38.0
        assert config.hr_tachycardia_threshold == 100.0

    def test_custom_values(self):
        """Test custom threshold values"""
        config = ThresholdConfig(
            time_span_threshold_days=3,
            bp_high_threshold=130.0,
            temp_fever_threshold=37.5
        )
        assert config.time_span_threshold_days == 3
        assert config.bp_high_threshold == 130.0
        assert config.temp_fever_threshold == 37.5

    def test_to_dict(self):
        """Test to_dict conversion"""
        config = ThresholdConfig(time_span_threshold_days=5)
        data = config.to_dict()
        assert data['time_span_threshold_days'] == 5
        assert isinstance(data, dict)

    def test_from_dict(self):
        """Test from_dict creation"""
        data = {
            'time_span_threshold_days': 4,
            'early_normal_temp_threshold': 37.8,
            'bp_high_threshold': 145.0,
        }
        config = ThresholdConfig.from_dict(data)
        assert config.time_span_threshold_days == 4
        assert config.early_normal_temp_threshold == 37.8
        assert config.bp_high_threshold == 145.0


class TestDetectorConfig:
    """Test DetectorConfig class"""

    def test_default_values(self):
        """Test default detector settings"""
        config = DetectorConfig()
        assert config.enable_temporal_detector is True
        assert config.enable_numerical_detector is True
        assert config.enable_logical_detector is True

    def test_custom_settings(self):
        """Test custom detector settings"""
        config = DetectorConfig(
            enable_temporal_detector=False,
            enable_numerical_detector=True,
            enable_logical_detector=False
        )
        assert config.enable_temporal_detector is False
        assert config.enable_numerical_detector is True
        assert config.enable_logical_detector is False

    def test_to_dict(self):
        """Test to_dict conversion"""
        config = DetectorConfig(enable_temporal_detector=False)
        data = config.to_dict()
        assert data['enable_temporal_detector'] is False
        assert isinstance(data, dict)

    def test_from_dict(self):
        """Test from_dict creation"""
        data = {
            'enable_temporal_detector': False,
            'enable_numerical_detector': True,
            'enable_logical_detector': True,
        }
        config = DetectorConfig.from_dict(data)
        assert config.enable_temporal_detector is False


class TestRuleConfig:
    """Test RuleConfig class"""

    def test_default_base_scores(self):
        """Test default base scores"""
        config = RuleConfig()
        assert config.base_scores['TEMPORAL'] == 3.0
        assert config.base_scores['NUMERICAL'] == 4.0
        assert config.base_scores['LOGICAL'] == 5.0

    def test_custom_base_scores(self):
        """Test custom base scores"""
        config = RuleConfig(base_scores={
            'TEMPORAL': 5.0,
            'NUMERICAL': 6.0,
            'LOGICAL': 7.0,
        })
        assert config.base_scores['TEMPORAL'] == 5.0
        assert config.base_scores['NUMERICAL'] == 6.0

    def test_default_severity_weights(self):
        """Test default severity weights"""
        config = RuleConfig()
        assert config.severity_weights[1] == 0.5
        assert config.severity_weights[3] == 1.0
        assert config.severity_weights[5] == 1.5

    def test_to_dict(self):
        """Test to_dict conversion"""
        config = RuleConfig()
        data = config.to_dict()
        assert 'base_scores' in data
        assert 'severity_weights' in data
        assert isinstance(data, dict)


class TestConfigManager:
    """Test ConfigManager class"""

    def test_default_manager(self):
        """Test default configuration manager"""
        manager = ConfigManager()
        assert manager.threshold.time_span_threshold_days == 2
        assert manager.detector.enable_temporal_detector is True
        assert manager.rule.base_scores['TEMPORAL'] == 3.0

    def test_load_yaml_config(self):
        """Test loading YAML configuration file"""
        yaml_content = """
threshold:
  time_span_threshold_days: 5
  bp_high_threshold: 130.0

detector:
  enable_temporal_detector: false

rule:
  base_scores:
    TEMPORAL: 4.0
"""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            config_path = f.name

        try:
            manager = ConfigManager(config_path)
            assert manager.threshold.time_span_threshold_days == 5
            assert manager.threshold.bp_high_threshold == 130.0
            assert manager.detector.enable_temporal_detector is False
            assert manager.rule.base_scores['TEMPORAL'] == 4.0
        finally:
            os.unlink(config_path)

    def test_load_json_config(self):
        """Test loading JSON configuration file"""
        json_content = """
{
  "threshold": {
    "time_span_threshold_days": 3,
    "bp_high_threshold": 135.0
  },
  "detector": {
    "enable_numerical_detector": false
  }
}
"""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            f.write(json_content)
            config_path = f.name

        try:
            manager = ConfigManager(config_path)
            assert manager.threshold.time_span_threshold_days == 3
            assert manager.threshold.bp_high_threshold == 135.0
            assert manager.detector.enable_numerical_detector is False
        finally:
            os.unlink(config_path)

    def test_environment_variable_override(self):
        """Test environment variable override"""
        # Set temporary environment variables
        os.environ['CONTRADICTOR_TIME_THRESHOLD_DAYS'] = '7'
        os.environ['CONTRADICTOR_BP_HIGH_THRESHOLD'] = '150.0'

        try:
            manager = ConfigManager()
            assert manager.threshold.time_span_threshold_days == 7
            assert manager.threshold.bp_high_threshold == 150.0
        finally:
            del os.environ['CONTRADICTOR_TIME_THRESHOLD_DAYS']
            del os.environ['CONTRADICTOR_BP_HIGH_THRESHOLD']

    def test_is_detector_enabled(self):
        """Test is_detector_enabled method"""
        manager = ConfigManager()
        assert manager.is_detector_enabled('temporal') is True
        assert manager.is_detector_enabled('numerical') is True
        assert manager.is_detector_enabled('logical') is True

    def test_is_detector_enabled_disabled(self):
        """Test is_detector_enabled for disabled detectors"""
        manager = ConfigManager()
        manager._detector.enable_temporal_detector = False
        assert manager.is_detector_enabled('temporal') is False

    def test_get_base_score(self):
        """Test get_base_score method"""
        manager = ConfigManager()
        assert manager.get_base_score('TEMPORAL') == 3.0
        assert manager.get_base_score('NUMERICAL') == 4.0

    def test_get_severity_weight(self):
        """Test get_severity_weight method"""
        manager = ConfigManager()
        assert manager.get_severity_weight(1) == 0.5
        assert manager.get_severity_weight(3) == 1.0
        assert manager.get_severity_weight(5) == 1.5
        assert manager.get_severity_weight(99) == 1.0  # default

    def test_get_risk_thresholds(self):
        """Test get_risk_thresholds method"""
        manager = ConfigManager()
        thresholds = manager.get_risk_thresholds()
        assert thresholds['low'] == 3.0
        assert thresholds['medium'] == 5.0
        assert thresholds['high'] == 7.0

    def test_to_dict(self):
        """Test to_dict export"""
        manager = ConfigManager()
        config_dict = manager.to_dict()
        assert 'threshold' in config_dict
        assert 'detector' in config_dict
        assert 'rule' in config_dict
        assert 'metadata' in config_dict
        assert isinstance(config_dict, dict)

    def test_validate_no_errors(self):
        """Test validate with valid configuration"""
        manager = ConfigManager()
        errors = manager.validate()
        assert len(errors) == 0

    def test_validate_empty_detector(self):
        """Test validate with all detectors disabled"""
        manager = ConfigManager()
        manager._detector.enable_temporal_detector = False
        manager._detector.enable_numerical_detector = False
        manager._detector.enable_logical_detector = False
        errors = manager.validate()
        assert len(errors) > 0
        assert any("At least one detector must be enabled" in e for e in errors)

    def test_save_config(self):
        """Test save configuration to file"""
        manager = ConfigManager()
        manager._threshold.time_span_threshold_days = 99

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, 'output_config.yaml')
            manager.save_config(output_path)

            # Verify file exists and can be loaded
            assert os.path.exists(output_path)
            manager2 = ConfigManager(output_path)
            assert manager2.threshold.time_span_threshold_days == 99

    def test_create_config_manager_helper(self):
        """Test create_config_manager helper function"""
        manager = create_config_manager()
        assert isinstance(manager, ConfigManager)


class TestConfigPresets:
    """Test configuration presets"""

    def test_strict_preset(self):
        """Test strict preset configuration"""
        manager = create_config_from_preset('strict')
        assert manager.threshold.time_span_threshold_days == 1
        assert manager.threshold.bp_high_threshold == 130.0
        assert manager.rule.base_scores['TEMPORAL'] == 4.0

    def test_balanced_preset(self):
        """Test balanced preset configuration"""
        manager = create_config_from_preset('balanced')
        assert manager.threshold.time_span_threshold_days == 2
        assert manager.threshold.bp_high_threshold == 140.0
        assert manager.rule.base_scores['TEMPORAL'] == 3.0

    def test_relaxed_preset(self):
        """Test relaxed preset configuration"""
        manager = create_config_from_preset('relaxed')
        assert manager.threshold.time_span_threshold_days == 3
        assert manager.threshold.bp_high_threshold == 150.0
        assert manager.rule.base_scores['TEMPORAL'] == 2.0

    def test_invalid_preset(self):
        """Test invalid preset name"""
        with pytest.raises(ValueError):
            create_config_from_preset('invalid_preset')


class TestIntegration:
    """Integration tests"""

    def test_full_workflow(self):
        """Test complete configuration workflow"""
        yaml_content = """
threshold:
  time_span_threshold_days: 4
  bp_high_threshold: 145.0

detector:
  enable_temporal_detector: true
  enable_numerical_detector: false
  enable_logical_detector: true

rule:
  base_scores:
    TEMPORAL: 3.5
    NUMERICAL: 4.5
    LOGICAL: 5.5
"""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            config_path = f.name

        try:
            # Load configuration
            manager = ConfigManager(config_path)

            # Verify loaded values
            assert manager.threshold.time_span_threshold_days == 4
            assert manager.threshold.bp_high_threshold == 145.0
            assert manager.detector.enable_temporal_detector is True
            assert manager.detector.enable_numerical_detector is False
            assert manager.rule.base_scores['TEMPORAL'] == 3.5
            assert manager.rule.base_scores['NUMERICAL'] == 4.5

            # Verify validation passes
            errors = manager.validate()
            assert len(errors) == 0

            # Verify export/import round-trip
            config_dict = manager.to_dict()
            manager2 = ConfigManager()
            manager2._apply_config(config_dict)
            assert manager2.threshold.time_span_threshold_days == 4

        finally:
            os.unlink(config_path)
