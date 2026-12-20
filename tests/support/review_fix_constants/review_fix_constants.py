"""Shared values for the M12 code-review fix regression tests (2026-12-13)."""

from typing import ClassVar

from src.dsp_core import NodeIds
from src.dsp_nodes.gate import GateParamKeys


class ReviewFixConstants:
    """Timing, ids and parameter values used by the M12 review-fix tests."""

    BLOCK: int = 128
    BLOCKED_WAIT_S: float = 0.15
    RELEASE_WAIT_S: float = 5.0
    RESET_NODE_IDS: ClassVar[tuple[str, ...]] = (NodeIds.INPUT, NodeIds.AEC, NodeIds.OUTPUT)
    PROBE_ID: str = "comp"
    AUDITION_PROBE_ID: str = "comp (audition)"
    GATE_ID: str = NodeIds.GATE
    GOOD_KEY: str = GateParamKeys.ATTACK
    GOOD_VALUE: float = 7.0
    BAD_KEY: str = GateParamKeys.HOLD
    BAD_VALUE: float = 99999.0
    COUPLED_CASES: tuple[tuple[str, dict[str, object], dict[str, object]], ...] = (
        (NodeIds.GATE, {"closeThresh": -55.0, "thresh": -40.0}, {"hold": 99999.0}),
        (NodeIds.AEC, {"aecStrength": 90.0, "stepSize": 0.1}, {"tailMs": 99999.0}),
    )
    SETTINGS_PATH: str = "/api/settings"
    HTTP_OK: int = 200
    HTTP_BAD_REQUEST: int = 400
    GC_SEED: int = 7
    GC_TRIALS: int = 50
    GC_MAX_N: int = 512
    GC_PAD: int = 4
    GC_LOW_DB: float = -120.0
    GC_HIGH_DB: float = 6.0
    GC_THRESH_DB: float = -24.0
    GC_RATIO: float = 4.0
    GC_KNEE_DB: float = 6.0
    GC_UP_MAX_DB: float = 6.0
    GC_UP_RATIO: float = 2.0
    GC_UP_THRESH_DB: float = -45.0

    LOUD: float = 3.0
    CAP_DB: float = -6.0
    CAP_LINEAR: float = 0.5012
    ATTENUATE_DB: float = -20.0
    ATTENUATED_PEAK: float = 0.31
    BIG_BLOCK: int = 16384
    APPLY_FAIL_KEY: str = GateParamKeys.RELEASE
    APPLY_FAIL_VALUE: float = 90.0
    BOOM: str = "boom"
    AEC_ID: str = NodeIds.AEC
    POLL_S: float = 0.002
