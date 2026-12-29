"""Bounds, defaults, numerical constants, and validation messages for NoiseGateNode."""

import math

from src.dsp_core import DspBaseConstants, TimeUnitConstants
from src.dsp_math import DspConstants, LevelDetectMode


class GateConstants:
    """Bounds, defaults, numerical constants, and validation messages for NoiseGateNode."""

    # Node title and decimals of published values.
    DEFAULT_NAME: str = "Noise Gate"
    METRIC_DECIMALS: int = 2
    GAIN_DECIMALS: int = 6
    CAL_DECIMALS: int = 1
    # Thresholds and ballistics (noise_gate.md 2.3 and 3). A higher threshold gates more; a
    # longer attack, hold or release opens or closes more gently.
    MIN_THRESH_DB: float = -80.0
    MAX_THRESH_DB: float = 0.0
    DEFAULT_THRESH_DB: float = -48.0
    BASIC_HYSTERESIS_DB: float = 6.0
    DEFAULT_CLOSE_THRESH_DB: float = DEFAULT_THRESH_DB - BASIC_HYSTERESIS_DB
    MIN_ATTACK_MS: float = 0.5
    MAX_ATTACK_MS: float = 50.0
    DEFAULT_ATTACK_MS: float = 2.0
    MIN_HOLD_MS: float = 0.0
    MAX_HOLD_MS: float = 500.0
    DEFAULT_HOLD_MS: float = 150.0
    # Delay that lets the gate open before the onset (noise_gate.md, addendum on look-ahead).
    MIN_LOOKAHEAD_MS: float = 0.0
    MAX_LOOKAHEAD_MS: float = 50.0
    LOOKAHEAD_FADE_MS: float = 20.0  # blend of the old and the new delay, like a bypass
    DEFAULT_LOOKAHEAD_MS: float = 0.0  # 0 = no delay line (golden parity); chain default 20
    CHAIN_DEFAULT_LOOKAHEAD_MS: float = 20.0  # chain default: opens before the onset
    MIN_RELEASE_MS: float = 10.0
    MAX_RELEASE_MS: float = 1000.0
    DEFAULT_RELEASE_MS: float = 200.0
    # Attenuation of a closed gate (noise_gate.md 2.4): nearer 0 dB leaves more noise, lower
    # cuts deeper but pumps more.
    MIN_FLOOR_DB: float = -96.0
    MAX_FLOOR_DB: float = 0.0
    DEFAULT_FLOOR_DB: float = -40.0
    MUTE_SNAP_DB: float = MIN_FLOOR_DB  # the lowest floor mutes completely
    # Level detector (noise_gate.md 2.2): a longer RMS window is calmer and slower.
    DEFAULT_DETECT_MODE: LevelDetectMode = LevelDetectMode.RMS
    DEFAULT_RMS_WINDOW_MS: float = 15.0
    MIN_RMS_WINDOW_MS: float = 2.0
    MAX_RMS_WINDOW_MS: float = 50.0
    # Fall of the peak level: that of the RMS level at the default window (noise_gate.md 2.2).
    PEAK_FALL_DB_PER_S: float = (
        DspConstants.DB_POWER_FACTOR
        / math.log(DspConstants.DB_BASE)
        * TimeUnitConstants.MS_PER_SEC
        / DEFAULT_RMS_WINDOW_MS
    )

    # Band the detector listens to (noise_gate.md 2.1): a narrower band ignores more rumble
    # and hiss. The caps keep both edges below the Nyquist frequency.
    DEFAULT_SIDECHAIN_ENABLED: bool = True
    SIDECHAIN_HPF_ORDER: int = 4
    SIDECHAIN_LPF_ORDER: int = 2
    MIN_SIDECHAIN_HPF_HZ: float = 20.0
    MAX_SIDECHAIN_HPF_HZ: float = 500.0
    DEFAULT_SIDECHAIN_HPF_HZ: float = 250.0
    MIN_SIDECHAIN_LPF_HZ: float = 1500.0
    MAX_SIDECHAIN_LPF_HZ: float = 20000.0
    DEFAULT_SIDECHAIN_LPF_HZ: float = 4500.0
    SIDECHAIN_MIN_BAND_GAP_HZ: float = 200.0
    SIDECHAIN_NYQ_HPF_CAP: float = 0.45
    SIDECHAIN_NYQ_LPF_CAP: float = 0.92

    # Stationary noise floor tracker (noise_gate.md 2.5). Smoothing factors near 1 follow
    # slowly; larger margins raise the thresholds further above the floor.
    DEFAULT_AUTO_FLOOR_MARGIN: bool = True
    FLOOR_INIT_DBFS: float = -65.0
    FLOOR_ACTIVE_SIGNAL_DBFS: float = -95.0
    FLOOR_STARTUP_PRIME_MS: float = 30.0
    # A start while somebody talks: the lowest piece of this length, raised by how far steady
    # room noise dips below its mean (measured up to 2.8 dB in 3 s).
    FLOOR_START_PIECE_MS: float = 40.0
    FLOOR_START_LIFT_DB: float = 3.0
    FLOOR_SUBWIN_MS: float = 200.0
    FLOOR_SUBWIN_COUNT: int = 12
    FLOOR_STATIONARY_SPREAD_MAX_DB: float = 9.0
    FLOOR_STATIONARY_CEILING_DBFS: float = -30.0
    FLOOR_DOWN_SMOOTH: float = 0.25
    FLOOR_UP_SMOOTH: float = 0.55
    FLOOR_VALLEY_SMOOTH: float = 0.40
    FLOOR_OPEN_MARGIN_DB: float = 6.5
    FLOOR_CLOSE_MARGIN_DB: float = 2.5
    FLOOR_PEAK_CREST_DB: float = 8.5  # peak level of steady noise over its RMS (2.2)
    FLOOR_MIN_HYST_GAP_DB: float = 3.0

    # Room calibration: length, percentile of the measured levels and the offsets above it.
    CAL_MIN_MS: float = 500.0
    CAL_MAX_MS: float = 5000.0
    CAL_DEFAULT_MS: float = 1500.0
    CAL_MAX_BLOCKS: int = 4096
    CAL_PERCENTILE: float = 95.0
    CAL_OPEN_OFFSET_DB: float = 6.0
    CAL_CLOSE_OFFSET_DB: float = 2.0
    # No room: a level below the range of the thresholds is a muted microphone, and one that
    # varies more than this (CAL_PERCENTILE to CAL_LOW_PERCENTILE) is talking. Noise varies up
    # to 12 dB, clean speech mostly above 16 dB.
    CAL_MIN_ROOM_DBFS: float = MIN_THRESH_DB - CAL_OPEN_OFFSET_DB
    CAL_LOW_PERCENTILE: float = 10.0
    CAL_MAX_SPREAD_DB: float = 16.0

    # Numerical floor, gain snap limits, buffer start size and error texts.
    POWER_EPSILON: float = 1e-14
    OPEN_SNAP_GAIN: float = 0.999
    CLOSE_SNAP_EPSILON: float = 1e-6
    INITIAL_SCRATCH_CAPACITY: int = DspBaseConstants.MAX_BLOCK_SAMPLES
    MSG_INVALID_THRESH: str = (
        f"Gate open threshold must be a finite number in [{MIN_THRESH_DB}, {MAX_THRESH_DB}] dBFS"
    )
    MSG_INVALID_CLOSE_THRESH: str = (
        f"Gate close threshold must be a finite number in [{MIN_THRESH_DB}, {MAX_THRESH_DB}] dBFS"
    )
    MSG_INVALID_ATTACK: str = (
        f"Gate attack time must be a finite number in [{MIN_ATTACK_MS}, {MAX_ATTACK_MS}] ms"
    )
    MSG_INVALID_HOLD: str = (
        f"Gate hold time must be a finite number in [{MIN_HOLD_MS}, {MAX_HOLD_MS}] ms"
    )
    MSG_INVALID_LOOKAHEAD: str = (
        f"Gate lookahead must be a finite number in [{MIN_LOOKAHEAD_MS}, {MAX_LOOKAHEAD_MS}] ms"
    )
    MSG_INVALID_RELEASE: str = (
        f"Gate release time must be a finite number in [{MIN_RELEASE_MS}, {MAX_RELEASE_MS}] ms"
    )
    MSG_INVALID_FLOOR: str = (
        f"Gate attenuation floor must be a finite number in [{MIN_FLOOR_DB}, {MAX_FLOOR_DB}] dB"
    )
    MSG_INVALID_DETECT_MODE: str = "Gate detectMode must be " + " or ".join(
        f"'{member.value}'" for member in LevelDetectMode
    )
    MSG_INVALID_BOOL: str = "Boolean flag expected for Noise Gate parameter"
    MSG_INVALID_SC_HPF: str = (
        "sidechainHpfHz must be a finite number in "
        f"[{MIN_SIDECHAIN_HPF_HZ}, {MAX_SIDECHAIN_HPF_HZ}] Hz"
    )
    MSG_INVALID_SC_LPF: str = (
        "sidechainLpfHz must be a finite number in "
        f"[{MIN_SIDECHAIN_LPF_HZ}, {MAX_SIDECHAIN_LPF_HZ}] Hz"
    )
    MSG_INVALID_RMS_WINDOW: str = (
        f"rmsWindowMs must be a finite number in [{MIN_RMS_WINDOW_MS}, {MAX_RMS_WINDOW_MS}] ms"
    )
    MSG_INVALID_CAL_DURATION: str = (
        f"Room calibration duration_ms must be in [{CAL_MIN_MS}, {CAL_MAX_MS}] ms"
    )
    MSG_CAL_STARTED: str = "Noise Gate room calibration started"
    MSG_CAL_GATE_OFF: str = "The noise gate is off. Switch it on, then calibrate the room."
    MSG_CAL_REFUSED: str = "Noise Gate could not start the room calibration"
    MSG_SETUP_FAILED: str = "Noise Gate could not set up its engines"

