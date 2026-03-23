"""
Core modules for EMR contradiction detection
"""
from src.core.accumulator import create_accumulator, ContradictionAccumulator
from src.core.temporal_detector import create_detector as create_temporal_detector
from src.core.numerical_detector import create_detector as create_numerical_detector
from src.core.logical_detector import create_detector as create_logical_detector
from src.core.path_graph import create_path_analyzer
from src.core.risk_scoring import create_scorer

__all__ = [
    'ContradictionAccumulator',
    'create_accumulator',
    'create_temporal_detector',
    'create_numerical_detector',
    'create_logical_detector',
    'create_path_analyzer',
    'create_scorer',
]
