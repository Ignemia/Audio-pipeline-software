"""Noise Gate enumerations: phases, calibration outcomes and presets."""

from enum import Enum

from src.dsp_core import TextEnum


class GateState(Enum):
    """Five-state Noise Gate envelope state machine phases."""

    CLOSED = "CLOSED"
    ATTACK = "ATTACK"
    OPEN = "OPEN"
    HOLD = "HOLD"
    RELEASE = "RELEASE"


class CalibrationOutcome(TextEnum):
    """What became of the last room calibration."""

    RUNNING = "RUNNING"
    DONE = "DONE"
    CANCELLED = "CANCELLED"
    SILENT = "SILENT"
    UNSTEADY = "UNSTEADY"


class GatePresetId(TextEnum):
    """Built-in Noise Gate preset identifiers."""

    CLOSE_QUIET = "close_quiet"
    CLOSE_NOISY = "close_noisy"
    CLOSE_CONSTRUCTION = "close_construction"
    FAR_QUIET = "far_quiet"
    FAR_NOISY = "far_noisy"
