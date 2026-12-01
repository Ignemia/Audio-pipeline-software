"""Real-time Noise Gate DSP node with 5-state hysteresis machine (Milestone 11, Task 11-001A)."""

from enum import Enum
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
    DEFAULT_THRESH_DB: float = -42.0
    DEFAULT_CLOSE_THRESH_DB: float = -48.0
    BASIC_HYSTERESIS_DB: float = 6.0
    MIN_ATTACK_MS: float = 0.5
    MAX_ATTACK_MS: float = 50.0
    DEFAULT_ATTACK_MS: float = 2.0
    MIN_HOLD_MS: float = 0.0
    MAX_HOLD_MS: float = 500.0
    DEFAULT_HOLD_MS: float = 60.0
    MIN_RELEASE_MS: float = 10.0
    MAX_RELEASE_MS: float = 1000.0
    DEFAULT_RELEASE_MS: float = 120.0
    MIN_FLOOR_DB: float = -96.0
    MAX_FLOOR_DB: float = 0.0
    DEFAULT_FLOOR_DB: float = -80.0
    MUTE_SNAP_DB: float = -96.0
    RMS_WINDOW_MS: float = 5.0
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


class GateParamKeys:
    """Canonical parameter keys matching mockup JSON state."""

    THRESH: str = "thresh"
    CLOSE_THRESH: str = "closeThresh"
    ATTACK: str = "attack"
    HOLD: str = "hold"
    RELEASE: str = "release"
    FLOOR: str = "floor"
    DETECT_MODE: str = "detectMode"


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


class GatePresetCatalog:
    """Five canonical Noise Gate presets matching UI preset chips."""

    PRESETS: ClassVar[dict[str, dict[str, object]]] = {
        "close_quiet": {
            GateParamKeys.THRESH: -42.0,
            GateParamKeys.CLOSE_THRESH: -48.0,
            GateParamKeys.ATTACK: 2.0,
            GateParamKeys.HOLD: 60.0,
            GateParamKeys.RELEASE: 120.0,
            GateParamKeys.FLOOR: -75.0,
        },
        "close_noisy": {
            GateParamKeys.THRESH: -36.0,
            GateParamKeys.CLOSE_THRESH: -44.0,
            GateParamKeys.ATTACK: 1.5,
            GateParamKeys.HOLD: 40.0,
            GateParamKeys.RELEASE: 90.0,
            GateParamKeys.FLOOR: -85.0,
        },
        "close_construction": {
            GateParamKeys.THRESH: -32.0,
            GateParamKeys.CLOSE_THRESH: -40.0,
            GateParamKeys.ATTACK: 1.5,
            GateParamKeys.HOLD: 30.0,
            GateParamKeys.RELEASE: 75.0,
            GateParamKeys.FLOOR: -90.0,
        },
        "far_quiet": {
            GateParamKeys.THRESH: -48.0,
            GateParamKeys.CLOSE_THRESH: -54.0,
            GateParamKeys.ATTACK: 2.0,
            GateParamKeys.HOLD: 80.0,
            GateParamKeys.RELEASE: 140.0,
            GateParamKeys.FLOOR: -65.0,
        },
        "far_noisy": {
            GateParamKeys.THRESH: -40.0,
            GateParamKeys.CLOSE_THRESH: -48.0,
            GateParamKeys.ATTACK: 1.8,
            GateParamKeys.HOLD: 60.0,
            GateParamKeys.RELEASE: 100.0,
            GateParamKeys.FLOOR: -80.0,
        },
    }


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

    def reset(self) -> bool:
        """Clear RMS power integrator state."""
        self._zi.fill(GateConstants.ZERO_FLOAT)
        return True

    def detect_dbfs_into(
        self,
        samples: np.ndarray,
        out_db: np.ndarray,
        count: int,
    ) -> float:
        """Compute per-sample level in dBFS into out_db[:count] and return block peak dBFS."""
        if count <= 0:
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
    """Real-time vocal Noise Gate with dual-threshold hysteresis and RMS/Peak sidechain."""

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
        self._batch_preserves_close_thresh: bool = False

        self._detector: GateLevelDetector = GateLevelDetector(
            sample_rate=sample_rate,
            mode=GateDetectMode.RMS,
            rms_window_ms=GateConstants.RMS_WINDOW_MS,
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
        self._reconfigure_engines()
        self._parameters[GateParamKeys.THRESH] = self._thresh_db
        self._parameters[GateParamKeys.CLOSE_THRESH] = self._close_thresh_db
        self._parameters[GateParamKeys.ATTACK] = self._attack_ms
        self._parameters[GateParamKeys.HOLD] = self._hold_ms
        self._parameters[GateParamKeys.RELEASE] = self._release_ms
        self._parameters[GateParamKeys.FLOOR] = self._floor_db
        self._parameters[GateParamKeys.DETECT_MODE] = self._detect_mode.value
        return True

    def _active_detect_mode(self) -> GateDetectMode:
        """Return RMS in BASIC mode or configured detect_mode in ADVANCED mode."""
        if self._config_mode == NodeConfigMode.BASIC:
            return GateDetectMode.RMS
        return self._detect_mode

    def _reconfigure_engines(self) -> bool:
        """Sync detector and state machine with current parameters and sample rate."""
        self._detector.configure(
            sample_rate=self._sample_rate,
            mode=self._active_detect_mode(),
            rms_window_ms=GateConstants.RMS_WINDOW_MS,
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
            self._env_db_buf = np.zeros(block_len, dtype=np.float32)
            self._gain_buf = np.zeros(block_len, dtype=np.float32)
            self._out_buf = np.zeros(block_len, dtype=np.float32)
        return True

    def get_effective_close_thresh_db(self) -> float:
        """Return active close threshold clamped so close_thresh <= open_thresh."""
        return min(self._thresh_db, self._close_thresh_db)

    def get_gate_state(self) -> GateState:
        """Return current 5-state machine phase."""
        return self._state_machine.get_state()

    def set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Reconfigure detector and ballistics cleanly when sample rate changes."""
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
            rms_window_ms=GateConstants.RMS_WINDOW_MS,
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
        """Validate and apply Noise Gate parameters with Basic-mode hysteresis tracking."""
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
                rms_window_ms=GateConstants.RMS_WINDOW_MS,
            )
            return super().set_parameter(GateParamKeys.DETECT_MODE, parsed_mode.value)

        return super().set_parameter(param_name, value)

    def clear_parameters(self) -> bool:
        """Reset all gate parameters and internal engines back to defaults before hydration."""
        res = super().clear_parameters()
        self._init_default_parameters()
        self._detector.reset()
        self._state_machine.reset()
        return res

    def reset(self) -> bool:
        """Reset detector integrator, 5-state machine, and telemetry timing."""
        super().reset()
        self._detector.reset()
        self._state_machine.reset()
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
        """Sanitize input, detect level, run 5-state hysteresis gate, multiply, and emit telemetry."""
        n = int(audio_buffer.shape[0])
        if n <= 0:
            return audio_buffer

        self._ensure_scratch_capacity(n)
        DspUnitConverter.sanitize_into(audio_buffer, self._sanitized_buf)

        peak_env_db = self._detector.detect_dbfs_into(
            self._sanitized_buf,
            self._env_db_buf,
            n,
        )
        close_eff = self.get_effective_close_thresh_db()
        end_state = self._state_machine.compute_gain_envelope(
            self._env_db_buf,
            self._thresh_db,
            close_eff,
            self._gain_buf,
            n,
        )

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
            close_eff,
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
        return self._out_buf[:n]


__all__ = [
    "GateState",
    "GateDetectMode",
    "GateConstants",
    "GateParamKeys",
    "GateTelemetryKeys",
    "GatePresetCatalog",
    "GateLevelDetector",
    "NoiseGateStateMachine",
    "NoiseGateNode",
]
