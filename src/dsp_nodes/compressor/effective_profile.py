"""Immutable effective parameter profile resolved for CompressorNode."""

from dataclasses import dataclass


@dataclass(frozen=True)
class EffectiveCompressorProfile:
    """Resolved downward + upward compression parameters for the active operating mode."""

    thresh_db: float
    ratio: float
    knee_db: float
    attack_ms: float
    release_ms: float
    makeup_db: float
    upward_max_db: float
    upward_ratio: float
    upward_thresh_db: float
    upward_floor_db: float
    upward_cutoff_db: float
