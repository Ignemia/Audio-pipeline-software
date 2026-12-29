"""Geometry, node cases and limits for the click-free bypass tests (Task 10-002, KD-021)."""

from typing import ClassVar

from src.dsp_core import NodeIds
from src.dsp_nodes.denoise import DenoiseParamKeys
from src.dsp_nodes.speech_gate import SpeechGateParamKeys


class BypassTestConstants:
    """Shared by the crossfader, AudioNode contract, node contract and integration tests."""

    FS: int = 48000
    FS_LIST: tuple[int, ...] = (44100, 48000, 96000)
    BLOCK: int = 512
    BLOCKS: tuple[int, ...] = (64, 512, 2048)
    FADE_48K: int = 960
    WARMUP: int = 700

    DRY: float = 0.25
    WET: float = 1.0
    LEVEL_TOL: float = 1e-6
    PROBE_GAIN: float = 2.0

    # Ten default bands: all lifted by 6 dB, and one curve that removes the three lowest bands.
    EQ_BOOST_DB: tuple[float, ...] = (6.0,) * 10
    EQ_REMOVED_DB: tuple[float, ...] = (-18.0,) * 3 + (0.0,) * 7

    # (node id, advanced parameters) for every node that blends its bypass.
    NODE_CASES: tuple[tuple[str, dict[str, object]], ...] = (
        (NodeIds.HPF, {}),
        (NodeIds.GATE, {}),
        (NodeIds.GATE, {"lookaheadMs": 20.0}),
        (NodeIds.COMP, {}),
        (NodeIds.COMP, {"lookahead": 5.0}),
        (NodeIds.LIMITER, {}),
        (NodeIds.LIMITER, {"lookahead": 5.0}),
        (NodeIds.AEC, {}),
        (NodeIds.INPUT, {"trim": 3.0}),
        (NodeIds.INPUT, {"trim": -6.0, "phaseInvert": True}),
        (NodeIds.OUTPUT, {"gain": 1.5, "outputCap": 0.0}),
        (NodeIds.SPEECH_GATE, {}),
        (NodeIds.SPEECH_GATE, {SpeechGateParamKeys.LOOKAHEAD_MS: 20}),
        (NodeIds.EQ, {"gains": EQ_BOOST_DB}),
        (NodeIds.EQ, {"gains": EQ_REMOVED_DB}),
        (NodeIds.DENOISE, {}),
        (NodeIds.DENOISE, {DenoiseParamKeys.STABILITY_MS: 0.0}),
    )
    # The mic input keeps its learned DC offset across a bypass (like the gate keeps its noise
    # floor): a real mic still has that offset after the pause, so silence is not replayed audio.
    SILENT_CASES: tuple[tuple[str, dict[str, object]], ...] = tuple(
        case for case in NODE_CASES if case[0] != NodeIds.INPUT
    )
    NODE_IDS: tuple[str, ...] = (
        NodeIds.AEC,
        NodeIds.GATE,
        NodeIds.HPF,
        NodeIds.COMP,
        NodeIds.LIMITER,
        NodeIds.EQ,
    )

    # NODE_IDS are the nodes of the integration runs; the meter control covers every case.
    CONTROL_IDS: tuple[str, ...] = tuple(dict.fromkeys(case[0] for case in NODE_CASES))

    # Parameters that make a node change the sound enough to hear a hard switch.
    AUDIBLE_PARAMS: ClassVar[dict[str, dict[str, object]]] = {
        NodeIds.GATE: {"lookaheadMs": 20.0},
        NodeIds.EQ: {"gains": EQ_BOOST_DB},
        NodeIds.INPUT: {"trim": 3.0},
        NodeIds.OUTPUT: {"gain": 1.5, "outputCap": 0.0},
    }

    WARM_S: float = 0.5
    BYPASS_S: float = 0.3
    RESUME_S: float = 0.4
    PHASES: int = 4
    CLICK_HF_HZ: float = 1000.0
    MAX_CLICK_DBFS: float = -50.0
    # Input level of the pipeline runs: a boosted equalizer must not clip at the output.
    PIPELINE_LEVEL: float = 0.5
    MAX_SILENT_PEAK: float = 1e-6
    TOGGLE_PERIODS: tuple[int, ...] = (1, 3)

    FRAME_MS: float = 5.0
    MIN_SPEECH_RATIO: float = 0.5
    SPEECH_F0_HZ: float = 120.0
    SPEECH_HARMONICS: int = 6
    SPEECH_AMP: float = 0.2

    ECHO_SEED: int = 3
    ECHO_DELAY: int = 1920
    ECHO_CONVERGE_S: float = 6.0
    ECHO_BYPASS_S: float = 2.0
    ECHO_FROM_S: float = 0.1
    ECHO_TO_S: float = 0.5
    MAX_ECHO_DB: float = -25.0
    # Just after the fade the speaker history is still refilling (nothing old is replayed), so the
    # whole stretch up to ECHO_FROM_S has its own limit; MAX_ECHO_DB must hold from 75 ms on.
    ECHO_SETTLED_FROM_S: float = 0.075
    MAX_ECHO_EARLY_DB: float = -4.5

    SLOPE_HALF_FC_DB: float = -6.99
    SLOPE_TOL_DB: float = 0.3

    LIVE_STRESS_S: float = 2.0
