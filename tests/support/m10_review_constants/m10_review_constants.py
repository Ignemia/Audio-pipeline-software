"""Scenario values for the M10 review tests (2026-12-19)."""

from pathlib import Path


class M10ReviewConstants:
    """Stimuli and tolerances shared by the M10 review tests."""

    TONE_AMP: float = 0.5
    RMS_FLOOR: float = 1e-12
    SMALL_BLOCK: int = 64
    NOISE_SEED: int = 1010
    NOISE_AMP: float = 0.2
    EXACT_ATOL: float = 1e-6
    RAMP_BLOCKS: int = 200
    RATE_LOW: int = 44100
    RATE_HIGH: int = 96000
    GAIN_TOL_DB: float = 0.3
    BYPASS_BLOCKS: int = 8
    WARM_BLOCKS: int = 60
    MAX_REENABLE_RATIO: float = 1.1
    SILENCE_PEAK: float = 1e-3
    RUMBLE_HZ: float = 30.0
    RUMBLE_AMP: float = 0.1
    MIN_RUMBLE_CUT_DB: float = 15.0
    LIVE_STRESS_S: float = 1.5
    NODE_PATH: str = "/api/nodes/hpf"
    HPF_SEQUENCE: tuple[dict[str, object], ...] = (
        {"slope": "24 dB/oct"},
        {"slope": "6 dB/oct"},
        {"cutoff": 300.0},
        {"cutoff": 20.0},
        {"slope": "12 dB/oct", "qFactor": 2.0},
        {"slope": "18 dB/oct", "qFactor": 0.5},
    )
    PRESETS_TS: Path = (
        Path(__file__).resolve().parents[3]
        / "frontend"
        / "webapp"
        / "src"
        / "constants"
        / "nodePresets.ts"
    )
    HPF_UI_TS: Path = PRESETS_TS.with_name("hpfUiConstants.ts")
    TS_NEUTRAL_Q_NAME: str = "HpfUiConstants.NEUTRAL_Q"
    TS_NEUTRAL_Q_PATTERN: str = r"static NEUTRAL_Q = ([\d.]+);"
    TS_HPF_BLOCK_PATTERN: str = r"\n  hpf: \{\n(.*?)\n  \},"
    TS_PRESET_PATTERN: str = r"(\w+): \{ label: '[^']*', values: \{ ([^}]*) \} \}"
    TS_VALUE_PATTERN: str = r"(\w+): ('[^']*'|[\d.]+)"
    OVERARCHING_TS: Path = PRESETS_TS.with_name("overarchingPresets.ts")
    # The cutoff line and the two statements after it (slope, Q).
    TS_OVERARCHING_HPF_PATTERN: str = r"nodeStates\.hpf\.cutoff = [^\n]*(?:\n[^\n]*){2}"
    TS_OVERARCHING_Q: str = "nodeStates.hpf.qFactor = 0.707;"
    OVERARCHING_COUNT: int = 6
