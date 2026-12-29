"""Fixtures for live SafetyLimiter geometry-change (KD-005) and steady-state vector tests."""


class LiveGeometryConstants:
    """Fixtures for the live geometry-change (`KD-005`) and steady-state vector tests."""

    RATE: int = 48000
    BLOCK: int = 128
    SMALL_BLOCK: int = 64
    LARGE_BLOCK: int = 512
    TONE_DBFS: float = 9.5
    TONE_SECONDS: float = 0.6
    CEILING_DB: float = -1.0
    TOLERANCE_DB: float = 0.02
    # A limited loud tone is this close to a limiter with the same times, and to the ceiling.
    LEVEL_TOLERANCE_DB: float = 0.1
    PEAK_SHORTFALL_DB: float = 0.3
    CHANGE_AT: int = 9600
    BLOCK_ALIGNED_CHANGE_AT: int = 10240
    FAST_LATENCY_SAMPLES: int = 78
    SMOOTH_LATENCY_SAMPLES: int = 150
    SAMPLE_PEAK_LATENCY_SAMPLES: int = 72
    SMOOTH_RELEASE_MS: float = 75.0
    SMOOTH_LOOKAHEAD_MS: float = 3.0
    SMOOTH_HOLD_MS: float = 1.0
    WIDE_LOOKAHEAD_MS: float = 5.0
    LONG_HOLD_MS: float = 2.0
    SWEEP_FREQUENCIES_HZ: tuple = (180.0, 3000.0, 11000.0)
    SWEEP_LOOKAHEAD_MS: tuple = (0.5, 3.0)
    GOLDEN_SECONDS: float = 0.5
    GOLDEN_RELEASE_MS: float = 35.0
    GOLDEN_LOOKAHEAD_MS: float = 1.5
    GOLDEN_HOLD_MS: float = 0.5
    GOLDEN_ATOL: float = 1e-7
    GOLDEN_RTOL: float = 1e-6
    GOLDEN_SUM_ATOL: float = 1e-4
    GOLDEN_GR_ATOL: float = 1e-6
    GOLDEN_1K_MAX_ABS: float = 0.890564144
    GOLDEN_1K_SUM: float = 11.284013368
    GOLDEN_1K_GAIN_REDUCTION_DB: float = -10.506695765
    GOLDEN_1K_HEAD: tuple = (
        0.0,
        0.11650006,
        0.23081255,
        0.34108263,
        0.44548702,
        0.54227263,
        0.62979758,
        0.70656735,
    )
    GOLDEN_1K_TAIL: tuple = (
        0.86021894,
        0.8829453,
        0.89056414,
        0.8829453,
        0.86021894,
        0.82277399,
        0.77125126,
        0.70653206,
    )
    GOLDEN_3K_MAX_ABS: float = 0.885116160
    GOLDEN_3K_SUM: float = 0.338866740
    GOLDEN_3K_GAIN_REDUCTION_DB: float = -10.560230453
    GOLDEN_3K_HEAD: tuple = (
        0.0,
        0.33874971,
        0.6258924,
        0.81775045,
        0.88511616,
        0.81773335,
        0.62586176,
        0.33871228,
    )
    GOLDEN_3K_TAIL: tuple = (
        -0.62585467,
        -0.81771857,
        -0.88509214,
        -0.81771857,
        -0.62585467,
        -0.3387101,
        0.0,
        0.3387101,
    )
