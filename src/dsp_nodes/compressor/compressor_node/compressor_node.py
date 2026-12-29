"""Real-time Dynamic Range Compressor & Uniform Vocal Leveler DSP node."""

from collections.abc import Mapping

import numpy as np

from src.dsp_core import (
    AudioNode,
    AudioNodeConstants,
    DspBaseConstants,
    ILatencyReportingNode,
    IPreparedDesignNode,
    NodeConfigMode,
    NodeIds,
    NodeImplementationStatus,
    ServiceResult,
    StatusCode,
)
from src.dsp_math import DspUnitConverter, FaultCoverCrossfader
from src.dsp_nodes.compressor.compressor_constants import CompressorConstants
from src.dsp_nodes.compressor.compressor_engine import CompressorEngine
from src.dsp_nodes.compressor.compressor_param_keys import CompressorParamKeys
from src.dsp_nodes.compressor.compressor_parameter_config import CompressorParameterConfig
from src.dsp_nodes.compressor.compressor_sidechain_filter import CompressorSidechainFilter
from src.dsp_nodes.compressor.compressor_telemetry_publisher import (
    CompressorTelemetryPublisher,
)
from src.dsp_nodes.compressor.effective_compressor_profile import EffectiveCompressorProfile


class CompressorNode(AudioNode, ILatencyReportingNode, IPreparedDesignNode):
    """Log-domain feed-forward vocal compressor with SC-HPF, charge-form PDR, and upward lift."""

    def __init__(
        self,
        node_id: str = NodeIds.COMP,
        name: str = CompressorConstants.DEFAULT_NAME,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
    ) -> None:
        """Build the signal path and take over the factory defaults."""
        try:
            super().__init__(
                node_id=node_id, name=name, sample_rate=sample_rate,
                implementation_status=implementation_status,
            )
            if not self.m_install_bypass_transition(FaultCoverCrossfader(sample_rate)):
                raise RuntimeError(AudioNodeConstants.MSG_BYPASS_REFUSED)
            self.__m_cfg: CompressorParameterConfig = CompressorParameterConfig()
            self.__m_publisher: CompressorTelemetryPublisher = CompressorTelemetryPublisher(
                self.m_telemetry, self.__m_cfg
            )
            self.__m_engine: CompressorEngine = CompressorEngine(sample_rate, self.__m_cfg)
            self.__m_is_in_batch: bool = False
            if not self.__m_init_default_parameters():
                raise RuntimeError("Failed initializing CompressorNode defaults")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing CompressorNode: {exc}") from exc
        finally:
            pass

    def __m_init_default_parameters(self) -> bool:
        """Restore calibrated default parameters and sync DSP engines."""
        try:
            if not self.__m_cfg.m_reset_defaults():
                return False
            self.m_parameters.clear()
            self.m_parameters.update(self.__m_cfg.m_snapshot_params())
            return self.__m_refresh_active_engines(snap_makeup=True)
        except Exception:
            return False
        finally:
            pass

    def __m_resolve_active_profile(self) -> EffectiveCompressorProfile:
        """Resolve effective parameter profile for active config mode."""
        try:
            return self.__m_cfg.m_resolve_profile(self.m_config_mode)
        except Exception as exc:
            raise RuntimeError(f"Failed resolving compressor profile: {exc}") from exc
        finally:
            pass

    def __m_refresh_active_engines(self, snap_makeup: bool = False) -> bool:
        """Hand the current settings to the signal path; inside a batch its end does that."""
        try:
            if self.__m_is_in_batch:
                return True
            return self.__m_engine.m_refresh(
                self.m_sample_rate, self.__m_resolve_active_profile(), snap_makeup
            )
        except Exception:
            return False
        finally:
            pass

    def m_get_latency_samples(self) -> int:
        """Return integer lookahead delay latency in samples (0 at default 0.0 ms)."""
        try:
            return DspUnitConverter.s_MsToSamples(self.__m_cfg.m_lookahead_ms, self.m_sample_rate)
        except Exception:
            return 0
        finally:
            pass

    def m_set_config_mode(self, mode: NodeConfigMode) -> bool:
        """Switch between BASIC (decoupled macros + upward lift) and ADVANCED (pure downward)."""
        try:
            res = super().m_set_config_mode(mode)
            refreshed = self.__m_refresh_active_engines()
            return res and refreshed
        except Exception:
            return False
        finally:
            pass

    def m_set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Update sample rate across sidechain, detector, ballistics, makeup smoother, and LUFS."""
        try:
            res = super().m_set_sample_rate(sample_rate)
            if res.m_is_err():
                return res
            profile = self.__m_resolve_active_profile()
            if not self.__m_engine.m_configure(self.m_sample_rate, profile):
                return ServiceResult.s_Err(
                    AudioNodeConstants.MSG_SAMPLE_RATE_NOT_TAKEN, code=StatusCode.ERROR, data=False
                )
            return res
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Sample rate update failed: {exc}", code=StatusCode.ERROR, data=False
            )
        finally:
            pass

    def m_prepare_design(self, params: Mapping[str, object], from_defaults: bool = False) -> bool:
        """Off the DSP thread: design the side-chain filter for params (IPreparedDesignNode)."""
        try:
            key = CompressorParamKeys.SIDECHAIN_HPF_HZ
            corners: list[float] = []
            if from_defaults:  # the node takes this one first
                corners.append(CompressorConstants.DEFAULT_SIDECHAIN_HPF_HZ)
            wanted_hz = CompressorParameterConfig.s_Parse(key, params.get(key)).m_get_data()
            if isinstance(wanted_hz, float):  # a refused value changes nothing
                corners.append(wanted_hz)
            return all(
                CompressorSidechainFilter.s_Prepare(self.m_sample_rate, corner)
                for corner in corners
            )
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
        """Store the whole batch first, then hand it to the signal path once."""
        try:
            self.__m_is_in_batch = True
            applied = super().m_apply_batch_changes(params, enabled, mode)
            self.__m_is_in_batch = False
            if applied.m_is_ok() and not self.__m_refresh_active_engines():
                return ServiceResult.s_Err(
                    AudioNodeConstants.MSG_BATCH_NOT_TAKEN, code=StatusCode.ERROR, data=False
                )
            return applied
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Compressor batch update failed: {exc}", code=StatusCode.ERROR, data=False
            )
        finally:
            self.__m_is_in_batch = False

    def m_validate_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Side-effect-free validation mirroring m_set_parameter."""
        try:
            parsed = CompressorParameterConfig.s_Parse(param_name, value)
            if parsed.m_is_err():
                return parsed.m_as_error(False)
            return super().m_validate_parameter(param_name, value)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Validation failed: {exc}", code=StatusCode.INVALID_PARAMETER, data=False
            )
        finally:
            pass

    def m_set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Validate and apply a compressor parameter with immediate coefficient refresh."""
        try:
            parsed = CompressorParameterConfig.s_Parse(param_name, value)
            if parsed.m_is_err():
                return parsed.m_as_error(False)
            shown = parsed.m_get_data()
            previous = self.__m_cfg.m_snapshot_params().get(param_name)
            is_known = self.__m_cfg.m_store(param_name, shown)
            if is_known and not self.__m_refresh_active_engines():
                self.__m_cfg.m_store(param_name, previous)
                self.__m_refresh_active_engines()
                return ServiceResult.s_Err(
                    AudioNodeConstants.MSG_PARAMETER_NOT_TAKEN.format(name=param_name),
                    code=StatusCode.ERROR,
                    data=False,
                )
            return super().m_set_parameter(param_name, shown)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Failed setting Compressor parameter: {exc}", code=StatusCode.ERROR, data=False
            )
        finally:
            pass

    def m_clear_parameters(self) -> bool:
        """Restore calibrated default parameters and clear DSP state before hydration."""
        try:
            res = super().m_clear_parameters()
            restored = self.__m_init_default_parameters()
            was_reset = self.m_reset()
            return res and restored and was_reset
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Reset base telemetry, sidechain filter, detectors, ballistics, delay, and LUFS."""
        try:
            base_ok = super().m_reset()
            profile = self.__m_resolve_active_profile()
            engine_ok = self.__m_engine.m_reset(profile)
            idle_ok = self.__m_publisher.m_publish_idle(
                profile, self.m_get_latency_samples(), self.__m_engine.m_get_momentary_lufs()
            )
            return base_ok and engine_ok and idle_ok
        except Exception:
            return False
        finally:
            pass

    def m_prepare_resume(self) -> int:
        """Clear level history and lookahead; keep the loudness meter and makeup gain."""
        try:
            if not self.__m_engine.m_reset_history():
                raise RuntimeError("level history or lookahead was not cleared")
            return self.m_get_latency_samples()
        except Exception as exc:
            raise RuntimeError(f"CompressorNode resume failed: {exc}") from exc
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Run dual-stage feed-forward vocal compressor DSP block and publish telemetry."""
        try:
            block_length = int(audio_buffer.shape[0])
            if block_length <= 0:
                return audio_buffer
            profile = self.__m_resolve_active_profile()
            latency = self.m_get_latency_samples()
            compressed = self.__m_engine.m_process(audio_buffer, profile, latency)
            self.__m_publisher.m_publish_block(
                profile, latency, self.__m_engine.m_get_reading(block_length)
            )
            return compressed
        except Exception as exc:
            raise RuntimeError(f"CompressorNode processing failed: {exc}") from exc
        finally:
            pass
