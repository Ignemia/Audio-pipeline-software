"""Per-node valid/invalid parameter pairs for the batch atomicity contract (plan 12-003)."""

from typing import ClassVar

from src.dsp_core import NodeIds
from src.dsp_nodes.aec import AecParamKeys
from src.dsp_nodes.compressor import CompressorParamKeys
from src.dsp_nodes.denoise import DenoiseParamKeys
from src.dsp_nodes.eq import EqParamKeys
from src.dsp_nodes.formant_vad import FormantVadParamKeys
from src.dsp_nodes.gate import GateParamKeys
from src.dsp_nodes.highpass import HpfParamKeys
from src.dsp_nodes.io_common import IoNodeParamKeys
from src.dsp_nodes.limiter import LimiterParamKeys
from src.dsp_nodes.speech_gate import SpeechGateParamKeys


class BatchContractConstants:
    """(good key, good value, bad key, bad value) for every implemented catalog node.

    A new implemented node without a row here fails the standing contract gate
    (T-M12-003-05, decided by the user 2026-12-10).
    """

    BLOCK: int = 128
    WARMUP_BLOCKS: int = 6
    TAIL_BLOCKS: int = 6
    SEED: int = 31
    NOISE_AMP: float = 0.4
    CASES: ClassVar[dict[str, tuple[str, object, str, object]]] = {
        NodeIds.INPUT: (IoNodeParamKeys.TRIM, 3.0, IoNodeParamKeys.GAIN_SMOOTH_MS, -5.0),
        NodeIds.AEC: (AecParamKeys.STEP_SIZE, 0.3, AecParamKeys.TAIL_MS, 99999.0),
        NodeIds.GATE: (GateParamKeys.ATTACK, 5.0, GateParamKeys.HOLD, 99999.0),
        NodeIds.HPF: (HpfParamKeys.CUTOFF, 120.0, HpfParamKeys.Q_FACTOR, 99.0),
        NodeIds.COMP: (CompressorParamKeys.RATIO, 6.0, CompressorParamKeys.ATTACK, 9999.0),
        NodeIds.EQ: (EqParamKeys.OUT_GAIN, -3.0, EqParamKeys.CURVE_TYPE, "sideways"),
        NodeIds.LIMITER: (LimiterParamKeys.RELEASE, 40.0, LimiterParamKeys.HOLD_MS, 99.0),
        NodeIds.OUTPUT: (IoNodeParamKeys.GAIN, -3.0, IoNodeParamKeys.OUTPUT_CAP, 99.0),
        NodeIds.FORMANT_VAD: (
            FormantVadParamKeys.ON_THRESH,
            0.7,
            FormantVadParamKeys.LOOKAHEAD_MS,
            99999.0,
        ),
        NodeIds.SPEECH_GATE: (
            SpeechGateParamKeys.ON_THRESH,
            0.7,
            SpeechGateParamKeys.LOOKAHEAD_MS,
            99999.0,
        ),
        NodeIds.DENOISE: (DenoiseParamKeys.LIMIT, 12.0, DenoiseParamKeys.STABILITY_MS, 99999.0),
    }
    BAD_TYPED_CASES: ClassVar[dict[str, tuple[str, object]]] = {
        NodeIds.GATE: (GateParamKeys.DETECT_MODE, "sideways"),
        NodeIds.AEC: (AecParamKeys.DELAY_MODE, "sideways"),
    }
