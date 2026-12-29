"""Smoke test geometry and loose acceptance bounds."""

from src.dsp_core import NodeIds
from tests.support import SampleAudioConstants


class SmokeConstants:
    """Smoke geometry and loose acceptance bounds."""

    SECONDS: float = 3.0
    OFFSET_S: float = 2.0
    BLOCK: int = SampleAudioConstants.BLOCK
    RATE: int = SampleAudioConstants.RATE
    LOW_RATE: int = 16000
    STFT_HOP: int = 128
    STFT_SKIP_BLOCKS: int = 8
    STFT_TOL: float = 5e-3
    RESAMPLE_BLOCK: int = 480  # 10 ms at RATE
    ROUNDTRIP_RMS_TOL_DB: float = 1.5
    GAIN_DB: float = 6.0
    CAP_DB: float = -6.0
    SMOOTH_MS: float = 5.0
    MAX_SMOOTH_MS: float = 30.0
    PEAK_LIMIT: float = 1.0
    LIMITER_CEILING_DB: float = -1.0  # the default ceiling of the limiter
    LIMITER_PEAK_TOL: float = 1e-4
    AUDIBLE_PEAK: float = 0.01  # a buffer below this counts as silent
    GATE_THRESH: float = -35.0
    GATE_CLOSE: float = -45.0
    PAUSE_WINDOW: int = 2400  # 50 ms: the pieces of the voice whose level is compared
    GATE_MIN_PAUSE_DROP_DB: float = 10.0
    COMP_BOOST_DB: float = 12.0
    COMP_MIN_REDUCTION_DB: float = 6.0
    # Noise the speech gate must close on, and by how much it has to lower it.
    NOISE_SEED: int = 0
    SPEECH_GATE_NOISE_DBFS: float = -50.0
    SPEECH_GATE_MIN_DROP_DB: float = 40.0
    # A curve on the ten default bands, and what it does between two frequencies.
    EQ_GAINS: tuple[float, ...] = (6.0, 6.0, 6.0, 6.0, 6.0, 0.0, -6.0, -12.0, -12.0, -12.0)
    EQ_REGIONS: tuple[tuple[float, float, float], ...] = (
        (100.0, 400.0, 6.0),
        (5000.0, 14000.0, -12.0),
    )
    EQ_TOL_DB: float = 1.5
    MESSAGE: str = "x"
    V4_CHAIN: tuple = (
        NodeIds.INPUT,
        NodeIds.GATE,
        NodeIds.AEC,
        NodeIds.HPF,
        NodeIds.SPEECH_GATE,
        NodeIds.EQ,
        NodeIds.LIMITER,
        NodeIds.COMP,
        NodeIds.OUTPUT,
    )
