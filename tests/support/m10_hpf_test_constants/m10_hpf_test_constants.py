"""Planned module paths, fixture values and tolerances for the M10 high-pass filter tests."""


class M10HpfTestConstants:
    """Values taken from docs/plans/m10_high_pass_filter_plan.md v2.1 and the 2026-12-07 audit."""

    MILESTONE: str = "M10"
    MOD_MATH: str = "src.dsp_math"
    MOD_HPF: str = "src.dsp_nodes.highpass"
    MOD_CORE: str = "src.dsp_core"

    FS: int = 48000
    FS_LIST: tuple[int, ...] = (44100, 48000, 96000)
    BLOCK: int = 512
    BUTTERWORTH_Q: float = 0.7071067811865475
    Q_4TH_STAGE1: float = 0.5411961001461970
    Q_4TH_STAGE2: float = 1.3065629648763766
    ORDERS: tuple[int, ...] = (1, 2, 3, 4)
    SLOPES: tuple[str, ...] = ("6 dB/oct", "12 dB/oct", "18 dB/oct", "24 dB/oct")
    CUTOFFS_HZ: tuple[float, ...] = (20.0, 65.0, 85.0, 110.0, 300.0)
    Q_SWEEP: tuple[float, ...] = (0.5, 0.7071067811865475, 1.0, 1.5, 2.0)

    BUTTER_PARITY_DB: float = 1e-6
    GAIN_AT_FC_DB: float = -3.0103
    Q_LAW_TOL_DB: float = 1e-6
    MAX_PEAK_Q2_DB: float = 6.35
    MIN_PEAK_Q2_DB: float = 6.29
    LR4_DROOP_DB: float = -6.0206

    DEFAULT_CUTOFF_HZ: float = 85.0
    DEFAULT_SLOPE: str = "18 dB/oct"
    DEFAULT_Q: float = 0.707
    MIN_CUTOFF_HZ: float = 20.0
    MAX_CUTOFF_HZ: float = 300.0
    MIN_Q: float = 0.5
    MAX_Q: float = 2.0
    HALF_FC_DB: tuple[float, ...] = (-6.99, -12.30, -18.13, -24.10)
    STEADY_TOL_DB: float = 0.15
    HALF_FC_TOL_DB: float = 0.3
    PASSBAND_TOL_DB: float = 0.10
    PRESETS: dict[str, tuple[float, str]] = {
        "close": (85.0, "18 dB/oct"),
        "far": (65.0, "12 dB/oct"),
        "heavy_desk": (110.0, "24 dB/oct"),
    }

    SMOOTH_TAU_MS: float = 10.0
    SUB_BLOCK: int = 32
    SLOPE_XFADE_MS: float = 20.0
    SLOPE_XFADE_SAMPLES_48K: int = 960
    ADVANCE_TOL: float = 1e-12

    CLICK_HF_CUTOFF_HZ: float = 1000.0
    SWITCH_PHASES: int = 12
    MAX_CUTOFF_JUMP_CLICK_DBFS: float = -45.0
    MIN_CLICK_IMPROVEMENT_DB: float = 12.0
    MAX_DRAG_CLICK_DBFS: float = -45.0
    MAX_SLOPE_CLICK_DBFS: float = -50.0
    MAX_SLOPE_PEAK_RATIO: float = 1.1
    LONG_RUN_SAMPLES: int = 1_000_000
    ALLOC_LIMIT_BYTES: int = 8192
    ALLOC_BLOCKS: int = 1000
