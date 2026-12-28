"""Constants for atomic parameter update and rollback tests."""

from src.dsp_math import CircularDelayLine
from src.dsp_nodes.compressor import (
    CompressorBallisticsSmoother,
    CompressorLevelDetector,
    CompressorParamKeys,
)
from src.dsp_nodes.gate import GateParamKeys
from src.dsp_nodes.limiter import LimiterParamKeys
from src.dsp_output_controls import LimiterGeometryCoordinator, SafetyLimiter


class AtomicUpdateTestConstants:
    """Block geometry, signal levels, and rejected batches shared by the tests."""

    BLOCK: int = 128
    WARMUP_BLOCKS: int = 6
    TAIL_BLOCKS: int = 6
    SEED: int = 12
    NOISE_AMP: float = 0.6
    BAD_HOLD_MS: float = 99.0
    BAD_ATTACK_MS: float = 9999.0
    BAD_GATE_HOLD_MS: float = 99999.0
    GOOD_RELEASE_MS: float = 40.0
    GOOD_RATIO: float = 6.0
    GOOD_GATE_ATTACK_MS: float = 5.0
    BAD_MODE: str = "sideways"
    LIMITER_ID: str = "limiter"
    LIMITER_REJECTED: dict[str, object] = {
        LimiterParamKeys.RELEASE: GOOD_RELEASE_MS,
        LimiterParamKeys.HOLD_MS: BAD_HOLD_MS,
    }
    COMPRESSOR_REJECTED: dict[str, object] = {
        CompressorParamKeys.RATIO: GOOD_RATIO,
        CompressorParamKeys.ATTACK: BAD_ATTACK_MS,
    }
    # (class of a node's part, label of the recorded call, method)
    LIMITER_PARTS: tuple[tuple[type, str, str], ...] = (
        (SafetyLimiter, "limiter.reset", "m_reset"),
        (SafetyLimiter, "limiter.configure", "m_configure"),
        (LimiterGeometryCoordinator, "limiter.windows", "m_reconfigure_windows"),
    )
    COMPRESSOR_PARTS: tuple[tuple[type, str, str], ...] = (
        (CompressorBallisticsSmoother, "ballistics.reset", "m_reset"),
        (CompressorBallisticsSmoother, "ballistics.configure", "m_configure"),
        (CompressorLevelDetector, "detector.reset", "m_reset"),
        (CircularDelayLine, "delay.reset", "m_reset"),
    )
    GATE_REJECTED: dict[str, object] = {
        GateParamKeys.ATTACK: GOOD_GATE_ATTACK_MS,
        GateParamKeys.HOLD: BAD_GATE_HOLD_MS,
    }
