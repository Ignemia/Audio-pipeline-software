"""Noise Gate enumerations for 5-state FSM phases and sidechain detector modes."""

from enum import Enum

from src.common import TextEnum


class GateState(Enum):
    """Five-state Noise Gate envelope state machine phases."""

    CLOSED = "CLOSED"
    ATTACK = "ATTACK"
    OPEN = "OPEN"
    HOLD = "HOLD"
    RELEASE = "RELEASE"


class GateDetectMode(TextEnum):
    """Sidechain level detection topology for NoiseGateNode."""

    RMS = "RMS"
    PEAK = "Peak"
