"""Real-time 1st-4th order Butterworth / variable-Q high-pass filter node."""

import numpy as np

from src.dsp_core import (
    AudioNode,
    DspBaseConstants,
    NodeConfigMode,
    NodeIds,
    NodeImplementationStatus,
    ServiceResult,
    StatusCode,
)
from src.dsp_math import (
    BypassCrossfader,
    DspConstants,
    HighPassSlopeCrossfader,
    HighPassSosDesigner,
    SampleSanitizer,
    ScratchBuffer,
    SosResponseEvaluator,
)
from src.dsp_nodes.highpass.high_pass_filter_node.utils import Hpf_Publish_Telemetry
from src.dsp_nodes.highpass.hpf_constants import HpfConstants
from src.dsp_nodes.highpass.hpf_param_keys import HpfParamKeys
from src.dsp_nodes.highpass.hpf_parameter_config import HpfParameterConfig
from src.dsp_nodes.highpass.hpf_preset_catalog import HpfPresetCatalog


class HighPassFilterNode(AudioNode):
    """Orchestrates HPF parameters, presets and telemetry; DSP lives in src/dsp_math."""

    def __init__(
        self,
        node_id: str = NodeIds.HPF,
        name: str = HpfConstants.DEFAULT_NAME,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
    ) -> None:
        """Build the parameter store, the slope crossfader and pre-allocated scratch."""
        try:
            self.__m_primed: bool = False
            self.__m_config: HpfParameterConfig = HpfParameterConfig()
            self.__m_response_db: tuple[float, float] = (0.0, 0.0)
            self.__m_fader: HighPassSlopeCrossfader = HighPassSlopeCrossfader(
                sample_rate=sample_rate,
                fade_ms=HpfConstants.SLOPE_CROSSFADE_MS,
                smooth_ms=HpfConstants.PARAM_SMOOTH_TAU_MS,
                sub_block=HpfConstants.RAMP_SUB_BLOCK_SAMPLES,
                max_block=HpfConstants.INITIAL_SCRATCH_CAPACITY,
                cutoff_hz=HpfConstants.DEFAULT_CUTOFF_HZ,
                order=self.__m_config.m_get_slope().m_get_order_int(),
                q_eff=HighPassSosDesigner.BUTTERWORTH_Q,
            )
            self.__m_in_buf: np.ndarray = np.zeros(
                HpfConstants.INITIAL_SCRATCH_CAPACITY, dtype=np.float32
            )
            self.__m_out_buf: np.ndarray = np.zeros(
                HpfConstants.INITIAL_SCRATCH_CAPACITY, dtype=np.float32
            )
            super().__init__(
                node_id=node_id,
                name=name,
                sample_rate=sample_rate,
                implementation_status=implementation_status,
            )
            if not self.m_install_bypass_transition(BypassCrossfader(sample_rate)):
                raise RuntimeError(HpfConstants.MSG_DSP_REJECTED)
            self.m_parameters.update(self.__m_config.m_snapshot_params())
            if not self.__m_apply_targets():
                raise RuntimeError(HpfConstants.MSG_DSP_REJECTED)
        except Exception as exc:
            raise RuntimeError(f"Failed initializing HighPassFilterNode: {exc}") from exc
        finally:
            pass

    def __m_get_clamped_cutoff_hz(self) -> float:
        """Return the stored cutoff, limited to what the current sample rate allows."""
        try:
            return HighPassSosDesigner.s_ClampCutoffHz(
                self.__m_config.m_get_cutoff_hz(),
                self.m_sample_rate,
                HpfConstants.MIN_CUTOFF_HZ,
                HpfConstants.MAX_CUTOFF_HZ,
            )
        except Exception as exc:
            raise RuntimeError(f"HPF cutoff could not be limited: {exc}") from exc
        finally:
            pass

    def __m_apply_targets(self) -> bool:
        """Push cutoff / effective Q to the DSP (snap before the first block)."""
        try:
            cutoff_hz = self.__m_get_clamped_cutoff_hz()
            targets_applied = self.__m_fader.m_set_targets(
                cutoff_hz, self.m_get_effective_q_factor(), not self.__m_primed
            )
            self.__m_update_response(cutoff_hz)
            return targets_applied
        except Exception:
            return False
        finally:
            pass

    def __m_update_response(self, cutoff_hz: float) -> bool:
        """Cache the gain at fc and fc/2 for the telemetry; a failure keeps the last values."""
        try:
            gains = self.m_get_magnitude_response_db(
                np.array([cutoff_hz, cutoff_hz * DspConstants.HALF])
            )
            self.__m_response_db = (float(gains[0]), float(gains[1]))
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_effective_q_factor(self) -> float:
        """Return the Q actually applied (Butterworth in Basic Mode)."""
        try:
            return self.__m_config.m_resolve_effective_q(self.m_config_mode)
        except Exception:
            return HighPassSosDesigner.BUTTERWORTH_Q
        finally:
            pass

    def m_get_magnitude_response_db(self, freqs_hz: np.ndarray) -> np.ndarray:
        """Return the analytical target response in dB at freqs_hz (UI / telemetry use)."""
        try:
            sample_rate = self.m_sample_rate
            order = self.__m_config.m_get_slope().m_get_order_int()
            sos_matrix = HighPassSosDesigner.s_BuildSosMatrix(
                self.__m_get_clamped_cutoff_hz(),
                order,
                self.m_get_effective_q_factor(),
                sample_rate,
            )
            return SosResponseEvaluator.s_MagnitudeDb(sos_matrix, freqs_hz, sample_rate)
        except Exception as exc:
            raise RuntimeError(f"HPF response evaluation failed: {exc}") from exc
        finally:
            pass

    def m_validate_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Side-effect-free validation mirroring m_set_parameter."""
        try:
            parsed = self.__m_config.m_parse(param_name, value)
            if parsed.m_is_err():
                return ServiceResult.s_Err(parsed.m_get_message(), parsed.m_get_code(), False)
            return super().m_validate_parameter(param_name, value)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Validation error: {exc}", StatusCode.INVALID_PARAMETER, False
            )
        finally:
            pass

    def __m_apply(self, param_name: str) -> bool:
        """Hand the stored values to the DSP after param_name has changed."""
        try:
            is_slope_set = True
            if param_name == HpfParamKeys.SLOPE:
                order = self.__m_config.m_get_slope().m_get_order_int()
                if self.__m_primed:
                    is_slope_set = self.__m_fader.m_fade_to_order(order)
                else:
                    is_slope_set = self.__m_fader.m_set_order_now(order)
            return self.__m_apply_targets() and is_slope_set
        except Exception:
            return False
        finally:
            pass

    def m_set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Validate, store canonically and forward to the DSP (slope changes crossfade)."""
        try:
            parsed = self.__m_config.m_parse(param_name, value)
            canonical = parsed.m_get_data()
            if parsed.m_is_err():
                return ServiceResult.s_Err(parsed.m_get_message(), parsed.m_get_code(), False)
            before = self.__m_config.m_snapshot_params()
            if self.__m_config.m_store(param_name, canonical) and not self.__m_apply(param_name):
                self.__m_config.m_store(param_name, before[param_name])
                self.__m_apply(param_name)
                return ServiceResult.s_Err(HpfConstants.MSG_DSP_REJECTED, StatusCode.ERROR, False)
            return super().m_set_parameter(param_name, canonical)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Failed setting HPF parameter: {exc}", StatusCode.ERROR, False
            )
        finally:
            pass

    def m_set_config_mode(self, mode: NodeConfigMode) -> bool:
        """Switch Basic / Advanced and re-resolve the effective Q."""
        try:
            ok = super().m_set_config_mode(mode)
            return self.__m_apply_targets() and ok
        except Exception:
            return False
        finally:
            pass

    def m_apply_preset(self, preset_id: str) -> ServiceResult[bool]:
        """Apply a catalog preset atomically."""
        try:
            values = HpfPresetCatalog.c_GetPreset(preset_id)
            if values is None:
                return ServiceResult.s_Err(
                    HpfConstants.MSG_UNKNOWN_PRESET, StatusCode.INVALID_PARAMETER, False
                )
            return self.m_apply_parameter_batch(values)
        except Exception as exc:
            return ServiceResult.s_Err(f"Preset apply failed: {exc}", StatusCode.ERROR, False)
        finally:
            pass

    def m_set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Reconfigure the DSP for a new sample rate."""
        try:
            res = super().m_set_sample_rate(sample_rate)
            if res.m_is_err():
                return res
            ok = self.__m_fader.m_configure(self.m_sample_rate)
            self.__m_primed = False
            if not (self.__m_apply_targets() and ok):
                return ServiceResult.s_Err(HpfConstants.MSG_DSP_REJECTED, StatusCode.ERROR, False)
            return res
        except Exception as exc:
            return ServiceResult.s_Err(f"Sample rate change failed: {exc}", StatusCode.ERROR, False)
        finally:
            pass

    def m_clear_parameters(self) -> bool:
        """Restore defaults before hydration."""
        try:
            res = super().m_clear_parameters()
            self.__m_config.m_reset_defaults()
            self.m_parameters.update(self.__m_config.m_snapshot_params())
            self.__m_primed = False
            order = self.__m_config.m_get_slope().m_get_order_int()
            ok = self.__m_fader.m_set_order_now(order)
            return self.__m_apply_targets() and ok and res
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Zero filter state, cancel fades and snap smoothing; next block starts cold."""
        try:
            base_ok = super().m_reset()
            self.__m_primed = False
            fader_ok = self.__m_fader.m_reset()
            Hpf_Publish_Telemetry(
                self.m_telemetry,
                self.__m_config,
                self.__m_fader,
                self.m_get_effective_q_factor(),
                self.__m_response_db,
            )
            return base_ok and fader_ok
        except Exception:
            return False
        finally:
            pass

    def m_prepare_resume(self) -> int:
        """Start cold after a bypass: a frozen filter would replay old sound. No latency to fill."""
        try:
            self.__m_primed = False
            if not self.__m_fader.m_reset():
                raise RuntimeError(HpfConstants.MSG_DSP_REJECTED)
            return 0
        except Exception as exc:
            raise RuntimeError(f"HighPassFilterNode resume failed: {exc}") from exc
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Filter one block and publish telemetry."""
        try:
            block_length = int(audio_buffer.shape[0])
            if block_length <= 0:
                return audio_buffer
            cap = max(block_length, HpfConstants.INITIAL_SCRATCH_CAPACITY)
            self.__m_in_buf = ScratchBuffer.s_Ensure(self.__m_in_buf, cap)
            self.__m_out_buf = ScratchBuffer.s_Ensure(self.__m_out_buf, cap)
            src = self.__m_in_buf[:block_length]
            out = self.__m_out_buf[:block_length]
            SampleSanitizer.s_SanitizeInto(audio_buffer, src)
            self.__m_fader.m_process_into(src, out, block_length)
            self.__m_primed = True
            Hpf_Publish_Telemetry(
                self.m_telemetry,
                self.__m_config,
                self.__m_fader,
                self.m_get_effective_q_factor(),
                self.__m_response_db,
            )
            return out
        except Exception as exc:
            raise RuntimeError(f"HighPassFilterNode processing failed: {exc}") from exc
        finally:
            pass
