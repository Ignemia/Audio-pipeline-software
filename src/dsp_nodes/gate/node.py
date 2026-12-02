"""Real-time Noise Gate DSP node with voice-band sidechain & stationarity floor tracker (Tasks 11-001A & 11-002A).

Grounded in docs/dsp_research/noise_gate.md (Giannoulis/Massberg/Reiss 2012, Zölzer DAFX 2011,
Reiss & McPherson 2014, Martin 2001 Minimum Statistics, ITU-T P.340, and FabFilter Pro-G).
"""

import numpy as np

from src.dsp_math import ScratchBuffer
from src.dsp_math import DspConstants
from src.dsp_core import NodeIds
from src.dsp_core import CalibrationResult, ICalibratable
from src.dsp_core import (
    AudioNode,
    DspBaseConstants,
    NodeConfigMode,
    NodeImplementationStatus,
    ServiceResult,
    StatusCode,
)
from src.dsp_math import (
    DspUnitConverter,
    DspValueValidator,
)
from src.dsp_nodes.gate.modes import GateState
from src.dsp_nodes.gate.modes import GateDetectMode
from src.dsp_nodes.gate.constants import GateConstants
from src.dsp_nodes.gate.keys import GateParamKeys
from src.dsp_nodes.gate.keys import GateTelemetryKeys
from src.dsp_nodes.gate.gate_sidechain_filter import GateSidechainFilter
from src.dsp_nodes.gate.ambient_noise_floor_tracker import AmbientNoiseFloorTracker
from src.dsp_nodes.gate.gate_level_detector import GateLevelDetector
from src.dsp_nodes.gate.noise_gate_state_machine import NoiseGateStateMachine


class NoiseGateNode(AudioNode, ICalibratable):
    """Real-time vocal Noise Gate with voice-band sidechain, stationarity floor guard & 5-state FSM."""

    def __init__(
        self,
        node_id: str = NodeIds.GATE,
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
        self._sanitized_buf = ScratchBuffer.ensure(self._sanitized_buf, block_len)
        self._sc_buf = ScratchBuffer.ensure(self._sc_buf, block_len)
        self._env_db_buf = ScratchBuffer.ensure(self._env_db_buf, block_len)
        self._gain_buf = ScratchBuffer.ensure(self._gain_buf, block_len)
        self._out_buf = ScratchBuffer.ensure(self._out_buf, block_len)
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

    def start_calibration(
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

    def consume_calibration_result(self) -> CalibrationResult | None:
        """Return and clear newly calibrated thresholds, keyed by this node's own parameter names."""
        res = self._pending_cal_persist
        if res is None:
            return None
        self._pending_cal_persist = None
        return CalibrationResult({GateParamKeys.THRESH: res[0], GateParamKeys.CLOSE_THRESH: res[1]})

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
        return self._clone_by_construction()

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
        gain_reduction_db = max(DspConstants.ZERO, -gain_db)
        hold_rem_ms = (
            float(self._state_machine.get_hold_remaining_samples())
            * DspConstants.MS_PER_SEC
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
