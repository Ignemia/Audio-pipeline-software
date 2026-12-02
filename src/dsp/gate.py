"""Real-time Noise Gate DSP node with voice-band sidechain & stationarity floor tracker (Tasks 11-001A & 11-002A).

Grounded in docs/dsp_research/noise_gate.md (Giannoulis/Massberg/Reiss 2012, Zölzer DAFX 2011,
Reiss & McPherson 2014, Martin 2001 Minimum Statistics, ITU-T P.340, and FabFilter Pro-G).
"""

from enum import Enum
import math
from typing import ClassVar
import numpy as np
from scipy import signal

from src.dsp.base import (
    AudioNode,
    DspBaseConstants,
    NodeConfigMode,
    NodeImplementationStatus,
    ServiceResult,
    StatusCode,
)
from src.dsp.primitives import (
    BiquadSosCascade,
    DspPrimitiveConstants,
    DspUnitConverter,
    DspValueValidator,
)


class GateState(Enum):
    """Five-state Noise Gate envelope state machine phases."""

    CLOSED = "CLOSED"
    ATTACK = "ATTACK"
    OPEN = "OPEN"
    HOLD = "HOLD"
    RELEASE = "RELEASE"


class GateDetectMode(Enum):
    """Sidechain level detection topology for NoiseGateNode."""

    RMS = "RMS"
    PEAK = "Peak"

    @classmethod
    def try_from_str(cls, raw: object) -> "GateDetectMode | None":
        """Parse case-insensitive detector mode string into canonical enum member."""
        if not isinstance(raw, str):
            return None
        normalized = raw.strip().lower()
        if normalized == "rms":
            return cls.RMS
        if normalized == "peak":
            return cls.PEAK
        return None


class GateConstants:
    """Bounds, defaults, numerical constants, and validation messages for NoiseGateNode."""

    NODE_ID: str = "gate"
    DEFAULT_NAME: str = "Noise Gate"
    MIN_THRESH_DB: float = -80.0
    MAX_THRESH_DB: float = 0.0
    DEFAULT_THRESH_DB: float = -48.0
    DEFAULT_CLOSE_THRESH_DB: float = -54.0
    BASIC_HYSTERESIS_DB: float = 6.0
    MIN_ATTACK_MS: float = 0.5
    MAX_ATTACK_MS: float = 50.0
    DEFAULT_ATTACK_MS: float = 2.0
    MIN_HOLD_MS: float = 0.0
    MAX_HOLD_MS: float = 500.0
    DEFAULT_HOLD_MS: float = 150.0
    MIN_RELEASE_MS: float = 10.0
    MAX_RELEASE_MS: float = 1000.0
    DEFAULT_RELEASE_MS: float = 200.0
    MIN_FLOOR_DB: float = -96.0
    MAX_FLOOR_DB: float = 0.0
    DEFAULT_FLOOR_DB: float = -40.0
    MUTE_SNAP_DB: float = -96.0
    RMS_WINDOW_MS: float = 15.0
    MIN_RMS_WINDOW_MS: float = 2.0
    MAX_RMS_WINDOW_MS: float = 50.0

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
    HALF: float = 0.5

    DEFAULT_AUTO_FLOOR_MARGIN: bool = True
    FLOOR_INIT_DBFS: float = -65.0
    FLOOR_ACTIVE_SIGNAL_DBFS: float = -95.0
    FLOOR_STARTUP_PRIME_MS: float = 30.0
    FLOOR_SUBWIN_MS: float = 200.0
    FLOOR_SUBWIN_COUNT: int = 12
    FLOOR_STATIONARY_SPREAD_MAX_DB: float = 9.0
    FLOOR_STATIONARY_CEILING_DBFS: float = -30.0
    FLOOR_DOWN_TIME_MS: float = 120.0
    FLOOR_DOWN_SMOOTH: float = 0.25
    FLOOR_UP_SMOOTH: float = 0.55
    FLOOR_VALLEY_SMOOTH: float = 0.40
    FLOOR_OPEN_MARGIN_DB: float = 6.5
    FLOOR_CLOSE_MARGIN_DB: float = 2.5
    FLOOR_MIN_HYST_GAP_DB: float = 3.0

    CAL_MIN_MS: float = 500.0
    CAL_MAX_MS: float = 5000.0
    CAL_DEFAULT_MS: float = 1500.0
    CAL_MAX_BLOCKS: int = 4096
    CAL_PERCENTILE: float = 95.0
    CAL_OPEN_OFFSET_DB: float = 6.0
    CAL_CLOSE_OFFSET_DB: float = 2.0

    POWER_EPSILON: float = 1e-14
    DB_POWER_MULT: float = 10.0
    OPEN_SNAP_GAIN: float = 0.999
    CLOSE_SNAP_EPSILON: float = 1e-6
    INITIAL_SCRATCH_CAPACITY: int = 1024
    ZERO_FLOAT: float = 0.0
    UNITY: float = 1.0
    MS_PER_SEC: float = 1000.0
    MSG_INVALID_THRESH: str = "Gate open threshold must be a finite number in [-80.0, 0.0] dBFS"
    MSG_INVALID_CLOSE_THRESH: str = (
        "Gate close threshold must be a finite number in [-80.0, 0.0] dBFS"
    )
    MSG_INVALID_ATTACK: str = "Gate attack time must be a finite number in [0.5, 50.0] ms"
    MSG_INVALID_HOLD: str = "Gate hold time must be a finite number in [0.0, 500.0] ms"
    MSG_INVALID_RELEASE: str = "Gate release time must be a finite number in [10.0, 1000.0] ms"
    MSG_INVALID_FLOOR: str = "Gate attenuation floor must be a finite number in [-96.0, 0.0] dB"
    MSG_INVALID_DETECT_MODE: str = "Gate detectMode must be 'RMS' or 'Peak'"
    MSG_INVALID_BOOL: str = "Boolean flag expected for Noise Gate parameter"
    MSG_INVALID_SC_HPF: str = "sidechainHpfHz must be a finite number in [20.0, 500.0] Hz"
    MSG_INVALID_SC_LPF: str = "sidechainLpfHz must be a finite number in [1500.0, 20000.0] Hz"
    MSG_INVALID_RMS_WINDOW: str = "rmsWindowMs must be a finite number in [2.0, 50.0] ms"
    MSG_INVALID_CAL_DURATION: str = "Room calibration duration_ms must be in [500.0, 5000.0] ms"
    MSG_CAL_STARTED: str = "Noise Gate room calibration started"


class GateParamKeys:
    """Canonical parameter keys matching mockup JSON state."""

    THRESH: str = "thresh"
    CLOSE_THRESH: str = "closeThresh"
    ATTACK: str = "attack"
    HOLD: str = "hold"
    RELEASE: str = "release"
    FLOOR: str = "floor"
    DETECT_MODE: str = "detectMode"
    SIDECHAIN_ENABLED: str = "sidechainEnabled"
    SIDECHAIN_HPF_HZ: str = "sidechainHpfHz"
    SIDECHAIN_LPF_HZ: str = "sidechainLpfHz"
    RMS_WINDOW_MS: str = "rmsWindowMs"
    AUTO_FLOOR_MARGIN: str = "autoFloorMargin"


class GateTelemetryKeys:
    """Canonical telemetry custom_metrics keys emitted by NoiseGateNode."""

    GATE_STATE: str = "gate_state"
    INPUT_ENV_DBFS: str = "input_env_dbfs"
    GAIN_LINEAR: str = "gain_linear"
    GAIN_REDUCTION_DB: str = "gain_reduction_db"
    OPEN_THRESH_DB: str = "open_thresh_db"
    CLOSE_THRESH_DB: str = "close_thresh_db"
    DETECT_MODE: str = "detect_mode"
    HOLD_REMAINING_MS: str = "hold_remaining_ms"
    IS_OPEN: str = "is_open"
    AMBIENT_FLOOR_DBFS: str = "ambient_floor_dbfs"
    EFFECTIVE_OPEN_THRESH_DB: str = "effective_open_thresh_db"
    EFFECTIVE_CLOSE_THRESH_DB: str = "effective_close_thresh_db"
    IS_CALIBRATING: str = "is_calibrating"
    SIDECHAIN_ENABLED: str = "sidechain_enabled"


class GatePresetCatalog:
    """Five literature-backed Noise Gate presets matching docs/dsp_research/noise_gate.md."""

    PRESETS: ClassVar[dict[str, dict[str, object]]] = {
        "close_quiet": {
            GateParamKeys.THRESH: -42.0,
            GateParamKeys.CLOSE_THRESH: -48.0,
            GateParamKeys.ATTACK: 2.0,
            GateParamKeys.HOLD: 60.0,
            GateParamKeys.RELEASE: 140.0,
            GateParamKeys.FLOOR: -18.0,
            GateParamKeys.SIDECHAIN_HPF_HZ: 120.0,
            GateParamKeys.SIDECHAIN_LPF_HZ: 6000.0,
            GateParamKeys.RMS_WINDOW_MS: 15.0,
            GateParamKeys.AUTO_FLOOR_MARGIN: True,
        },
        "close_noisy": {
            GateParamKeys.THRESH: -36.0,
            GateParamKeys.CLOSE_THRESH: -44.0,
            GateParamKeys.ATTACK: 1.5,
            GateParamKeys.HOLD: 40.0,
            GateParamKeys.RELEASE: 110.0,
            GateParamKeys.FLOOR: -40.0,
            GateParamKeys.SIDECHAIN_HPF_HZ: 280.0,
            GateParamKeys.SIDECHAIN_LPF_HZ: 4500.0,
            GateParamKeys.RMS_WINDOW_MS: 15.0,
            GateParamKeys.AUTO_FLOOR_MARGIN: True,
        },
        "close_construction": {
            GateParamKeys.THRESH: -32.0,
            GateParamKeys.CLOSE_THRESH: -40.0,
            GateParamKeys.ATTACK: 1.5,
            GateParamKeys.HOLD: 35.0,
            GateParamKeys.RELEASE: 90.0,
            GateParamKeys.FLOOR: -80.0,
            GateParamKeys.SIDECHAIN_HPF_HZ: 300.0,
            GateParamKeys.SIDECHAIN_LPF_HZ: 4200.0,
            GateParamKeys.RMS_WINDOW_MS: 15.0,
            GateParamKeys.AUTO_FLOOR_MARGIN: True,
        },
        "far_quiet": {
            GateParamKeys.THRESH: -44.0,
            GateParamKeys.CLOSE_THRESH: -50.0,
            GateParamKeys.ATTACK: 2.0,
            GateParamKeys.HOLD: 80.0,
            GateParamKeys.RELEASE: 160.0,
            GateParamKeys.FLOOR: -18.0,
            GateParamKeys.SIDECHAIN_HPF_HZ: 250.0,
            GateParamKeys.SIDECHAIN_LPF_HZ: 4500.0,
            GateParamKeys.RMS_WINDOW_MS: 15.0,
            GateParamKeys.AUTO_FLOOR_MARGIN: True,
        },
        "far_noisy": {
            GateParamKeys.THRESH: -38.0,
            GateParamKeys.CLOSE_THRESH: -46.0,
            GateParamKeys.ATTACK: 1.8,
            GateParamKeys.HOLD: 60.0,
            GateParamKeys.RELEASE: 120.0,
            GateParamKeys.FLOOR: -40.0,
            GateParamKeys.SIDECHAIN_HPF_HZ: 280.0,
            GateParamKeys.SIDECHAIN_LPF_HZ: 4500.0,
            GateParamKeys.RMS_WINDOW_MS: 15.0,
            GateParamKeys.AUTO_FLOOR_MARGIN: True,
        },
    }


class GateSidechainFilter:
    """Configurable 4th-order HPF + 2nd-order LPF Butterworth bandpass on detection path only."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        enabled: bool = GateConstants.DEFAULT_SIDECHAIN_ENABLED,
        hpf_hz: float = GateConstants.DEFAULT_SIDECHAIN_HPF_HZ,
        lpf_hz: float = GateConstants.DEFAULT_SIDECHAIN_LPF_HZ,
    ) -> None:
        self._sample_rate: int = sample_rate
        self._enabled: bool = bool(enabled)
        self._hpf_hz: float = float(hpf_hz)
        self._lpf_hz: float = float(lpf_hz)
        self._cascade: BiquadSosCascade = BiquadSosCascade()
        self.configure(
            sample_rate=sample_rate,
            enabled=enabled,
            hpf_hz=hpf_hz,
            lpf_hz=lpf_hz,
        )

    def configure(
        self,
        sample_rate: int,
        enabled: bool,
        hpf_hz: float,
        lpf_hz: float,
    ) -> bool:
        """Design float64 Butterworth SOS cascade for vocal sidechain detection."""
        sr = max(DspBaseConstants.MIN_SAMPLE_RATE, int(sample_rate))
        nyq = float(sr) * GateConstants.HALF
        hp = max(
            GateConstants.MIN_SIDECHAIN_HPF_HZ,
            min(
                min(GateConstants.MAX_SIDECHAIN_HPF_HZ, nyq * GateConstants.SIDECHAIN_NYQ_HPF_CAP),
                float(hpf_hz),
            ),
        )
        lp_min = max(GateConstants.MIN_SIDECHAIN_LPF_HZ, hp + GateConstants.SIDECHAIN_MIN_BAND_GAP_HZ)
        lp = max(
            lp_min,
            min(
                min(GateConstants.MAX_SIDECHAIN_LPF_HZ, nyq * GateConstants.SIDECHAIN_NYQ_LPF_CAP),
                float(lpf_hz),
            ),
        )
        self._sample_rate = sr
        self._enabled = bool(enabled)
        self._hpf_hz = hp
        self._lpf_hz = lp

        sos_hp = signal.butter(
            GateConstants.SIDECHAIN_HPF_ORDER,
            hp / nyq,
            btype="highpass",
            output="sos",
        )
        sos_lp = signal.butter(
            GateConstants.SIDECHAIN_LPF_ORDER,
            lp / nyq,
            btype="lowpass",
            output="sos",
        )
        combined = np.vstack([sos_hp, sos_lp])
        return self._cascade.set_sos(combined)

    def is_enabled(self) -> bool:
        """Return True when vocal-band sidechain filtering is active."""
        return self._enabled

    def get_hpf_hz(self) -> float:
        """Return configured sidechain high-pass corner frequency in Hz."""
        return self._hpf_hz

    def get_lpf_hz(self) -> float:
        """Return configured sidechain low-pass corner frequency in Hz."""
        return self._lpf_hz

    def reset(self) -> bool:
        """Zero out internal DF2T biquad delay registers cleanly."""
        return self._cascade.reset()

    def process_into(self, src: np.ndarray, dst: np.ndarray, count: int) -> int:
        """Filter src[:count] into dst[:count] for detection (or pass raw when disabled)."""
        if count <= 0:
            return 0
        if not self._enabled:
            np.copyto(dst[:count], src[:count], casting="unsafe")
            return count
        return self._cascade.process_into(src[:count], dst[:count])


class AmbientNoiseFloorTracker:
    """Stationarity-gated Minimum Statistics floor estimator (Martin 2001) & 1.5 s room calibrator."""

    def __init__(self, sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE) -> None:
        self._sample_rate: int = sample_rate
        self._sub_len: int = 1
        self._prime_samples: int = 1
        self._sub_ring: np.ndarray = np.full(
            GateConstants.FLOOR_SUBWIN_COUNT,
            GateConstants.FLOOR_INIT_DBFS,
            dtype=np.float64,
        )
        self._sub_idx: int = 0
        self._sub_cnt: int = 0
        self._cur_sub_min: float = GateConstants.ZERO_FLOAT
        self._cur_sub_max: float = DspBaseConstants.SILENCE_DBFS
        self._cur_sub_sum: float = GateConstants.ZERO_FLOAT
        self._cur_sub_n: int = 0
        self._floor_dbfs: float = GateConstants.FLOOR_INIT_DBFS
        self._initialized: bool = False
        self._seen_active_samples: int = 0

        self._calibrating: bool = False
        self._cal_target_samples: int = 0
        self._cal_samples_collected: int = 0
        self._cal_buf: np.ndarray = np.zeros(GateConstants.CAL_MAX_BLOCKS, dtype=np.float32)
        self._cal_count: int = 0
        self._cal_result: tuple[float, float] | None = None
        self.configure(sample_rate=sample_rate)

    def configure(self, sample_rate: int) -> bool:
        """Update sub-window lengths and startup guard cleanly for sample_rate."""
        sr = max(DspBaseConstants.MIN_SAMPLE_RATE, int(sample_rate))
        self._sample_rate = sr
        self._sub_len = max(
            1,
            int(round(GateConstants.FLOOR_SUBWIN_MS * float(sr) / GateConstants.MS_PER_SEC)),
        )
        self._prime_samples = max(
            1,
            int(round(GateConstants.FLOOR_STARTUP_PRIME_MS * float(sr) / GateConstants.MS_PER_SEC)),
        )
        return True

    def reset(self) -> bool:
        """Reset minimum-statistics ring, ambient floor estimate, and pending calibration."""
        self._sub_ring.fill(GateConstants.FLOOR_INIT_DBFS)
        self._sub_idx = 0
        self._sub_cnt = 0
        self._cur_sub_min = GateConstants.ZERO_FLOAT
        self._cur_sub_max = DspBaseConstants.SILENCE_DBFS
        self._cur_sub_sum = GateConstants.ZERO_FLOAT
        self._cur_sub_n = 0
        self._floor_dbfs = GateConstants.FLOOR_INIT_DBFS
        self._initialized = False
        self._seen_active_samples = 0
        self._calibrating = False
        self._cal_target_samples = 0
        self._cal_samples_collected = 0
        self._cal_count = 0
        self._cal_result = None
        return True

    def start_calibration(self, duration_ms: float = GateConstants.CAL_DEFAULT_MS) -> bool:
        """Begin non-blocking room-floor P95 calibration over duration_ms on audio thread."""
        dur = max(GateConstants.CAL_MIN_MS, min(GateConstants.CAL_MAX_MS, float(duration_ms)))
        self._cal_target_samples = max(
            1,
            int(round((dur / GateConstants.MS_PER_SEC) * float(self._sample_rate))),
        )
        self._cal_samples_collected = 0
        self._cal_count = 0
        self._cal_result = None
        self._calibrating = True
        return True

    def is_calibrating(self) -> bool:
        """Return True while audio-thread room calibration window is still collecting samples."""
        return self._calibrating

    def consume_calibrated_thresholds(self) -> tuple[float, float] | None:
        """Return and clear calibrated (open_db, close_db) pair once calibration finishes."""
        res = self._cal_result
        if res is not None:
            self._cal_result = None
        return res

    def get_floor_dbfs(self) -> float:
        """Return currently tracked stationary ambient noise floor in dBFS."""
        return self._floor_dbfs

    def _finish_calibration_block(self) -> bool:
        """Compute calibrated open/close thresholds from pre-allocated P95 block stats."""
        if self._cal_count <= 0:
            self._calibrating = False
            return False
        p95_overall = float(
            np.percentile(self._cal_buf[: self._cal_count], GateConstants.CAL_PERCENTILE)
        )
        open_cal = round(
            max(
                GateConstants.MIN_THRESH_DB,
                min(GateConstants.MAX_THRESH_DB, p95_overall + GateConstants.CAL_OPEN_OFFSET_DB),
            ),
            1,
        )
        close_cal = round(
            max(
                GateConstants.MIN_THRESH_DB,
                min(open_cal, p95_overall + GateConstants.CAL_CLOSE_OFFSET_DB),
            ),
            1,
        )
        self._cal_result = (open_cal, close_cal)
        self._calibrating = False
        return True

    def update_block(self, env_db: np.ndarray, count: int) -> float:
        """Track stationary ambient noise floor and advance optional calibration without allocation."""
        if count <= 0:
            return self._floor_dbfs

        env_view = env_db[:count]
        blk_mean = float(np.mean(env_view))
        blk_min = float(np.min(env_view))
        blk_max = float(np.max(env_view))

        if self._calibrating:
            if self._cal_count < GateConstants.CAL_MAX_BLOCKS:
                blk_p95 = float(np.percentile(env_view, GateConstants.CAL_PERCENTILE))
                self._cal_buf[self._cal_count] = np.float32(blk_p95)
                self._cal_count += 1
            self._cal_samples_collected += count
            if (
                self._cal_samples_collected >= self._cal_target_samples
                or self._cal_count >= GateConstants.CAL_MAX_BLOCKS
            ):
                self._finish_calibration_block()

        if blk_mean > GateConstants.FLOOR_ACTIVE_SIGNAL_DBFS:
            self._seen_active_samples += count
            if not self._initialized:
                if self._seen_active_samples >= self._prime_samples:
                    self._floor_dbfs = min(GateConstants.FLOOR_STATIONARY_CEILING_DBFS, blk_mean)
                    self._sub_ring.fill(self._floor_dbfs)
                    self._initialized = True
                else:
                    self._floor_dbfs = min(GateConstants.FLOOR_STATIONARY_CEILING_DBFS, blk_max)
            else:
                if blk_min < self._cur_sub_min:
                    self._cur_sub_min = blk_min
                if blk_max > self._cur_sub_max:
                    self._cur_sub_max = blk_max
                self._cur_sub_sum += blk_mean * float(count)
                self._cur_sub_n += count
                self._sub_cnt += count

                if self._sub_cnt >= self._sub_len:
                    sub_mean = self._cur_sub_sum / float(max(1, self._cur_sub_n))
                    spread = self._cur_sub_max - self._cur_sub_min
                    if (
                        spread < GateConstants.FLOOR_STATIONARY_SPREAD_MAX_DB
                        and sub_mean <= GateConstants.FLOOR_STATIONARY_CEILING_DBFS
                    ):
                        self._sub_ring[self._sub_idx] = sub_mean
                        self._sub_idx = (self._sub_idx + 1) % GateConstants.FLOOR_SUBWIN_COUNT
                        target = min(
                            GateConstants.FLOOR_STATIONARY_CEILING_DBFS,
                            float(np.median(self._sub_ring)),
                        )
                        alpha = (
                            GateConstants.FLOOR_DOWN_SMOOTH
                            if target < self._floor_dbfs
                            else GateConstants.FLOOR_UP_SMOOTH
                        )
                        self._floor_dbfs = alpha * self._floor_dbfs + (
                            GateConstants.UNITY - alpha
                        ) * target
                    elif sub_mean < self._floor_dbfs:
                        alpha_v = GateConstants.FLOOR_VALLEY_SMOOTH
                        self._floor_dbfs = alpha_v * self._floor_dbfs + (
                            GateConstants.UNITY - alpha_v
                        ) * sub_mean

                    self._sub_cnt = 0
                    self._cur_sub_min = GateConstants.ZERO_FLOAT
                    self._cur_sub_max = DspBaseConstants.SILENCE_DBFS
                    self._cur_sub_sum = GateConstants.ZERO_FLOAT
                    self._cur_sub_n = 0

        return self._floor_dbfs

    def compute_effective_thresholds(
        self,
        user_open_db: float,
        user_close_db: float,
        auto_margin: bool,
    ) -> tuple[float, float]:
        """Compute hysteresis thresholds guarded against stationary noise latch-up."""
        base_close = user_open_db if user_open_db < user_close_db else user_close_db
        if not auto_margin or self._seen_active_samples <= 0:
            return (float(user_open_db), float(base_close))

        t_open = max(
            float(user_open_db),
            self._floor_dbfs + GateConstants.FLOOR_OPEN_MARGIN_DB,
        )
        t_open = max(GateConstants.MIN_THRESH_DB, min(GateConstants.MAX_THRESH_DB, t_open))
        t_close_floor = self._floor_dbfs + GateConstants.FLOOR_CLOSE_MARGIN_DB
        t_close = min(
            t_open - GateConstants.FLOOR_MIN_HYST_GAP_DB,
            max(float(base_close), t_close_floor),
        )
        t_close = max(GateConstants.MIN_THRESH_DB, min(t_open, t_close))
        return (t_open, t_close)


class GateLevelDetector:
    """Zero-allocation Peak and one-pole exponential RMS sidechain level detector."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        mode: GateDetectMode = GateDetectMode.RMS,
        rms_window_ms: float = GateConstants.RMS_WINDOW_MS,
    ) -> None:
        self._sample_rate: int = sample_rate
        self._mode: GateDetectMode = mode
        self._rms_window_ms: float = float(rms_window_ms)
        self._last_mean_dbfs: float = DspBaseConstants.SILENCE_DBFS
        self._b: np.ndarray = np.array([GateConstants.UNITY], dtype=np.float64)
        self._a: np.ndarray = np.array(
            [GateConstants.UNITY, GateConstants.ZERO_FLOAT],
            dtype=np.float64,
        )
        self._zi: np.ndarray = np.zeros(1, dtype=np.float64)
        self._sq_scratch: np.ndarray = np.zeros(
            GateConstants.INITIAL_SCRATCH_CAPACITY,
            dtype=np.float64,
        )
        self._work_f32: np.ndarray = np.zeros(
            GateConstants.INITIAL_SCRATCH_CAPACITY,
            dtype=np.float32,
        )
        self.configure(sample_rate=sample_rate, mode=mode, rms_window_ms=rms_window_ms)

    def _ensure_capacity(self, count: int) -> bool:
        """Grow pre-allocated scratch buffers only when block size exceeds capacity."""
        if self._sq_scratch.shape[0] < count:
            self._sq_scratch = np.zeros(count, dtype=np.float64)
            self._work_f32 = np.zeros(count, dtype=np.float32)
        return True

    def configure(
        self,
        sample_rate: int,
        mode: GateDetectMode,
        rms_window_ms: float = GateConstants.RMS_WINDOW_MS,
    ) -> bool:
        """Configure sample rate, detector mode, and one-pole RMS averaging coefficients."""
        sr = max(DspBaseConstants.MIN_SAMPLE_RATE, int(sample_rate))
        win_ms = max(GateConstants.ZERO_FLOAT, float(rms_window_ms))
        self._sample_rate = sr
        self._mode = mode
        self._rms_window_ms = win_ms
        alpha = DspUnitConverter.time_ms_to_coeff(win_ms, sr)
        self._b[0] = GateConstants.UNITY - alpha
        self._a[0] = GateConstants.UNITY
        self._a[1] = -alpha
        return True

    def get_mode(self) -> GateDetectMode:
        """Return currently configured level detection mode."""
        return self._mode

    def get_last_mean_dbfs(self) -> float:
        """Return mean sidechain envelope level in dBFS from the latest processed block."""
        return self._last_mean_dbfs

    def reset(self) -> bool:
        """Clear RMS power integrator state."""
        self._zi.fill(GateConstants.ZERO_FLOAT)
        self._last_mean_dbfs = DspBaseConstants.SILENCE_DBFS
        return True

    def detect_dbfs_into(
        self,
        samples: np.ndarray,
        out_db: np.ndarray,
        count: int,
    ) -> float:
        """Compute per-sample level in dBFS into out_db[:count] and return block peak dBFS."""
        if count <= 0:
            self._last_mean_dbfs = DspBaseConstants.SILENCE_DBFS
            return DspBaseConstants.SILENCE_DBFS

        self._ensure_capacity(count)
        src_view = samples[:count]
        out_view = out_db[:count]

        if self._mode == GateDetectMode.PEAK:
            work = self._work_f32[:count]
            np.abs(src_view, out=work)
            np.maximum(work, np.float32(DspPrimitiveConstants.EPSILON), out=work)
            np.log10(work, out=work)
            np.multiply(work, np.float32(DspPrimitiveConstants.DB_DIVISOR), out=work)
            np.clip(
                work,
                np.float32(DspBaseConstants.SILENCE_DBFS),
                np.float32(GateConstants.ZERO_FLOAT),
                out=out_view,
            )
            self._last_mean_dbfs = float(np.mean(out_view))
            return float(np.max(out_view))

        sq_view = self._sq_scratch[:count]
        np.multiply(src_view, src_view, out=sq_view, casting="unsafe")
        power, zf = signal.lfilter(self._b, self._a, sq_view, zi=self._zi)
        self._zi[0] = float(zf[0])
        np.maximum(power, GateConstants.POWER_EPSILON, out=power)
        np.log10(power, out=power)
        np.multiply(power, GateConstants.DB_POWER_MULT, out=power)
        np.clip(
            power,
            DspBaseConstants.SILENCE_DBFS,
            GateConstants.ZERO_FLOAT,
            out=power,
        )
        np.copyto(out_view, power, casting="unsafe")
        self._last_mean_dbfs = float(np.mean(out_view))
        return float(np.max(out_view))


class NoiseGateStateMachine:
    """Sample-accurate 5-state hysteresis Noise Gate envelope generator."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        attack_ms: float = GateConstants.DEFAULT_ATTACK_MS,
        hold_ms: float = GateConstants.DEFAULT_HOLD_MS,
        release_ms: float = GateConstants.DEFAULT_RELEASE_MS,
        floor_db: float = GateConstants.DEFAULT_FLOOR_DB,
    ) -> None:
        self._sample_rate: int = sample_rate
        self._alpha_atk: float = GateConstants.ZERO_FLOAT
        self._alpha_rel: float = GateConstants.ZERO_FLOAT
        self._hold_samples: int = 0
        self._floor_linear: float = GateConstants.ZERO_FLOAT
        self._state: GateState = GateState.CLOSED
        self._gain: float = GateConstants.ZERO_FLOAT
        self._hold_remaining: int = 0
        self.configure_ballistics(
            sample_rate=sample_rate,
            attack_ms=attack_ms,
            hold_ms=hold_ms,
            release_ms=release_ms,
            floor_db=floor_db,
        )
        self._gain = self._floor_linear

    def configure_ballistics(
        self,
        sample_rate: int,
        attack_ms: float,
        hold_ms: float,
        release_ms: float,
        floor_db: float,
    ) -> bool:
        """Update attack/release coefficients, hold sample count, and linear attenuation floor."""
        sr = max(DspBaseConstants.MIN_SAMPLE_RATE, int(sample_rate))
        self._sample_rate = sr
        self._alpha_atk = DspUnitConverter.time_ms_to_coeff(float(attack_ms), sr)
        self._alpha_rel = DspUnitConverter.time_ms_to_coeff(float(release_ms), sr)
        self._hold_samples = max(
            0,
            int(round(float(hold_ms) * float(sr) / GateConstants.MS_PER_SEC)),
        )
        if float(floor_db) <= GateConstants.MUTE_SNAP_DB:
            self._floor_linear = GateConstants.ZERO_FLOAT
        else:
            self._floor_linear = DspUnitConverter.db_to_linear(float(floor_db))
        if self._state == GateState.CLOSED:
            self._gain = self._floor_linear
        return True

    def compute_gain_envelope(
        self,
        env_db: np.ndarray,
        open_db: float,
        close_db: float,
        out_gain: np.ndarray,
        count: int,
    ) -> GateState:
        """Generate per-sample linear gain envelope into out_gain[:count] and return end state."""
        if count <= 0:
            return self._state

        close_eff = open_db if open_db < close_db else close_db
        env_view = env_db[:count]
        out_view = out_gain[:count]

        if self._state == GateState.CLOSED and float(np.max(env_view)) < open_db:
            self._gain = self._floor_linear
            out_view.fill(np.float32(self._floor_linear))
            return GateState.CLOSED

        if self._state == GateState.OPEN and float(np.min(env_view)) >= close_eff:
            self._gain = GateConstants.UNITY
            out_view.fill(np.float32(GateConstants.UNITY))
            return GateState.OPEN

        state = self._state
        gain = self._gain
        hold_rem = self._hold_remaining
        alpha_atk = self._alpha_atk
        one_minus_atk = GateConstants.UNITY - alpha_atk
        alpha_rel = self._alpha_rel
        one_minus_rel = GateConstants.UNITY - alpha_rel
        hold_total = self._hold_samples
        floor_lin = self._floor_linear
        open_snap = GateConstants.OPEN_SNAP_GAIN
        close_eps = GateConstants.CLOSE_SNAP_EPSILON
        unity = GateConstants.UNITY

        for idx in range(count):
            lvl = float(env_view[idx])
            if state == GateState.CLOSED:
                if lvl >= open_db:
                    state = GateState.ATTACK
                    gain = alpha_atk * gain + one_minus_atk * unity
                    if gain >= open_snap:
                        gain = unity
                        state = GateState.OPEN
                else:
                    gain = floor_lin
            elif state == GateState.ATTACK:
                if lvl < close_eff:
                    state = GateState.RELEASE
                    gain = alpha_rel * gain + one_minus_rel * floor_lin
                    if abs(gain - floor_lin) <= close_eps:
                        gain = floor_lin
                        state = GateState.CLOSED
                else:
                    gain = alpha_atk * gain + one_minus_atk * unity
                    if gain >= open_snap:
                        gain = unity
                        state = GateState.OPEN
            elif state == GateState.OPEN:
                if lvl < close_eff:
                    if hold_total > 0:
                        state = GateState.HOLD
                        hold_rem = hold_total - 1
                        gain = unity
                    else:
                        state = GateState.RELEASE
                        gain = alpha_rel * gain + one_minus_rel * floor_lin
                        if abs(gain - floor_lin) <= close_eps:
                            gain = floor_lin
                            state = GateState.CLOSED
                else:
                    gain = unity
            elif state == GateState.HOLD:
                if lvl >= open_db:
                    state = GateState.OPEN
                    hold_rem = 0
                    gain = unity
                elif hold_rem > 0:
                    hold_rem -= 1
                    gain = unity
                else:
                    state = GateState.RELEASE
                    gain = alpha_rel * gain + one_minus_rel * floor_lin
                    if abs(gain - floor_lin) <= close_eps:
                        gain = floor_lin
                        state = GateState.CLOSED
            else:
                if lvl >= open_db:
                    state = GateState.ATTACK
                    gain = alpha_atk * gain + one_minus_atk * unity
                    if gain >= open_snap:
                        gain = unity
                        state = GateState.OPEN
                else:
                    gain = alpha_rel * gain + one_minus_rel * floor_lin
                    if abs(gain - floor_lin) <= close_eps:
                        gain = floor_lin
                        state = GateState.CLOSED

            out_view[idx] = np.float32(gain)

        self._state = state
        self._gain = gain
        self._hold_remaining = hold_rem
        return state

    def get_state(self) -> GateState:
        """Return current gate state."""
        return self._state

    def get_current_gain(self) -> float:
        """Return current linear gain scalar."""
        return self._gain

    def get_floor_linear(self) -> float:
        """Return configured linear attenuation floor."""
        return self._floor_linear

    def get_hold_remaining_samples(self) -> int:
        """Return remaining hold countdown in samples."""
        return self._hold_remaining

    def is_open(self) -> bool:
        """Return True when gate is in ATTACK, OPEN, or HOLD."""
        return self._state in (GateState.ATTACK, GateState.OPEN, GateState.HOLD)

    def reset(self) -> bool:
        """Reset state machine cleanly to CLOSED at configured floor."""
        self._state = GateState.CLOSED
        self._gain = self._floor_linear
        self._hold_remaining = 0
        return True


class NoiseGateNode(AudioNode):
    """Real-time vocal Noise Gate with voice-band sidechain, stationarity floor guard & 5-state FSM."""

    def __init__(
        self,
        node_id: str = GateConstants.NODE_ID,
        name: str = GateConstants.DEFAULT_NAME,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
    ) -> None:
        super().__init__(
            node_id=node_id,
            name=name,
            sample_rate=sample_rate,
            implementation_status=implementation_status,
        )
        self._thresh_db: float = GateConstants.DEFAULT_THRESH_DB
        self._close_thresh_db: float = GateConstants.DEFAULT_CLOSE_THRESH_DB
        self._attack_ms: float = GateConstants.DEFAULT_ATTACK_MS
        self._hold_ms: float = GateConstants.DEFAULT_HOLD_MS
        self._release_ms: float = GateConstants.DEFAULT_RELEASE_MS
        self._floor_db: float = GateConstants.DEFAULT_FLOOR_DB
        self._detect_mode: GateDetectMode = GateDetectMode.RMS
        self._sidechain_enabled: bool = GateConstants.DEFAULT_SIDECHAIN_ENABLED
        self._sidechain_hpf_hz: float = GateConstants.DEFAULT_SIDECHAIN_HPF_HZ
        self._sidechain_lpf_hz: float = GateConstants.DEFAULT_SIDECHAIN_LPF_HZ
        self._rms_window_ms: float = GateConstants.RMS_WINDOW_MS
        self._auto_floor_margin: bool = GateConstants.DEFAULT_AUTO_FLOOR_MARGIN
        self._batch_preserves_close_thresh: bool = False
        self._pending_cal_persist: tuple[float, float] | None = None

        self._sidechain_filter: GateSidechainFilter = GateSidechainFilter(
            sample_rate=sample_rate,
            enabled=self._sidechain_enabled,
            hpf_hz=self._sidechain_hpf_hz,
            lpf_hz=self._sidechain_lpf_hz,
        )
        self._floor_tracker: AmbientNoiseFloorTracker = AmbientNoiseFloorTracker(
            sample_rate=sample_rate
        )
        self._detector: GateLevelDetector = GateLevelDetector(
            sample_rate=sample_rate,
            mode=GateDetectMode.RMS,
            rms_window_ms=self._rms_window_ms,
        )
        self._state_machine: NoiseGateStateMachine = NoiseGateStateMachine(
            sample_rate=sample_rate,
            attack_ms=self._attack_ms,
            hold_ms=self._hold_ms,
            release_ms=self._release_ms,
            floor_db=self._floor_db,
        )
        cap = GateConstants.INITIAL_SCRATCH_CAPACITY
        self._sanitized_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._sc_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._env_db_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._gain_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._out_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._init_default_parameters()

    def _init_default_parameters(self) -> bool:
        """Populate canonical default parameter map and reconfigure internal engines."""
        self._thresh_db = GateConstants.DEFAULT_THRESH_DB
        self._close_thresh_db = GateConstants.DEFAULT_CLOSE_THRESH_DB
        self._attack_ms = GateConstants.DEFAULT_ATTACK_MS
        self._hold_ms = GateConstants.DEFAULT_HOLD_MS
        self._release_ms = GateConstants.DEFAULT_RELEASE_MS
        self._floor_db = GateConstants.DEFAULT_FLOOR_DB
        self._detect_mode = GateDetectMode.RMS
        self._sidechain_enabled = GateConstants.DEFAULT_SIDECHAIN_ENABLED
        self._sidechain_hpf_hz = GateConstants.DEFAULT_SIDECHAIN_HPF_HZ
        self._sidechain_lpf_hz = GateConstants.DEFAULT_SIDECHAIN_LPF_HZ
        self._rms_window_ms = GateConstants.RMS_WINDOW_MS
        self._auto_floor_margin = GateConstants.DEFAULT_AUTO_FLOOR_MARGIN
        self._reconfigure_engines()
        self._parameters[GateParamKeys.THRESH] = self._thresh_db
        self._parameters[GateParamKeys.CLOSE_THRESH] = self._close_thresh_db
        self._parameters[GateParamKeys.ATTACK] = self._attack_ms
        self._parameters[GateParamKeys.HOLD] = self._hold_ms
        self._parameters[GateParamKeys.RELEASE] = self._release_ms
        self._parameters[GateParamKeys.FLOOR] = self._floor_db
        self._parameters[GateParamKeys.DETECT_MODE] = self._detect_mode.value
        self._parameters[GateParamKeys.SIDECHAIN_ENABLED] = self._sidechain_enabled
        self._parameters[GateParamKeys.SIDECHAIN_HPF_HZ] = self._sidechain_hpf_hz
        self._parameters[GateParamKeys.SIDECHAIN_LPF_HZ] = self._sidechain_lpf_hz
        self._parameters[GateParamKeys.RMS_WINDOW_MS] = self._rms_window_ms
        self._parameters[GateParamKeys.AUTO_FLOOR_MARGIN] = self._auto_floor_margin
        return True

    def _active_detect_mode(self) -> GateDetectMode:
        """Return RMS in BASIC mode or configured detect_mode in ADVANCED mode."""
        if self._config_mode == NodeConfigMode.BASIC:
            return GateDetectMode.RMS
        return self._detect_mode

    def _reconfigure_engines(self) -> bool:
        """Sync sidechain filter, floor tracker, detector, and state machine."""
        self._sidechain_filter.configure(
            sample_rate=self._sample_rate,
            enabled=self._sidechain_enabled,
            hpf_hz=self._sidechain_hpf_hz,
            lpf_hz=self._sidechain_lpf_hz,
        )
        self._floor_tracker.configure(sample_rate=self._sample_rate)
        self._detector.configure(
            sample_rate=self._sample_rate,
            mode=self._active_detect_mode(),
            rms_window_ms=self._rms_window_ms,
        )
        self._state_machine.configure_ballistics(
            sample_rate=self._sample_rate,
            attack_ms=self._attack_ms,
            hold_ms=self._hold_ms,
            release_ms=self._release_ms,
            floor_db=self._floor_db,
        )
        return True

    def _ensure_scratch_capacity(self, block_len: int) -> bool:
        """Grow pre-allocated scratch buffers only when block length exceeds capacity."""
        if self._out_buf.shape[0] < block_len:
            self._sanitized_buf = np.zeros(block_len, dtype=np.float32)
            self._sc_buf = np.zeros(block_len, dtype=np.float32)
            self._env_db_buf = np.zeros(block_len, dtype=np.float32)
            self._gain_buf = np.zeros(block_len, dtype=np.float32)
            self._out_buf = np.zeros(block_len, dtype=np.float32)
        return True

    def get_effective_close_thresh_db(self) -> float:
        """Return active close threshold clamped so close_thresh <= open_thresh."""
        return min(self._thresh_db, self._close_thresh_db)

    def get_effective_thresholds_db(self) -> tuple[float, float]:
        """Return active open/close thresholds with optional stationarity floor guard applied."""
        return self._floor_tracker.compute_effective_thresholds(
            self._thresh_db,
            self.get_effective_close_thresh_db(),
            self._auto_floor_margin,
        )

    def get_gate_state(self) -> GateState:
        """Return current 5-state machine phase."""
        return self._state_machine.get_state()

    def start_room_calibration(
        self,
        duration_ms: float = GateConstants.CAL_DEFAULT_MS,
    ) -> ServiceResult[bool]:
        """Validate duration_ms and trigger non-blocking 1.5 s ambient floor calibration."""
        parsed = DspValueValidator.parse_finite_float(
            duration_ms,
            GateConstants.CAL_MIN_MS,
            GateConstants.CAL_MAX_MS,
            GateConstants.MSG_INVALID_CAL_DURATION,
        )
        dur = parsed.get_data()
        if parsed.is_err() or dur is None:
            return ServiceResult.err(parsed.get_message(), code=parsed.get_code(), data=False)
        self._pending_cal_persist = None
        self._floor_tracker.start_calibration(dur)
        return ServiceResult.ok(True, GateConstants.MSG_CAL_STARTED)

    def consume_pending_calibration(self) -> tuple[float, float] | None:
        """Return and clear newly calibrated (thresh, closeThresh) for REST controller sync."""
        res = self._pending_cal_persist
        if res is not None:
            self._pending_cal_persist = None
        return res

    def set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Reconfigure sidechain, floor tracker, detector, and ballistics cleanly."""
        res = super().set_sample_rate(sample_rate)
        if res.is_ok():
            self._reconfigure_engines()
        return res

    def set_config_mode(self, mode: NodeConfigMode) -> bool:
        """Update Basic/Advanced mode and reconfigure active detector mode."""
        res = super().set_config_mode(mode)
        self._detector.configure(
            sample_rate=self._sample_rate,
            mode=self._active_detect_mode(),
            rms_window_ms=self._rms_window_ms,
        )
        return res

    def apply_parameter_batch(
        self,
        params: dict[str, object],
        enabled: bool | None = None,
        mode: NodeConfigMode | None = None,
    ) -> ServiceResult[bool]:
        """Atomically apply batch while preserving explicit preset closeThresh <= thresh."""
        preserves = False
        if GateParamKeys.THRESH in params and GateParamKeys.CLOSE_THRESH in params:
            parsed_t = DspValueValidator.parse_finite_float(
                params[GateParamKeys.THRESH],
                GateConstants.MIN_THRESH_DB,
                GateConstants.MAX_THRESH_DB,
                GateConstants.MSG_INVALID_THRESH,
            )
            parsed_c = DspValueValidator.parse_finite_float(
                params[GateParamKeys.CLOSE_THRESH],
                GateConstants.MIN_THRESH_DB,
                GateConstants.MAX_THRESH_DB,
                GateConstants.MSG_INVALID_CLOSE_THRESH,
            )
            t_val = parsed_t.get_data()
            c_val = parsed_c.get_data()
            if (
                parsed_t.is_ok()
                and parsed_c.is_ok()
                and t_val is not None
                and c_val is not None
                and c_val <= t_val
            ):
                preserves = True

        prev_flag = self._batch_preserves_close_thresh
        self._batch_preserves_close_thresh = preserves
        try:
            return super().apply_parameter_batch(params=params, enabled=enabled, mode=mode)
        finally:
            self._batch_preserves_close_thresh = prev_flag

    def set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Validate and apply all Basic/Advanced Noise Gate and sidechain parameters."""
        if param_name == GateParamKeys.THRESH:
            parsed = DspValueValidator.parse_finite_float(
                value,
                GateConstants.MIN_THRESH_DB,
                GateConstants.MAX_THRESH_DB,
                GateConstants.MSG_INVALID_THRESH,
            )
            numeric = parsed.get_data()
            if parsed.is_err() or numeric is None:
                return ServiceResult.err(parsed.get_message(), code=parsed.get_code(), data=False)
            self._thresh_db = numeric
            if (
                self._config_mode == NodeConfigMode.BASIC
                and not self._batch_preserves_close_thresh
            ):
                self._close_thresh_db = max(
                    GateConstants.MIN_THRESH_DB,
                    numeric - GateConstants.BASIC_HYSTERESIS_DB,
                )
                self._parameters[GateParamKeys.CLOSE_THRESH] = self._close_thresh_db
            return super().set_parameter(GateParamKeys.THRESH, numeric)

        if param_name == GateParamKeys.CLOSE_THRESH:
            parsed = DspValueValidator.parse_finite_float(
                value,
                GateConstants.MIN_THRESH_DB,
                GateConstants.MAX_THRESH_DB,
                GateConstants.MSG_INVALID_CLOSE_THRESH,
            )
            numeric = parsed.get_data()
            if parsed.is_err() or numeric is None:
                return ServiceResult.err(parsed.get_message(), code=parsed.get_code(), data=False)
            self._close_thresh_db = numeric
            return super().set_parameter(GateParamKeys.CLOSE_THRESH, numeric)

        if param_name == GateParamKeys.ATTACK:
            parsed = DspValueValidator.parse_finite_float(
                value,
                GateConstants.MIN_ATTACK_MS,
                GateConstants.MAX_ATTACK_MS,
                GateConstants.MSG_INVALID_ATTACK,
            )
            numeric = parsed.get_data()
            if parsed.is_err() or numeric is None:
                return ServiceResult.err(parsed.get_message(), code=parsed.get_code(), data=False)
            self._attack_ms = numeric
            self._state_machine.configure_ballistics(
                sample_rate=self._sample_rate,
                attack_ms=self._attack_ms,
                hold_ms=self._hold_ms,
                release_ms=self._release_ms,
                floor_db=self._floor_db,
            )
            return super().set_parameter(GateParamKeys.ATTACK, numeric)

        if param_name == GateParamKeys.HOLD:
            parsed = DspValueValidator.parse_finite_float(
                value,
                GateConstants.MIN_HOLD_MS,
                GateConstants.MAX_HOLD_MS,
                GateConstants.MSG_INVALID_HOLD,
            )
            numeric = parsed.get_data()
            if parsed.is_err() or numeric is None:
                return ServiceResult.err(parsed.get_message(), code=parsed.get_code(), data=False)
            self._hold_ms = numeric
            self._state_machine.configure_ballistics(
                sample_rate=self._sample_rate,
                attack_ms=self._attack_ms,
                hold_ms=self._hold_ms,
                release_ms=self._release_ms,
                floor_db=self._floor_db,
            )
            return super().set_parameter(GateParamKeys.HOLD, numeric)

        if param_name == GateParamKeys.RELEASE:
            parsed = DspValueValidator.parse_finite_float(
                value,
                GateConstants.MIN_RELEASE_MS,
                GateConstants.MAX_RELEASE_MS,
                GateConstants.MSG_INVALID_RELEASE,
            )
            numeric = parsed.get_data()
            if parsed.is_err() or numeric is None:
                return ServiceResult.err(parsed.get_message(), code=parsed.get_code(), data=False)
            self._release_ms = numeric
            self._state_machine.configure_ballistics(
                sample_rate=self._sample_rate,
                attack_ms=self._attack_ms,
                hold_ms=self._hold_ms,
                release_ms=self._release_ms,
                floor_db=self._floor_db,
            )
            return super().set_parameter(GateParamKeys.RELEASE, numeric)

        if param_name == GateParamKeys.FLOOR:
            parsed = DspValueValidator.parse_finite_float(
                value,
                GateConstants.MIN_FLOOR_DB,
                GateConstants.MAX_FLOOR_DB,
                GateConstants.MSG_INVALID_FLOOR,
            )
            numeric = parsed.get_data()
            if parsed.is_err() or numeric is None:
                return ServiceResult.err(parsed.get_message(), code=parsed.get_code(), data=False)
            self._floor_db = numeric
            self._state_machine.configure_ballistics(
                sample_rate=self._sample_rate,
                attack_ms=self._attack_ms,
                hold_ms=self._hold_ms,
                release_ms=self._release_ms,
                floor_db=self._floor_db,
            )
            return super().set_parameter(GateParamKeys.FLOOR, numeric)

        if param_name == GateParamKeys.DETECT_MODE:
            parsed_mode = GateDetectMode.try_from_str(value)
            if parsed_mode is None:
                return ServiceResult.err(
                    GateConstants.MSG_INVALID_DETECT_MODE,
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            self._detect_mode = parsed_mode
            self._detector.configure(
                sample_rate=self._sample_rate,
                mode=self._active_detect_mode(),
                rms_window_ms=self._rms_window_ms,
            )
            return super().set_parameter(GateParamKeys.DETECT_MODE, parsed_mode.value)

        if param_name == GateParamKeys.SIDECHAIN_ENABLED:
            parsed_b = DspValueValidator.parse_bool(value, GateConstants.MSG_INVALID_BOOL)
            flag = parsed_b.get_data()
            if parsed_b.is_err() or flag is None:
                return ServiceResult.err(parsed_b.get_message(), code=parsed_b.get_code(), data=False)
            self._sidechain_enabled = flag
            self._sidechain_filter.configure(
                sample_rate=self._sample_rate,
                enabled=self._sidechain_enabled,
                hpf_hz=self._sidechain_hpf_hz,
                lpf_hz=self._sidechain_lpf_hz,
            )
            return super().set_parameter(GateParamKeys.SIDECHAIN_ENABLED, flag)

        if param_name == GateParamKeys.SIDECHAIN_HPF_HZ:
            parsed_hp = DspValueValidator.parse_finite_float(
                value,
                GateConstants.MIN_SIDECHAIN_HPF_HZ,
                GateConstants.MAX_SIDECHAIN_HPF_HZ,
                GateConstants.MSG_INVALID_SC_HPF,
            )
            hp = parsed_hp.get_data()
            if parsed_hp.is_err() or hp is None:
                return ServiceResult.err(
                    parsed_hp.get_message(),
                    code=parsed_hp.get_code(),
                    data=False,
                )
            self._sidechain_hpf_hz = hp
            self._sidechain_filter.configure(
                sample_rate=self._sample_rate,
                enabled=self._sidechain_enabled,
                hpf_hz=self._sidechain_hpf_hz,
                lpf_hz=self._sidechain_lpf_hz,
            )
            return super().set_parameter(GateParamKeys.SIDECHAIN_HPF_HZ, hp)

        if param_name == GateParamKeys.SIDECHAIN_LPF_HZ:
            parsed_lp = DspValueValidator.parse_finite_float(
                value,
                GateConstants.MIN_SIDECHAIN_LPF_HZ,
                GateConstants.MAX_SIDECHAIN_LPF_HZ,
                GateConstants.MSG_INVALID_SC_LPF,
            )
            lp = parsed_lp.get_data()
            if parsed_lp.is_err() or lp is None:
                return ServiceResult.err(
                    parsed_lp.get_message(),
                    code=parsed_lp.get_code(),
                    data=False,
                )
            self._sidechain_lpf_hz = lp
            self._sidechain_filter.configure(
                sample_rate=self._sample_rate,
                enabled=self._sidechain_enabled,
                hpf_hz=self._sidechain_hpf_hz,
                lpf_hz=self._sidechain_lpf_hz,
            )
            return super().set_parameter(GateParamKeys.SIDECHAIN_LPF_HZ, lp)

        if param_name == GateParamKeys.RMS_WINDOW_MS:
            parsed_w = DspValueValidator.parse_finite_float(
                value,
                GateConstants.MIN_RMS_WINDOW_MS,
                GateConstants.MAX_RMS_WINDOW_MS,
                GateConstants.MSG_INVALID_RMS_WINDOW,
            )
            win_ms = parsed_w.get_data()
            if parsed_w.is_err() or win_ms is None:
                return ServiceResult.err(
                    parsed_w.get_message(),
                    code=parsed_w.get_code(),
                    data=False,
                )
            self._rms_window_ms = win_ms
            self._detector.configure(
                sample_rate=self._sample_rate,
                mode=self._active_detect_mode(),
                rms_window_ms=self._rms_window_ms,
            )
            return super().set_parameter(GateParamKeys.RMS_WINDOW_MS, win_ms)

        if param_name == GateParamKeys.AUTO_FLOOR_MARGIN:
            parsed_af = DspValueValidator.parse_bool(value, GateConstants.MSG_INVALID_BOOL)
            flag_af = parsed_af.get_data()
            if parsed_af.is_err() or flag_af is None:
                return ServiceResult.err(
                    parsed_af.get_message(),
                    code=parsed_af.get_code(),
                    data=False,
                )
            self._auto_floor_margin = flag_af
            return super().set_parameter(GateParamKeys.AUTO_FLOOR_MARGIN, flag_af)

        return super().set_parameter(param_name, value)

    def clear_parameters(self) -> bool:
        """Reset all gate parameters and internal engines back to defaults before hydration."""
        res = super().clear_parameters()
        self._init_default_parameters()
        self._sidechain_filter.reset()
        self._floor_tracker.reset()
        self._detector.reset()
        self._state_machine.reset()
        self._pending_cal_persist = None
        return res

    def reset(self) -> bool:
        """Reset sidechain filter, floor tracker, detector integrator, and 5-state machine."""
        super().reset()
        self._sidechain_filter.reset()
        self._floor_tracker.reset()
        self._detector.reset()
        self._state_machine.reset()
        self._pending_cal_persist = None
        return True

    def create_audition_clone(self) -> AudioNode:
        """Create an isolated shadow clone for AuditionShadowPool."""
        clone = NoiseGateNode(
            node_id=self._node_id,
            name=self._name,
            sample_rate=self._sample_rate,
            implementation_status=self._implementation_status,
        )
        clone.sync_from(self)
        return clone

    def _process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Sanitize input, filter sidechain, track floor, run 5-state hysteresis gate, and emit telemetry."""
        n = int(audio_buffer.shape[0])
        if n <= 0:
            return audio_buffer

        self._ensure_scratch_capacity(n)
        DspUnitConverter.sanitize_into(audio_buffer, self._sanitized_buf)
        self._sidechain_filter.process_into(self._sanitized_buf, self._sc_buf, n)

        peak_env_db = self._detector.detect_dbfs_into(
            self._sc_buf,
            self._env_db_buf,
            n,
        )
        amb_floor_db = self._floor_tracker.update_block(self._env_db_buf, n)

        calibrated_pair = self._floor_tracker.consume_calibrated_thresholds()
        if calibrated_pair is not None:
            open_cal, close_cal = calibrated_pair
            self._thresh_db = open_cal
            self._close_thresh_db = close_cal
            self._parameters[GateParamKeys.THRESH] = open_cal
            self._parameters[GateParamKeys.CLOSE_THRESH] = close_cal
            self._param_version += 1
            self._pending_cal_persist = (open_cal, close_cal)

        open_eff, close_eff = self._floor_tracker.compute_effective_thresholds(
            self._thresh_db,
            self.get_effective_close_thresh_db(),
            self._auto_floor_margin,
        )
        end_state = self._state_machine.compute_gain_envelope(
            self._env_db_buf,
            open_eff,
            close_eff,
            self._gain_buf,
            n,
        )

        # Multiply envelope onto FULL-BAND _sanitized_buf (never attenuated sidechain)
        np.multiply(
            self._sanitized_buf[:n],
            self._gain_buf[:n],
            out=self._out_buf[:n],
        )

        gain_linear = self._state_machine.get_current_gain()
        gain_db = DspUnitConverter.linear_to_db(gain_linear, floor_db=DspBaseConstants.SILENCE_DBFS)
        gain_reduction_db = max(GateConstants.ZERO_FLOAT, -gain_db)
        hold_rem_ms = (
            float(self._state_machine.get_hold_remaining_samples())
            * GateConstants.MS_PER_SEC
            / float(self._sample_rate)
        )

        self._telemetry.set_custom_metric(GateTelemetryKeys.GATE_STATE, end_state.value)
        self._telemetry.set_custom_metric(
            GateTelemetryKeys.INPUT_ENV_DBFS,
            round(peak_env_db, 2),
        )
        self._telemetry.set_custom_metric(
            GateTelemetryKeys.GAIN_LINEAR,
            round(gain_linear, 6),
        )
        self._telemetry.set_custom_metric(
            GateTelemetryKeys.GAIN_REDUCTION_DB,
            round(gain_reduction_db, 2),
        )
        self._telemetry.set_custom_metric(
            GateTelemetryKeys.OPEN_THRESH_DB,
            self._thresh_db,
        )
        self._telemetry.set_custom_metric(
            GateTelemetryKeys.CLOSE_THRESH_DB,
            self.get_effective_close_thresh_db(),
        )
        self._telemetry.set_custom_metric(
            GateTelemetryKeys.DETECT_MODE,
            self._active_detect_mode().value,
        )
        self._telemetry.set_custom_metric(
            GateTelemetryKeys.HOLD_REMAINING_MS,
            round(hold_rem_ms, 2),
        )
        self._telemetry.set_custom_metric(
            GateTelemetryKeys.IS_OPEN,
            self._state_machine.is_open(),
        )
        self._telemetry.set_custom_metric(
            GateTelemetryKeys.AMBIENT_FLOOR_DBFS,
            round(amb_floor_db, 2),
        )
        self._telemetry.set_custom_metric(
            GateTelemetryKeys.EFFECTIVE_OPEN_THRESH_DB,
            round(open_eff, 2),
        )
        self._telemetry.set_custom_metric(
            GateTelemetryKeys.EFFECTIVE_CLOSE_THRESH_DB,
            round(close_eff, 2),
        )
        self._telemetry.set_custom_metric(
            GateTelemetryKeys.IS_CALIBRATING,
            self._floor_tracker.is_calibrating(),
        )
        self._telemetry.set_custom_metric(
            GateTelemetryKeys.SIDECHAIN_ENABLED,
            self._sidechain_enabled,
        )
        return self._out_buf[:n]


__all__ = [
    "GateState",
    "GateDetectMode",
    "GateConstants",
    "GateParamKeys",
    "GateTelemetryKeys",
    "GatePresetCatalog",
    "GateSidechainFilter",
    "AmbientNoiseFloorTracker",
    "GateLevelDetector",
    "NoiseGateStateMachine",
    "NoiseGateNode",
]
