"""Real-time Noise Gate DSP node with voice-band sidechain & stationarity floor tracker."""

from collections.abc import Mapping

import numpy as np

from src.dsp_core import (
    AudioNode,
    CalibrationResult,
    DspBaseConstants,
    DspEventCode,
    DspLog,
    ICalibratable,
    ILatencyReportingNode,
    IPreparedDesignNode,
    NodeConfigMode,
    NodeIds,
    NodeImplementationStatus,
    ServiceResult,
    StatusCode,
)
from src.dsp_math import DspValueValidator, FaultCoverCrossfader
from src.dsp_nodes.gate.enums import CalibrationOutcome, GateState
from src.dsp_nodes.gate.gate_block_processor import GateBlockProcessor
from src.dsp_nodes.gate.gate_constants import GateConstants
from src.dsp_nodes.gate.gate_param_keys import GateParamKeys
from src.dsp_nodes.gate.gate_parameter_config import GateParameterConfig
from src.dsp_nodes.gate.gate_sidechain_filter import GateSidechainFilter
from src.dsp_nodes.gate.gate_telemetry_keys import GateTelemetryKeys
from src.dsp_nodes.gate.noise_gate_node.utils import Gate_Publish_Telemetry
from src.dsp_nodes.gate.room_noise_calibrator import RoomNoiseCalibrator


class NoiseGateNode(AudioNode, ICalibratable, ILatencyReportingNode, IPreparedDesignNode):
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
            if not self.m_install_bypass_transition(FaultCoverCrossfader(sample_rate)):
                raise RuntimeError(GateConstants.MSG_SETUP_FAILED)
            self.__m_cfg: GateParameterConfig = GateParameterConfig()
            self.__m_pending_cal_persist: tuple[float, float] | None = None
            self.__m_calibrator: RoomNoiseCalibrator = RoomNoiseCalibrator(sample_rate)
            self.__m_processor: GateBlockProcessor = GateBlockProcessor(
                sample_rate, self.__m_cfg.m_get_settings()
            )
            self.__m_latency_published: bool = False
            self.__m_is_in_batch: bool = False
            if not self.__m_init_default_parameters():
                raise RuntimeError("Failed initializing NoiseGateNode default parameters")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing NoiseGateNode: {exc}") from exc
        finally:
            pass

    def __m_init_default_parameters(self) -> bool:
        """Populate canonical default parameter map and reconfigure internal engines."""
        try:
            restored = self.__m_cfg.m_reset_defaults()
            self.m_parameters.update(self.__m_cfg.m_snapshot_params())
            return self.__m_reconfigure_engines() and restored
        except Exception:
            return False
        finally:
            pass

    def m_get_latency_samples(self) -> int:
        """Return the look-ahead delay D added to the audio path in samples."""
        try:
            return self.__m_processor.m_get_latency_samples()
        except Exception:
            return 0
        finally:
            pass

    def __m_reconfigure_engines(self) -> bool:
        """Hand the settings to the signal path and the calibration; False if one refused.

        Inside a batch nothing is handed over: the end of the batch does that once.
        """
        try:
            if self.__m_is_in_batch:
                return True
            settings = self.__m_cfg.m_get_settings()
            results = (
                self.__m_processor.m_configure(
                    self.m_sample_rate,
                    settings,
                    settings.m_active_detect_mode(self.m_config_mode),
                ),
                self.__m_calibrator.m_configure(self.m_sample_rate),
            )
            return all(results)
        except Exception:
            return False
        finally:
            pass

    def m_get_effective_close_thresh_db(self) -> float:
        """Return active close threshold clamped so close_thresh <= open_thresh."""
        try:
            return self.__m_cfg.m_get_settings().m_get_effective_close_thresh_db()
        except Exception as exc:
            raise RuntimeError(f"Failed reading the close threshold: {exc}") from exc
        finally:
            pass

    def m_get_gate_state(self) -> GateState:
        """Return current 5-state machine phase."""
        try:
            return self.__m_processor.m_get_state()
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
                return parsed.m_as_error(False)
            if not self.m_is_enabled():
                return ServiceResult.s_Err(
                    GateConstants.MSG_CAL_GATE_OFF, code=StatusCode.CONFLICT, data=False
                )
            self.__m_pending_cal_persist = None
            if not self.__m_calibrator.m_start(dur):
                return ServiceResult.s_Err(
                    GateConstants.MSG_CAL_REFUSED, code=StatusCode.ERROR, data=False
                )
            self.__m_report_calibration(CalibrationOutcome.RUNNING)
            return ServiceResult.s_Ok(True, GateConstants.MSG_CAL_STARTED)
        except Exception as exc:
            DspLog.s_Error(GateConstants.MSG_CAL_REFUSED, self.m_get_node_id(), exc=exc)
            return ServiceResult.s_Err(
                GateConstants.MSG_CAL_REFUSED, code=StatusCode.ERROR, data=False
            )
        finally:
            pass

    def m_is_calibrating(self) -> bool:
        """Return True while the room calibration collects levels."""
        try:
            return self.__m_calibrator.m_is_running()
        except Exception:
            return False
        finally:
            pass

    def __m_report_calibration(self, outcome: CalibrationOutcome) -> bool:
        """Publish how the calibration stands; the web app waits for the end."""
        try:
            self.m_telemetry.m_set_custom_metric(
                GateTelemetryKeys.IS_CALIBRATING, outcome == CalibrationOutcome.RUNNING
            )
            self.m_telemetry.m_set_custom_metric(
                GateTelemetryKeys.CALIBRATION_RESULT, outcome.value
            )
            return True
        except Exception as exc:
            raise RuntimeError(f"Calibration outcome was not published: {exc}") from exc
        finally:
            pass

    def __m_drop_calibration(self) -> bool:
        """End a running calibration without a result: it would measure another moment."""
        try:
            was_running = self.__m_calibrator.m_is_running()
            is_dropped = self.__m_calibrator.m_cancel()
            if was_running:
                self.__m_report_calibration(CalibrationOutcome.CANCELLED)
            return is_dropped
        except Exception:
            return False
        finally:
            pass

    def m_set_enabled(self, enabled: bool) -> bool:
        """Switch the gate; one that is switched off hears nothing and stops calibrating."""
        try:
            is_switched = super().m_set_enabled(enabled)
            return (enabled or self.__m_drop_calibration()) and is_switched
        except Exception:
            return False
        finally:
            pass

    def m_consume_calibration_result(self) -> CalibrationResult | None:
        """Return and clear newly calibrated thresholds keyed by this node's param names.

        A threshold that was set by hand since then is left out: the measured one is not in use.
        """
        try:
            res = self.__m_pending_cal_persist
            if res is None:
                return None
            self.__m_pending_cal_persist = None
            open_db, close_db = res
            measured = {GateParamKeys.THRESH: open_db, GateParamKeys.CLOSE_THRESH: close_db}
            in_use = {
                key: level_db
                for key, level_db in measured.items()
                if self.m_parameters.get(key) == level_db
            }
            return CalibrationResult(in_use) if in_use else None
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
            if not self.__m_reconfigure_engines():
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
            return self.__m_reconfigure_engines() and res
        except Exception:
            return False
        finally:
            pass

    def m_prepare_design(self, params: Mapping[str, object], from_defaults: bool = False) -> bool:
        """Off the DSP thread: design the side-chain filters for params (IPreparedDesignNode)."""
        try:
            bands = [self.__m_cfg.m_preview_band(params, from_defaults)]
            if from_defaults:  # the node takes these first
                bands.append(self.__m_cfg.m_preview_band({}, True))
            return all(GateSidechainFilter.s_Prepare(self.m_sample_rate, *band) for band in bands)
        except Exception:
            return False
        finally:
            pass

    def m_apply_batch_changes(
        self,
        params: dict[str, object],
        enabled: bool | None,
        mode: NodeConfigMode | None,
    ) -> ServiceResult[bool]:
        """Apply a batch with thresh first, so its closeThresh wins over the Basic hysteresis.

        The signal path gets the settings once, after the last of them.
        """
        try:
            if GateParamKeys.THRESH in params:
                params = {GateParamKeys.THRESH: params[GateParamKeys.THRESH], **params}
            self.__m_is_in_batch = True
            applied = super().m_apply_batch_changes(params, enabled, mode)
            self.__m_is_in_batch = False
            if applied.m_is_ok() and not self.__m_reconfigure_engines():
                return ServiceResult.s_Err(
                    GateConstants.MSG_SETUP_FAILED, code=StatusCode.ERROR, data=False
                )
            return applied
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Gate batch update failed: {exc}", code=StatusCode.ERROR, data=False
            )
        finally:
            self.__m_is_in_batch = False

    def m_validate_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Side-effect-free check of m_set_parameter: a batch is checked before any is set."""
        try:
            parsed = self.__m_cfg.m_parse(param_name, value)
            if parsed.m_is_err():
                return parsed.m_as_error(False)
            return super().m_validate_parameter(param_name, value)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), code=StatusCode.INVALID_PARAMETER, data=False)
        finally:
            pass

    def m_set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Validate and apply all Basic/Advanced Noise Gate and sidechain parameters."""
        try:
            parsed = self.__m_cfg.m_parse(param_name, value)
            canonical = parsed.m_get_data()
            if parsed.m_is_err():
                return parsed.m_as_error(False)
            before = self.__m_cfg.m_get_settings()
            changed = self.__m_cfg.m_store(param_name, canonical, self.m_config_mode)
            if changed and not self.__m_reconfigure_engines():
                self.__m_cfg.m_restore(before)
                self.__m_reconfigure_engines()
                return ServiceResult.s_Err(
                    GateConstants.MSG_SETUP_FAILED, code=StatusCode.ERROR, data=False
                )
            self.m_parameters.update(changed)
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
            settings = self.__m_cfg.m_get_settings()
            self.__m_pending_cal_persist = None
            results = (
                super().m_reset(),
                self.__m_drop_calibration(),
                self.__m_processor.m_reset(),
                Gate_Publish_Telemetry(
                    self.m_telemetry,
                    self.__m_processor.m_get_idle_reading(settings),
                    settings,
                    settings.m_active_detect_mode(self.m_config_mode),
                    self.m_sample_rate,
                    is_calibrating=False,
                ),
            )
            return all(results)
        except Exception:
            return False
        finally:
            pass

    def m_prepare_resume(self) -> int:
        """Clear the lookahead and end a calibration that was cut in two.

        The gate keeps its state: closing it here would cut speech in progress.
        """
        try:
            if not self.__m_drop_calibration():
                raise RuntimeError("the calibration was not stopped")
            if not self.__m_processor.m_clear_lookahead():
                raise RuntimeError("the lookahead was not cleared")
            return self.m_get_latency_samples()
        except Exception as exc:
            raise RuntimeError(f"NoiseGateNode resume failed: {exc}") from exc
        finally:
            pass

    def __m_take_over_calibration(self) -> bool:
        """Use the thresholds of a calibration that ended with this block; True if one did."""
        try:
            outcome = self.__m_calibrator.m_take_outcome()
            if outcome is None:
                return False
            thresholds = self.__m_calibrator.m_take_thresholds()
            if thresholds is not None:
                self.m_parameters.update(self.__m_cfg.m_store_thresholds(*thresholds))
                self.m_bump_param_version()
                self.__m_pending_cal_persist = thresholds
            self.__m_report_calibration(outcome)
            return thresholds is not None
        except Exception as exc:
            raise RuntimeError(f"Calibrated thresholds were not taken over: {exc}") from exc
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Sanitize input, filter sidechain, track floor, run gate FSM, and emit telemetry."""
        try:
            block_length = int(audio_buffer.shape[0])
            if block_length <= 0:
                return audio_buffer
            was_open = self.__m_processor.m_is_open()
            levels = self.__m_processor.m_measure(audio_buffer)
            self.__m_calibrator.m_feed(levels, block_length)
            self.__m_take_over_calibration()
            settings = self.__m_cfg.m_get_settings()
            output, reading = self.__m_processor.m_gate(settings)
            Gate_Publish_Telemetry(
                self.m_telemetry,
                reading,
                settings,
                settings.m_active_detect_mode(self.m_config_mode),
                self.m_sample_rate,
                is_calibrating=self.__m_calibrator.m_is_running(),
            )
            if reading.m_is_open != was_open:
                DspLog.s_RtEvent(
                    DspEventCode.GATE_OPENED if reading.m_is_open else DspEventCode.GATE_CLOSED,
                    self.m_log_slot,
                    float(levels[block_length - 1]),
                    settings.m_thresh_db,
                )
            latency = self.__m_processor.m_get_latency_samples()
            if latency > 0 or self.__m_latency_published:
                # Published only once a look-ahead was set: D = 0 keeps the telemetry key set
                # (and golden vectors) identical to the gate without look-ahead.
                self.m_telemetry.m_set_custom_metric(GateTelemetryKeys.LATENCY_SAMPLES, latency)
                self.__m_latency_published = True
            return output
        except Exception as exc:
            raise RuntimeError(f"NoiseGateNode processing failed: {exc}") from exc
        finally:
            pass
