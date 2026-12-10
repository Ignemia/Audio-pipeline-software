"""Real-time Noise Gate DSP node with voice-band sidechain & stationarity floor tracker."""

import numpy as np

from src.dsp_core import (
    AudioNode,
    CalibrationResult,
    DspBaseConstants,
    DspEventCode,
    DspLog,
    ICalibratable,
    NodeConfigMode,
    NodeIds,
    NodeImplementationStatus,
    ServiceResult,
    StatusCode,
)
from src.dsp_math import CircularDelayLine, DspValueValidator, ScratchBuffer
from src.dsp_nodes.gate.ambient_noise_floor_tracker import AmbientNoiseFloorTracker
from src.dsp_nodes.gate.enums import GateDetectMode, GateState
from src.dsp_nodes.gate.gate_constants import GateConstants
from src.dsp_nodes.gate.gate_level_detector import GateLevelDetector
from src.dsp_nodes.gate.gate_param_keys import GateParamKeys
from src.dsp_nodes.gate.gate_parameter_config import GateParameterConfig
from src.dsp_nodes.gate.gate_sidechain_filter import GateSidechainFilter
from src.dsp_nodes.gate.gate_telemetry_keys import GateTelemetryKeys
from src.dsp_nodes.gate.noise_gate_node.dsp import Gate_Reconfigure_Engines, Gate_Run_Block
from src.dsp_nodes.gate.noise_gate_node.utils import (
    Gate_Batch_Preserves_Close_Thresh,
    Gate_Parse_Float_Param,
)
from src.dsp_nodes.gate.noise_gate_state_machine import NoiseGateStateMachine


class NoiseGateNode(AudioNode, ICalibratable):
    """Real-time vocal Noise Gate with voice-band sidechain, floor guard, and 5-state FSM."""

    def __init__(
        self,
        node_id: str = NodeIds.GATE,
        name: str = GateConstants.DEFAULT_NAME,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
    ) -> None:
        """Initialize NoiseGateNode engines, scratch buffers, and default parameters."""
        try:
            super().__init__(
                node_id=node_id,
                name=name,
                sample_rate=sample_rate,
                implementation_status=implementation_status,
            )
            self.__m_cfg: GateParameterConfig = GateParameterConfig()
            self.__m_batch_preserves_close_thresh: bool = False
            self.__m_pending_cal_persist: tuple[float, float] | None = None

            self.__m_sidechain_filter: GateSidechainFilter = GateSidechainFilter(
                sample_rate=sample_rate,
                enabled=self.__m_cfg.m_sidechain_enabled,
                hpf_hz=self.__m_cfg.m_sidechain_hpf_hz,
                lpf_hz=self.__m_cfg.m_sidechain_lpf_hz,
            )
            self.__m_floor_tracker: AmbientNoiseFloorTracker = AmbientNoiseFloorTracker(
                sample_rate=sample_rate
            )
            self.__m_detector: GateLevelDetector = GateLevelDetector(
                sample_rate=sample_rate,
                mode=GateDetectMode.RMS,
                rms_window_ms=self.__m_cfg.m_rms_window_ms,
            )
            self.__m_state_machine: NoiseGateStateMachine = NoiseGateStateMachine(
                sample_rate=sample_rate,
                attack_ms=self.__m_cfg.m_attack_ms,
                hold_ms=self.__m_cfg.m_hold_ms,
                release_ms=self.__m_cfg.m_release_ms,
                floor_db=self.__m_cfg.m_floor_db,
            )
            cap = GateConstants.INITIAL_SCRATCH_CAPACITY
            self.__m_sanitized_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
            self.__m_sc_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
            self.__m_env_db_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
            self.__m_gain_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
            self.__m_out_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
            self.__m_delayed_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
            self.__m_delay_line: CircularDelayLine = CircularDelayLine(
                NoiseGateNode.c_MaxDelaySamples(sample_rate)
            )
            self.__m_delay_samples: int = 0
            self.__m_latency_published: bool = False
            if not self.__m_init_default_parameters():
                raise RuntimeError("Failed initializing NoiseGateNode default parameters")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing NoiseGateNode: {exc}") from exc
        finally:
            pass

    def __m_init_default_parameters(self) -> bool:
        """Populate canonical default parameter map and reconfigure internal engines."""
        try:
            self.__m_cfg.m_restore_defaults(self.m_parameters)
            return self.__m_reconfigure_engines()
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_MaxDelaySamples(sample_rate: int) -> int:
        """Delay-line capacity covering MAX_LOOKAHEAD_MS at sample_rate."""
        try:
            return max(1, round(GateConstants.MAX_LOOKAHEAD_MS * float(sample_rate) / 1000.0))
        except Exception:
            return 1
        finally:
            pass

    def __m_sync_lookahead(self) -> bool:
        """Recompute D; a changed D restarts the delay line from silence."""
        try:
            new_d = self.__m_cfg.m_get_lookahead_samples(self.m_sample_rate)
            if new_d != self.__m_delay_samples:
                self.__m_delay_line.m_reset()
                self.__m_delay_samples = new_d
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_latency_samples(self) -> int:
        """Return the look-ahead delay D added to the audio path in samples."""
        try:
            return self.__m_delay_samples
        except Exception:
            return 0
        finally:
            pass

    def __m_reconfigure_engines(self) -> bool:
        """Sync sidechain filter, floor tracker, detector, state machine and look-ahead."""
        try:
            self.__m_sync_lookahead()
            return Gate_Reconfigure_Engines(
                self.m_sample_rate,
                self.__m_sidechain_filter,
                self.__m_floor_tracker,
                self.__m_detector,
                self.__m_state_machine,
                self.__m_cfg.m_sidechain_enabled,
                self.__m_cfg.m_sidechain_hpf_hz,
                self.__m_cfg.m_sidechain_lpf_hz,
                self.__m_cfg.m_active_detect_mode(self.m_config_mode),
                self.__m_cfg.m_rms_window_ms,
                self.__m_cfg.m_attack_ms,
                self.__m_cfg.m_get_effective_hold_ms(),
                self.__m_cfg.m_release_ms,
                self.__m_cfg.m_floor_db,
            )
        except Exception:
            return False
        finally:
            pass

    def __m_ensure_scratch_capacity(self, block_len: int) -> bool:
        """Grow pre-allocated scratch buffers only when block length exceeds capacity."""
        try:
            self.__m_sanitized_buf = ScratchBuffer.s_Ensure(self.__m_sanitized_buf, block_len)
            self.__m_sc_buf = ScratchBuffer.s_Ensure(self.__m_sc_buf, block_len)
            self.__m_env_db_buf = ScratchBuffer.s_Ensure(self.__m_env_db_buf, block_len)
            self.__m_gain_buf = ScratchBuffer.s_Ensure(self.__m_gain_buf, block_len)
            self.__m_out_buf = ScratchBuffer.s_Ensure(self.__m_out_buf, block_len)
            self.__m_delayed_buf = ScratchBuffer.s_Ensure(self.__m_delayed_buf, block_len)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_sidechain_filter(self) -> GateSidechainFilter:
        """Return backing GateSidechainFilter instance."""
        try:
            return self.__m_sidechain_filter
        except Exception as exc:
            raise RuntimeError(f"Failed accessing GateSidechainFilter: {exc}") from exc
        finally:
            pass

    def m_get_floor_tracker(self) -> AmbientNoiseFloorTracker:
        """Return backing AmbientNoiseFloorTracker instance."""
        try:
            return self.__m_floor_tracker
        except Exception as exc:
            raise RuntimeError(f"Failed accessing AmbientNoiseFloorTracker: {exc}") from exc
        finally:
            pass

    def m_get_detector(self) -> GateLevelDetector:
        """Return backing GateLevelDetector instance."""
        try:
            return self.__m_detector
        except Exception as exc:
            raise RuntimeError(f"Failed accessing GateLevelDetector: {exc}") from exc
        finally:
            pass

    def m_get_state_machine(self) -> NoiseGateStateMachine:
        """Return backing NoiseGateStateMachine instance."""
        try:
            return self.__m_state_machine
        except Exception as exc:
            raise RuntimeError(f"Failed accessing NoiseGateStateMachine: {exc}") from exc
        finally:
            pass

    def m_get_effective_close_thresh_db(self) -> float:
        """Return active close threshold clamped so close_thresh <= open_thresh."""
        try:
            return self.__m_cfg.m_get_effective_close_thresh_db()
        except Exception:
            return self.__m_cfg.m_close_thresh_db
        finally:
            pass

    def m_get_effective_thresholds_db(self) -> tuple[float, float]:
        """Return active open/close thresholds with optional stationarity floor guard."""
        try:
            return self.__m_floor_tracker.m_compute_effective_thresholds(
                self.__m_cfg.m_thresh_db,
                self.m_get_effective_close_thresh_db(),
                self.__m_cfg.m_auto_floor_margin,
            )
        except Exception:
            return (self.__m_cfg.m_thresh_db, self.m_get_effective_close_thresh_db())
        finally:
            pass

    def m_get_gate_state(self) -> GateState:
        """Return current 5-state machine phase."""
        try:
            return self.__m_state_machine.m_get_state()
        except Exception:
            return GateState.CLOSED
        finally:
            pass

    def m_start_calibration(
        self,
        duration_ms: float = GateConstants.CAL_DEFAULT_MS,
    ) -> ServiceResult[bool]:
        """Validate duration_ms and trigger non-blocking 1.5 s ambient floor calibration."""
        try:
            parsed = DspValueValidator.s_ParseFiniteFloat(
                duration_ms,
                GateConstants.CAL_MIN_MS,
                GateConstants.CAL_MAX_MS,
                GateConstants.MSG_INVALID_CAL_DURATION,
            )
            dur = parsed.m_get_data()
            if parsed.m_is_err() or dur is None:
                return ServiceResult.s_Err(
                    parsed.m_get_message(), code=parsed.m_get_code(), data=False
                )
            self.__m_pending_cal_persist = None
            self.__m_floor_tracker.m_start_calibration(dur)
            return ServiceResult.s_Ok(True, GateConstants.MSG_CAL_STARTED)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Failed starting calibration: {exc}", code=StatusCode.ERROR, data=False
            )
        finally:
            pass

    def m_consume_calibration_result(self) -> CalibrationResult | None:
        """Return and clear newly calibrated thresholds keyed by this node's param names."""
        try:
            res = self.__m_pending_cal_persist
            if res is None:
                return None
            self.__m_pending_cal_persist = None
            return CalibrationResult(
                {GateParamKeys.THRESH: res[0], GateParamKeys.CLOSE_THRESH: res[1]}
            )
        except Exception:
            return None
        finally:
            pass

    def m_set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Reconfigure sidechain, floor tracker, detector, and ballistics cleanly."""
        try:
            res = super().m_set_sample_rate(sample_rate)
            if res.m_is_ok():
                self.__m_delay_line.m_configure(NoiseGateNode.c_MaxDelaySamples(self.m_sample_rate))
                self.__m_delay_samples = 0
                self.__m_reconfigure_engines()
            return res
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Sample rate update failed: {exc}", code=StatusCode.ERROR, data=False
            )
        finally:
            pass

    def m_set_config_mode(self, mode: NodeConfigMode) -> bool:
        """Update Basic/Advanced mode and reconfigure active detector mode."""
        try:
            res = super().m_set_config_mode(mode)
            self.__m_detector.m_configure(
                sample_rate=self.m_sample_rate,
                mode=self.__m_cfg.m_active_detect_mode(self.m_config_mode),
                rms_window_ms=self.__m_cfg.m_rms_window_ms,
            )
            return res
        except Exception:
            return False
        finally:
            pass

    def m_apply_parameter_batch(
        self,
        params: dict[str, object],
        enabled: bool | None = None,
        mode: NodeConfigMode | None = None,
    ) -> ServiceResult[bool]:
        """Atomically apply batch while preserving explicit preset closeThresh <= thresh."""
        prev_flag = self.__m_batch_preserves_close_thresh
        try:
            self.__m_batch_preserves_close_thresh = Gate_Batch_Preserves_Close_Thresh(params)
            return super().m_apply_parameter_batch(params=params, enabled=enabled, mode=mode)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Gate batch update failed: {exc}", code=StatusCode.ERROR, data=False
            )
        finally:
            self.__m_batch_preserves_close_thresh = prev_flag

    def m_set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Validate and apply all Basic/Advanced Noise Gate and sidechain parameters."""
        try:
            if param_name == GateParamKeys.DETECT_MODE:
                parsed_mode = GateDetectMode.try_from_str(value)
                if parsed_mode is None:
                    return ServiceResult.s_Err(
                        GateConstants.MSG_INVALID_DETECT_MODE,
                        code=StatusCode.INVALID_PARAMETER,
                        data=False,
                    )
                self.__m_cfg.m_detect_mode = parsed_mode
                self.__m_reconfigure_engines()
                return super().m_set_parameter(GateParamKeys.DETECT_MODE, parsed_mode.value)
            if param_name in (GateParamKeys.SIDECHAIN_ENABLED, GateParamKeys.AUTO_FLOOR_MARGIN):
                parsed_b = DspValueValidator.s_ParseBool(value, GateConstants.MSG_INVALID_BOOL)
                flag = parsed_b.m_get_data()
                if parsed_b.m_is_err() or flag is None:
                    return ServiceResult.s_Err(
                        parsed_b.m_get_message(), code=parsed_b.m_get_code(), data=False
                    )
                if param_name == GateParamKeys.SIDECHAIN_ENABLED:
                    self.__m_cfg.m_sidechain_enabled = flag
                    self.__m_reconfigure_engines()
                else:
                    self.__m_cfg.m_auto_floor_margin = flag
                return super().m_set_parameter(param_name, flag)
            if param_name in (
                GateParamKeys.THRESH,
                GateParamKeys.CLOSE_THRESH,
                GateParamKeys.ATTACK,
                GateParamKeys.HOLD,
                GateParamKeys.RELEASE,
                GateParamKeys.FLOOR,
                GateParamKeys.SIDECHAIN_HPF_HZ,
                GateParamKeys.SIDECHAIN_LPF_HZ,
                GateParamKeys.RMS_WINDOW_MS,
                GateParamKeys.LOOKAHEAD_MS,
            ):
                parsed = Gate_Parse_Float_Param(param_name, value)
                numeric = parsed.m_get_data()
                if parsed.m_is_err() or numeric is None:
                    return ServiceResult.s_Err(
                        parsed.m_get_message(), code=parsed.m_get_code(), data=False
                    )
                if self.__m_cfg.m_apply_float_param(
                    param_name,
                    numeric,
                    self.m_config_mode,
                    self.__m_batch_preserves_close_thresh,
                    self.m_parameters,
                ):
                    self.__m_reconfigure_engines()
                return super().m_set_parameter(param_name, numeric)
            return super().m_set_parameter(param_name, value)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Failed setting NoiseGate parameter: {exc}", code=StatusCode.ERROR, data=False
            )
        finally:
            pass

    def m_clear_parameters(self) -> bool:
        """Reset all gate parameters and internal engines back to defaults before hydration."""
        try:
            res = super().m_clear_parameters()
            self.__m_init_default_parameters()
            self.m_reset()
            return res
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Reset sidechain filter, floor tracker, detector integrator, and 5-state machine."""
        try:
            super().m_reset()
            self.__m_sidechain_filter.m_reset()
            self.__m_floor_tracker.m_reset()
            self.__m_detector.m_reset()
            self.__m_state_machine.m_reset()
            self.__m_delay_line.m_reset()
            self.__m_pending_cal_persist = None
            return True
        except Exception:
            return False
        finally:
            pass

    def m_create_audition_clone(self) -> AudioNode:
        """Create an isolated shadow clone for AuditionShadowPool."""
        try:
            return self.m_clone_by_construction()
        except Exception as exc:
            raise RuntimeError(f"Failed cloning NoiseGateNode: {exc}") from exc
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Sanitize input, filter sidechain, track floor, run gate FSM, and emit telemetry."""
        try:
            n = int(audio_buffer.shape[0])
            if n <= 0 or not self.__m_ensure_scratch_capacity(n):
                return audio_buffer
            was_open = self.__m_state_machine.m_is_open()
            calibrated_pair = Gate_Run_Block(
                audio_buffer,
                self.__m_sanitized_buf,
                self.__m_sc_buf,
                self.__m_env_db_buf,
                self.__m_gain_buf,
                self.__m_out_buf,
                self.__m_sidechain_filter,
                self.__m_detector,
                self.__m_floor_tracker,
                self.__m_state_machine,
                self.m_telemetry,
                self.__m_cfg.m_thresh_db,
                self.m_get_effective_close_thresh_db(),
                self.__m_cfg.m_auto_floor_margin,
                self.__m_cfg.m_active_detect_mode(self.m_config_mode),
                self.m_sample_rate,
                self.__m_cfg.m_sidechain_enabled,
                self.__m_delay_line,
                self.__m_delayed_buf,
                self.__m_delay_samples,
            )
            is_open = self.__m_state_machine.m_is_open()
            if is_open != was_open:
                DspLog.s_RtEvent(
                    DspEventCode.GATE_OPENED if is_open else DspEventCode.GATE_CLOSED,
                    self.m_log_slot,
                    float(self.__m_env_db_buf[n - 1]),
                    self.__m_cfg.m_thresh_db,
                )
            if self.__m_delay_samples > 0 or self.__m_latency_published:
                # Published only once a look-ahead was set: D = 0 keeps the telemetry key set
                # (and golden vectors) identical to the gate without look-ahead.
                self.m_telemetry.m_set_custom_metric(
                    GateTelemetryKeys.LATENCY_SAMPLES, self.__m_delay_samples
                )
                self.__m_latency_published = True
            if calibrated_pair is not None:
                self.__m_cfg.m_thresh_db = calibrated_pair[0]
                self.__m_cfg.m_close_thresh_db = calibrated_pair[1]
                self.m_parameters[GateParamKeys.THRESH] = calibrated_pair[0]
                self.m_parameters[GateParamKeys.CLOSE_THRESH] = calibrated_pair[1]
                self.m_bump_param_version()
                self.__m_pending_cal_persist = calibrated_pair
            return self.__m_out_buf[:n]
        except Exception as exc:
            raise RuntimeError(f"NoiseGateNode processing failed: {exc}") from exc
        finally:
            pass
