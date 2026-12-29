"""Meter values of one processed gate block."""

from dataclasses import dataclass

from src.dsp_core import DspBaseConstants
from src.dsp_nodes.gate.enums import GateState
from src.dsp_nodes.gate.gate_constants import GateConstants


@dataclass(frozen=True)
class GateBlockReading:
    """What the gate heard and did; the defaults are a closed gate before its first block."""

    m_open_thresh_db: float
    m_close_thresh_db: float
    m_gain_linear: float
    m_state: GateState = GateState.CLOSED
    m_is_open: bool = False
    m_peak_dbfs: float = DspBaseConstants.SILENCE_DBFS
    m_hold_remaining_samples: int = 0
    m_ambient_floor_dbfs: float = GateConstants.FLOOR_INIT_DBFS
