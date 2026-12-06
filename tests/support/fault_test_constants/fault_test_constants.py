"""Block geometry and probe identifiers for fault containment tests."""

from src.dsp_core import NodeFaultConstants


class FaultTestConstants:
    """Block geometry and probe identifiers."""

    BLOCK: int = 128
    LIMIT: int = NodeFaultConstants.CONSECUTIVE_FAILURE_LIMIT
    PROBE_ID: str = "comp"
    PROBE_NAME: str = "Probe"
    ERROR_TEXT: str = "boom\nsecond line " + "x" * 400
    LOUD: float = 3.0
    FULL_SCALE: float = 1.0
    PARAM_KEY: str = "trim"
    PARAM_VALUE: float = 1.0
    TONE: float = 0.25
    LIMITER_BLOCKS: int = 3
