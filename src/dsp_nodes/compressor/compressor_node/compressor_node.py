"""Real-time Dynamic Range Compressor & Uniform Vocal Leveler DSP node."""

import numpy as np

from src.dsp_core import (
    AudioNode,
    DspBaseConstants,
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
    DspConstants,
    DspPrimitiveConstants,
    DspUnitConverter,
    DspValueValidator,
    KWeightingLoudnessMeter,
    LevelMeter,
    ParameterSmoother,
    ParametricCrossfader,
)
from src.dsp_nodes.compressor.compressor_ballistics_smoother import CompressorBallisticsSmoother
from src.dsp_nodes.compressor.compressor_constants import CompressorConstants
from src.dsp_nodes.compressor.compressor_level_detector import CompressorLevelDetector
from src.dsp_nodes.compressor.compressor_node.utils import (
    Comp_Publish_Block_Telemetry,
    Comp_Publish_Idle_Telemetry,
)
from src.dsp_nodes.compressor.compressor_param_keys import CompressorParamKeys
from src.dsp_nodes.compressor.compressor_parameter_config import CompressorParameterConfig
from src.dsp_nodes.compressor.compressor_scratch_bank import CompressorScratchBank
from src.dsp_nodes.compressor.compressor_sidechain_filter import CompressorSidechainFilter
from src.dsp_nodes.compressor.effective_compressor_profile import EffectiveCompressorProfile
from src.dsp_nodes.compressor.enums import CompressorDetectMode
from src.dsp_nodes.compressor.soft_knee_gain_computer import SoftKneeGainComputer


class CompressorNode(AudioNode, ILatencyReportingNode):
    """Log-domain feed-forward vocal compressor with SC-HPF, charge-form PDR, and upward lift."""

    def __init__(
        self,
        node_id: str = NodeIds.COMP,
        name: str = CompressorConstants.DEFAULT_NAME,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
    ) -> None:
        """Initialize CompressorNode engines, scratch buffers, and factory defaults."""
        try:
            super().__init__(
                node_id=node_id, name=name, sample_rate=sample_rate,
                implementation_status=implementation_status,
            )
            self.m_install_bypass_transition(BypassCrossfader(sample_rate))
            self.__m_cfg: CompressorParameterConfig = CompressorParameterConfig()
            self.__m_has_processed: bool = False

            self.__m_sc_filter: CompressorSidechainFilter = CompressorSidechainFilter(
                sample_rate=sample_rate,
                hpf_hz=self.__m_cfg.m_sidechain_hpf_hz,
            )
            self.__m_detector: CompressorLevelDetector = CompressorLevelDetector(
                sample_rate=sample_rate, mode=self.__m_cfg.m_detect_mode,
                rms_window_ms=self.__m_cfg.m_rms_window_ms,
            )
            self.__m_ballistics: CompressorBallisticsSmoother = CompressorBallisticsSmoother(
                sample_rate=sample_rate, attack_ms=self.__m_cfg.m_attack_ms,
                release_ms=self.__m_cfg.m_release_ms, auto_release=self.__m_cfg.m_auto_release,
            )
            self.__m_delay: CircularDelayLine = CircularDelayLine(
                max_delay_samples=CompressorConstants.MAX_DELAY_SAMPLES
            )
            self.__m_mk_smoother: ParameterSmoother = ParameterSmoother(
                initial_value=self.__m_cfg.m_makeup_db,
                sample_rate=sample_rate,
                smooth_ms=CompressorConstants.MAKEUP_SMOOTH_MS,
            )
            self.__m_lufs: KWeightingLoudnessMeter = KWeightingLoudnessMeter(sample_rate)

            cap = CompressorConstants.INITIAL_SCRATCH_CAPACITY
            self.__m_bank: CompressorScratchBank = CompressorScratchBank(cap)
            self.__m_delay_fade: ParametricCrossfader = ParametricCrossfader(
                sample_rate, CompressorConstants.LOOKAHEAD_FADE_MS, cap
            )
            self.__m_read_delay: int | None = None  # None: nothing was heard with a delay yet
            self.__m_old_delay: int = 0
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
        """Reconfigure SC filter, detector, ballistics, and makeup target."""
        try:
            profile = self.__m_resolve_active_profile()
            results = [
                self.__m_sc_filter.m_configure(
                    self.m_sample_rate, self.__m_cfg.m_sidechain_hpf_hz
                ),
                self.__m_detector.m_configure(
                    self.m_sample_rate, self.__m_cfg.m_detect_mode, self.__m_cfg.m_rms_window_ms
                ),
                self.__m_ballistics.m_configure(
                    sample_rate=self.m_sample_rate,
                    attack_ms=profile.m_attack_ms,
                    release_ms=profile.m_release_ms,
                    auto_release=self.__m_cfg.m_auto_release,
                ),
                self.__m_mk_smoother.m_set_target(
                    profile.m_makeup_db,
                    immediate=snap_makeup or (not self.__m_has_processed),
                ),
            ]
            return all(results)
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

    def m_get_transfer_curve(self) -> list[list[float]]:
        """Return static [input_dbfs, output_dbfs] transfer curve for active mode."""
        try:
            return SoftKneeGainComputer.s_SampleTransferCurve(self.__m_resolve_active_profile())
        except Exception:
            return []
        finally:
            pass

    def m_set_config_mode(self, mode: NodeConfigMode) -> bool:
        """Switch between BASIC (decoupled macros + upward lift) and ADVANCED (pure downward)."""
        try:
            res = super().m_set_config_mode(mode)
            self.__m_refresh_active_engines()
            return res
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
            self.__m_mk_smoother.m_configure(
                sample_rate=self.m_sample_rate,
                smooth_ms=CompressorConstants.MAKEUP_SMOOTH_MS,
            )
            self.__m_lufs.m_configure(self.m_sample_rate)
            self.__m_delay_fade.m_configure(
                self.m_sample_rate, CompressorConstants.LOOKAHEAD_FADE_MS
            )
            self.__m_refresh_active_engines(snap_makeup=True)
            return res
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Sample rate update failed: {exc}", code=StatusCode.ERROR, data=False
            )
        finally:
            pass

    def m_validate_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Side-effect-free validation mirroring m_set_parameter."""
        try:
            float_specs = CompressorParameterConfig.s_FloatParamSpecs()
            if param_name in float_specs:
                spec = float_specs[param_name]
                parsed = DspValueValidator.s_ParseFiniteFloat(
                    value, spec.m_minimum, spec.m_maximum, spec.m_message
                )
                if parsed.m_is_err() or parsed.m_get_data() is None:
                    return ServiceResult.s_Err(
                        parsed.m_get_message(), code=parsed.m_get_code(), data=False
                    )
            elif param_name == CompressorParamKeys.DETECT_MODE:
                if CompressorDetectMode.s_TryFromStr(value) is None:
                    return ServiceResult.s_Err(
                        CompressorConstants.MSG_INVALID_DETECT_MODE,
                        code=StatusCode.INVALID_PARAMETER,
                        data=False,
                    )
            elif param_name == CompressorParamKeys.AUTO_RELEASE:
                parsed_b = DspValueValidator.s_ParseBool(
                    value, DspPrimitiveConstants.MSG_INVALID_PARAM_BOOL.format(name=param_name)
                )
                if parsed_b.m_is_err() or parsed_b.m_get_data() is None:
                    return ServiceResult.s_Err(
                        parsed_b.m_get_message(), code=parsed_b.m_get_code(), data=False
                    )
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
            float_specs = CompressorParameterConfig.s_FloatParamSpecs()
            if param_name in float_specs:
                spec = float_specs[param_name]
                parsed = DspValueValidator.s_ParseFiniteFloat(
                    value, spec.m_minimum, spec.m_maximum, spec.m_message
                )
                num = parsed.m_get_data()
                if parsed.m_is_err() or num is None:
                    return ServiceResult.s_Err(
                        parsed.m_get_message(), code=parsed.m_get_code(), data=False
                    )
                setattr(self.__m_cfg, spec.m_field, num)
                self.__m_refresh_active_engines()
                return super().m_set_parameter(param_name, num)
            if param_name == CompressorParamKeys.DETECT_MODE:
                mode = CompressorDetectMode.s_TryFromStr(value)
                if mode is None:
                    return ServiceResult.s_Err(
                        CompressorConstants.MSG_INVALID_DETECT_MODE,
                        code=StatusCode.INVALID_PARAMETER,
                        data=False,
                    )
                self.__m_cfg.m_detect_mode = mode
                self.__m_refresh_active_engines()
                return super().m_set_parameter(param_name, mode.value)
            if param_name == CompressorParamKeys.AUTO_RELEASE:
                parsed_b = DspValueValidator.s_ParseBool(
                    value, DspPrimitiveConstants.MSG_INVALID_PARAM_BOOL.format(name=param_name)
                )
                flag = parsed_b.m_get_data()
                if parsed_b.m_is_err() or flag is None:
                    return ServiceResult.s_Err(
                        parsed_b.m_get_message(), code=parsed_b.m_get_code(), data=False
                    )
                self.__m_cfg.m_auto_release = flag
                self.__m_refresh_active_engines()
                return super().m_set_parameter(param_name, flag)
            return super().m_set_parameter(param_name, value)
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
            self.__m_has_processed = False
            history_ok = self.__m_reset_history()
            meter_ok = self.__m_lufs.m_reset()
            profile = self.__m_resolve_active_profile()
            makeup_ok = self.__m_mk_smoother.m_reset(profile.m_makeup_db)
            idle_ok = Comp_Publish_Idle_Telemetry(
                self.m_telemetry, profile, self.__m_lufs.m_get_momentary_lufs(),
                self.__m_cfg.m_detect_mode, self.m_get_latency_samples(),
                self.__m_cfg.m_auto_release,
            )
            return base_ok and history_ok and meter_ok and makeup_ok and idle_ok
        except Exception:
            return False
        finally:
            pass

    def m_prepare_resume(self) -> int:
        """Clear level history and lookahead; keep the loudness meter and makeup gain."""
        try:
            if not self.__m_reset_history():
                raise RuntimeError("level history or lookahead was not cleared")
            return self.m_get_latency_samples()
        except Exception as exc:
            raise RuntimeError(f"CompressorNode resume failed: {exc}") from exc
        finally:
            pass

    def m_create_audition_clone(self) -> AudioNode:
        """Build an isolated audition clone sharing config via m_clone_by_construction."""
        try:
            return self.m_clone_by_construction()
        except Exception as exc:
            raise RuntimeError(f"Failed cloning CompressorNode: {exc}") from exc
        finally:
            pass

    def __m_reset_history(self) -> bool:
        """Reset side-chain filter, detector, ballistics and lookahead; False if one refused."""
        try:
            results = [
                self.__m_sc_filter.m_reset(),
                self.__m_detector.m_reset(),
                self.__m_ballistics.m_reset(),
                self.__m_clear_lookahead(),
            ]
            return all(results)
        except Exception:
            return False
        finally:
            pass

    def __m_clear_lookahead(self) -> bool:
        """Empty the delay line; the next block takes over the set lookahead without a blend."""
        try:
            self.__m_read_delay = None
            return self.__m_delay.m_reset() and self.__m_delay_fade.m_reset()
        except Exception:
            return False
        finally:
            pass

    def __m_delay_sound(self, sound: np.ndarray, block_length: int) -> bool:
        """Delay sound by the lookahead; a change blends from the old delay to the new one."""
        try:
            wanted = self.m_get_latency_samples()
            if self.__m_read_delay is None:
                self.__m_read_delay = wanted
            elif wanted != self.__m_read_delay and not self.__m_delay_fade.m_is_active():
                self.__m_old_delay, self.__m_read_delay = self.__m_read_delay, wanted
                self.__m_delay_fade.m_start()
            delayed = self.__m_bank.m_delayed_buf[:block_length]
            self.__m_delay.m_write_and_read(sound, delayed, self.__m_read_delay)
            if self.__m_delay_fade.m_is_active():
                old = self.__m_bank.m_old_delay_buf[:block_length]
                self.__m_delay.m_read_latest(old, self.__m_old_delay)
                self.__m_delay_fade.m_blend_into(old, delayed, delayed, block_length)
            return True
        except Exception as exc:
            raise RuntimeError(f"Compressor lookahead failed: {exc}") from exc
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Run dual-stage feed-forward vocal compressor DSP block and publish telemetry."""
        try:
            block_length = int(audio_buffer.shape[0])
            bank = self.__m_bank
            if block_length <= 0 or not bank.m_ensure(block_length):
                return audio_buffer
            sanitized = bank.m_sanitized_buf[:block_length]
            DspUnitConverter.s_SanitizeInto(audio_buffer, sanitized)
            profile = self.__m_resolve_active_profile()
            self.__m_delay_sound(sanitized, block_length)
            self.__m_sc_filter.m_process_into(sanitized, bank.m_sc_buf, block_length)
            if self.__m_detector.m_detect_downward_db_into(
                bank.m_sc_buf, bank.m_down_db_buf, block_length
            ) != block_length:
                raise RuntimeError("level detector failed")
            SoftKneeGainComputer.s_ComputeDownwardGrInto(
                bank.m_down_db_buf, bank.m_gr_target_buf, block_length,
                profile.m_thresh_db, profile.m_ratio, profile.m_knee_db,
                bank.m_gc_tmp_buf, bank.m_gc_mask,
            )
            if self.__m_detector.m_detect_upward_rms_db_into(
                bank.m_sc_buf, bank.m_up_db_buf, block_length
            ) != block_length:
                raise RuntimeError("level detector failed")
            if profile.m_upward_max_db > DspConstants.ZERO:
                SoftKneeGainComputer.s_ComputeUpwardBoostInto(
                    bank.m_up_db_buf, bank.m_up_target_buf, block_length,
                    profile.m_upward_max_db, profile.m_upward_ratio,
                    CompressorConstants.UPWARD_THRESH_DB, CompressorConstants.UPWARD_FLOOR_DB,
                    CompressorConstants.UPWARD_CUTOFF_DB,
                    scratch=bank.m_gc_tmp_buf, mask=bank.m_gc_mask,
                )
            else:
                bank.m_up_target_buf[:block_length].fill(DspConstants.ZERO)

            self.__m_ballistics.m_smooth_into(
                bank.m_gr_target_buf, bank.m_up_target_buf,
                bank.m_gr_smooth_buf, bank.m_up_smooth_buf, block_length,
            )
            if not self.__m_mk_smoother.m_fill_ramp(bank.m_mk_buf[:block_length], block_length):
                raise RuntimeError("makeup ramp failed")

            total_gain_db = bank.m_total_gain_db_buf[:block_length]
            np.negative(bank.m_gr_smooth_buf[:block_length], out=total_gain_db)
            np.add(total_gain_db, bank.m_up_smooth_buf[:block_length], out=total_gain_db)
            np.add(total_gain_db, bank.m_mk_buf[:block_length], out=total_gain_db)
            gain_linear = bank.m_gain_lin_buf[:block_length]
            if not DspUnitConverter.s_DbToLinearInto(total_gain_db, gain_linear):
                raise RuntimeError("gain conversion failed")
            np.multiply(
                bank.m_delayed_buf[:block_length],
                bank.m_gain_lin_buf[:block_length],
                out=bank.m_out_buf[:block_length],
            )

            momentary_lufs = self.__m_lufs.m_process_block(bank.m_out_buf, block_length)
            self.__m_has_processed = True
            Comp_Publish_Block_Telemetry(
                self.m_telemetry, profile,
                LevelMeter.s_RmsDbfs(sanitized),
                LevelMeter.s_RmsDbfs(bank.m_out_buf[:block_length]),
                float(np.max(bank.m_gr_smooth_buf[:block_length])),
                float(np.max(bank.m_up_smooth_buf[:block_length])),
                float(bank.m_mk_buf[block_length - 1]),
                float(bank.m_total_gain_db_buf[block_length - 1]),
                momentary_lufs, self.__m_cfg.m_detect_mode, self.m_get_latency_samples(),
                self.__m_cfg.m_auto_release,
            )
            return bank.m_out_buf[:block_length]
        except Exception as exc:
            raise RuntimeError(f"CompressorNode processing failed: {exc}") from exc
        finally:
            pass
