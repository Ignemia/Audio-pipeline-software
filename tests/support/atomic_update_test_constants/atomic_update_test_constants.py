"""Constants for atomic parameter update and rollback tests."""

from src.dsp_nodes.compressor import CompressorParamKeys
from src.dsp_nodes.gate import GateParamKeys
from src.dsp_nodes.limiter import LimiterParamKeys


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
    HTTP_BAD_REQUEST: int = 400
    HTTP_OK: int = 200
    LIMITER_ID: str = "limiter"
    LIMITER_REJECTED: dict[str, object] = {
        LimiterParamKeys.RELEASE: GOOD_RELEASE_MS,
        LimiterParamKeys.HOLD_MS: BAD_HOLD_MS,
    }
    COMPRESSOR_REJECTED: dict[str, object] = {
        CompressorParamKeys.RATIO: GOOD_RATIO,
        CompressorParamKeys.ATTACK: BAD_ATTACK_MS,
    }
    GATE_REJECTED: dict[str, object] = {
        GateParamKeys.ATTACK: GOOD_GATE_ATTACK_MS,
        GateParamKeys.HOLD: BAD_GATE_HOLD_MS,
    }
