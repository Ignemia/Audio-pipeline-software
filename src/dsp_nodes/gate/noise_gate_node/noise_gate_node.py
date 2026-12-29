"""Real-time Noise Gate DSP node with voice-band sidechain & stationarity floor tracker."""

import numpy as np

from src.dsp_core import (
    AudioNode,
    CalibrationResult,
    DspBaseConstants,
    DspEventCode,
    DspLog,
    ICalibratable,
    ILatencyReportingNode,
    NodeConfigMode,
    NodeIds,
    NodeImplementationStatus,
    ServiceResult,
    StatusCode,
)
from src.dsp_math import (
    BypassCrossfader,
    CircularDelayLine,
    DspUnitConverter,
    DspValueValidator,
)
from src.dsp_nodes.gate.ambient_noise_floor_tracker import AmbientNoiseFloorTracker
from src.dsp_nodes.gate.enums import GateDetectMode, GateState
from src.dsp_nodes.gate.gate_constants import GateConstants
from src.dsp_nodes.gate.gate_level_detector import GateLevelDetector
from src.dsp_nodes.gate.gate_param_keys import GateParamKeys
from src.dsp_nodes.gate.gate_parameter_config import GateParameterConfig
from src.dsp_nodes.gate.gate_scratch_bank import GateScratchBank
from src.dsp_nodes.gate.gate_sidechain_filter import GateSidechainFilter
from src.dsp_nodes.gate.gate_telemetry_keys import GateTelemetryKeys
from src.dsp_nodes.gate.noise_gate_node.dsp import Gate_Reconfigure_Engines, Gate_Run_Block
from src.dsp_nodes.gate.noise_gate_node.utils import (
    Gate_Parse_Param,
    Gate_Publish_Idle_Telemetry,
)
from src.dsp_nodes.gate.noise_gate_state_machine import NoiseGateStateMachine
from src.dsp_nodes.gate.room_noise_calibrator import RoomNoiseCalibrator


class NoiseGateNode(AudioNode, ICalibratable, ILatencyReportingNode):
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
            if not self.m_install_bypass_transition(BypassCrossfader(sample_rate)):
                raise RuntimeError(GateConstants.MSG_SETUP_FAILED)
            self.__m_cfg: GateParameterConfig = GateParameterConfig()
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
            self.__m_calibrator: RoomNoiseCalibrator = RoomNoiseCalibrator(sample_rate)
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
            self.__m_bank: GateScratchBank = GateScratchBank(cap)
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
            longest = GateConstants.MAX_LOOKAHEAD_MS
            return max(1, DspUnitConverter.s_MsToSamples(longest, sample_rate))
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
            synced = self.__m_sync_lookahead()
            configured = Gate_Reconfigure_Engines(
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
            return self.__m_calibrator.m_configure(self.m_sample_rate) and synced and configured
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

    def m_get_gate_state(self) -> GateState:
        """Return current 5-state machine phase."""
        try:
            return self.__m_state_machine.m_get_state()
        except Exception:
            return GateState.CLOSED
        finally:
            pass

    def m_get_default_calibration_ms(self) -> float:
        """Return how long a calibration measures when the caller names no length."""
        try:
            return GateConstants.CAL_DEFAULT_MS
        except Exception:
            return 0.0
        finally:
            pass

    def m_start_calibration(
        self,
        duration_ms: float = GateConstants.CAL_DEFAULT_MS,
    ) -> ServiceResult[bool]:
        """Validate duration_ms and trigger non-blocking ambient floor calibration."""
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
            if not self.__m_calibrator.m_start(dur):
                return ServiceResult.s_Err(
                    GateConstants.MSG_CAL_REFUSED, code=StatusCode.ERROR, data=False
                )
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
            open_db, close_db = res
            return CalibrationResult(
                {GateParamKeys.THRESH: open_db, GateParamKeys.CLOSE_THRESH: close_db}
            )
        except Exception:
            return None
        finally:
            pass

    def m_set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Reconfigure sidechain, floor tracker, detector, and ballistics."""
        try:
            res = super().m_set_sample_rate(sample_rate)
            if res.m_is_err():
                return res
            longest = NoiseGateNode.c_MaxDelaySamples(self.m_sample_rate)
            resized = self.__m_delay_line.m_configure(longest)
            self.__m_delay_samples = 0
            if not (self.__m_reconfigure_engines() and resized):
                return ServiceResult.s_Err(
                    GateConstants.MSG_SETUP_FAILED, code=StatusCode.ERROR, data=False
                )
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
            configured = self.__m_detector.m_configure(
                sample_rate=self.m_sample_rate,
                mode=self.__m_cfg.m_active_detect_mode(self.m_config_mode),
                rms_window_ms=self.__m_cfg.m_rms_window_ms,
            )
            return configured and res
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
        """Apply a batch with thresh first, so its closeThresh wins over the Basic hysteresis."""
        try:
            if GateParamKeys.THRESH in params:
                params = {GateParamKeys.THRESH: params[GateParamKeys.THRESH], **params}
            return super().m_apply_parameter_batch(params=params, enabled=enabled, mode=mode)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Gate batch update failed: {exc}", code=StatusCode.ERROR, data=False
            )
        finally:
            pass

    def m_validate_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Side-effect-free check of m_set_parameter: a batch is checked before any is set."""
        try:
            parsed = Gate_Parse_Param(param_name, value)
            if parsed.m_is_err():
                return ServiceResult.s_Err(
                    parsed.m_get_message(), code=parsed.m_get_code(), data=False
                )
            return super().m_validate_parameter(param_name, value)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.INVALID_PARAMETER, data=False)
        finally:
            pass

    def m_set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Validate and apply all Basic/Advanced Noise Gate and sidechain parameters."""
        try:
            parsed = Gate_Parse_Param(param_name, value)
            canonical = parsed.m_get_data()
            if parsed.m_is_err():
                return ServiceResult.s_Err(
                    parsed.m_get_message(), code=parsed.m_get_code(), data=False
                )
            needs_set_up = False
            if param_name == GateParamKeys.DETECT_MODE:
                self.__m_cfg.m_detect_mode = GateDetectMode(canonical)
                needs_set_up = True
            elif param_name == GateParamKeys.SIDECHAIN_ENABLED:
                self.__m_cfg.m_sidechain_enabled = canonical is True
                needs_set_up = True
            elif param_name == GateParamKeys.AUTO_FLOOR_MARGIN:
                self.__m_cfg.m_auto_floor_margin = canonical is True
            elif isinstance(canonical, float):
                needs_set_up = self.__m_cfg.m_apply_float_param(
                    param_name, canonical, self.m_config_mode, self.m_parameters
                )
            if needs_set_up and not self.__m_reconfigure_engines():
                return ServiceResult.s_Err(
                    GateConstants.MSG_SETUP_FAILED, code=StatusCode.ERROR, data=False
                )
            return super().m_set_parameter(param_name, canonical)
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
            restored = self.__m_init_default_parameters()
            return self.m_reset() and restored and res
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
            self.__m_calibrator.m_cancel()
            self.__m_detector.m_reset()
            self.__m_state_machine.m_reset()
            self.__m_delay_line.m_reset()
            self.__m_pending_cal_persist = None
            return Gate_Publish_Idle_Telemetry(
                self.m_telemetry,
                thresh_db=self.__m_cfg.m_thresh_db,
                eff_close_thresh_db=self.m_get_effective_close_thresh_db(),
                detect_mode=self.__m_cfg.m_active_detect_mode(self.m_config_mode),
                gain_linear=self.__m_state_machine.m_get_current_gain(),
                sample_rate=self.m_sample_rate,
                sidechain_enabled=self.__m_cfg.m_sidechain_enabled,
            )
        except Exception:
            return False
        finally:
            pass

    def m_prepare_resume(self) -> int:
        """Clear the lookahead only: closing the gate here would cut speech in progress."""
        try:
            self.__m_delay_line.m_reset()
            return self.m_get_latency_samples()
        except Exception as exc:
            raise RuntimeError(f"NoiseGateNode resume failed: {exc}") from exc
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Sanitize input, filter sidechain, track floor, run gate FSM, and emit telemetry."""
        try:
            block_length = int(audio_buffer.shape[0])
            if block_length <= 0:
                return audio_buffer
            if not self.__m_bank.m_ensure(block_length):
                raise RuntimeError("scratch buffers cannot be grown")
            was_open = self.__m_state_machine.m_is_open()
            calibrated_pair = Gate_Run_Block(
                audio_buffer,
                self.__m_bank.m_sanitized_buf,
                self.__m_bank.m_sc_buf,
                self.__m_bank.m_env_db_buf,
                self.__m_bank.m_gain_buf,
                self.__m_bank.m_out_buf,
                self.__m_sidechain_filter,
                self.__m_detector,
                self.__m_floor_tracker,
                self.__m_calibrator,
                self.__m_state_machine,
                self.m_telemetry,
                self.__m_cfg,
                self.__m_cfg.m_auto_floor_margin,
                self.__m_cfg.m_active_detect_mode(self.m_config_mode),
                self.m_sample_rate,
                self.__m_cfg.m_sidechain_enabled,
                self.__m_delay_line,
                self.__m_bank.m_delayed_buf,
                self.__m_delay_samples,
            )
            is_open = self.__m_state_machine.m_is_open()
            if is_open != was_open:
                DspLog.s_RtEvent(
                    DspEventCode.GATE_OPENED if is_open else DspEventCode.GATE_CLOSED,
                    self.m_log_slot,
                    float(self.__m_bank.m_env_db_buf[block_length - 1]),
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
                open_db, close_db = calibrated_pair
                self.m_parameters[GateParamKeys.THRESH] = open_db
                self.m_parameters[GateParamKeys.CLOSE_THRESH] = close_db
                self.m_bump_param_version()
                self.__m_pending_cal_persist = calibrated_pair
            return self.__m_bank.m_out_buf[:block_length]
        except Exception as exc:
            raise RuntimeError(f"NoiseGateNode processing failed: {exc}") from exc
        finally:
            pass
