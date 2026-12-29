"""Partitioned-Block Frequency-Domain Speaker AEC, GCC-PHAT & Shared-STFT Room Dereverb."""

import numpy as np

from src.common import JsonNumber
from src.dsp_core import (
    AudioNode,
    BypassAction,
    DspBaseConstants,
    IEchoReductionSource,
    ILatencyReportingNode,
    ILoopbackConsumer,
    IReferenceAwareNode,
    NodeConfigMode,
    NodeIds,
    NodeImplementationStatus,
    ServiceResult,
    StatusCode,
    TelemetryKeys,
)
from src.dsp_math import AudioHopFramer, BypassCrossfader, DspConstants, SampleSanitizer
from src.dsp_nodes.aec.aec_constants import AecConstants
from src.dsp_nodes.aec.aec_parameter_config import AecParameterConfig
from src.dsp_nodes.aec.aec_scratch_bank import AecScratchBank
from src.dsp_nodes.aec.aec_telemetry_keys import AecTelemetryKeys
from src.dsp_nodes.aec.bulk_delay_estimator import BulkDelayEstimator
from src.dsp_nodes.aec.double_talk_detector import DoubleTalkDetector
from src.dsp_nodes.aec.echo_cancellation_node.utils import (
    Aec_Clear_Reference_History,
    Aec_Configure_Post_Filter,
    Aec_Publish_Active_Telemetry,
    Aec_Publish_Idle_Telemetry,
)
from src.dsp_nodes.aec.enums import AecDelayMode
from src.dsp_nodes.aec.pbfdaf_echo_canceller import PbfdafEchoCanceller
from src.dsp_nodes.aec.spectral_post_filter_service import SpectralPostFilterService


class EchoCancellationNode(
    AudioNode, IReferenceAwareNode, ILoopbackConsumer, ILatencyReportingNode, IEchoReductionSource
):
    """Combined Speaker-to-Mic AEC (WASAPI Loopback PBFDAF) and toggleable Room Dereverb node."""

    def __init__(
        self,
        node_id: str = NodeIds.AEC,
        name: str = AecConstants.DEFAULT_NAME,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
    ) -> None:
        """Initialize EchoCancellationNode engines, hop framers, and scratch buffers."""
        try:
            super().__init__(
                node_id=node_id,
                name=name,
                sample_rate=sample_rate,
                implementation_status=implementation_status,
            )
            if not self.m_install_bypass_transition(BypassCrossfader(sample_rate)):
                raise RuntimeError(AecConstants.MSG_SETUP_FAILED)
            self.__m_cfg: AecParameterConfig = AecParameterConfig()
            settings = self.__m_cfg.m_get_settings()
            self.__m_delay_est: BulkDelayEstimator = BulkDelayEstimator(sample_rate=sample_rate)
            self.__m_dtd: DoubleTalkDetector = DoubleTalkDetector(
                sensitivity=settings.m_dtd_sensitivity
            )
            self.__m_pbfdaf: PbfdafEchoCanceller = PbfdafEchoCanceller(
                sample_rate=sample_rate,
                tail_ms=settings.m_tail_ms,
            )
            self.__m_post: SpectralPostFilterService = SpectralPostFilterService(
                sample_rate=sample_rate
            )
            cap = AecConstants.INITIAL_SCRATCH_CAPACITY
            hop = AecConstants.PBFDAF_BLOCK_SIZE
            self.__m_framer: AudioHopFramer = AudioHopFramer(
                hop_size=hop, capacity=AecConstants.HOP_QUEUE_CAPACITY
            )
            self.__m_switch_fade: BypassCrossfader = BypassCrossfader(sample_rate)
            self.__m_is_fading_out: bool = False
            self.__m_was_active: bool = False
            self.__m_was_aec_on: bool = False
            self.__m_is_framed: bool = True  # last block went through the hop FIFO
            self.__m_bank: AecScratchBank = AecScratchBank(cap)
            self.__m_ref_len: int = 0
            self.__m_ref_active: bool = False
            self.__m_hop_mic: np.ndarray = np.zeros(hop, dtype=np.float32)
            self.__m_hop_ref: np.ndarray = np.zeros(hop, dtype=np.float32)
            self.__m_hop_aligned: np.ndarray = np.zeros(hop, dtype=np.float32)
            self.__m_hop_err: np.ndarray = np.zeros(hop, dtype=np.float32)
            self.__m_hop_echo: np.ndarray = np.zeros(hop, dtype=np.float32)
            self.__m_hop_out: np.ndarray = np.zeros(hop, dtype=np.float32)
            self.m_parameters.update(self.__m_cfg.m_snapshot_params())
            if not self.__m_apply_settings():
                raise RuntimeError("Failed initializing EchoCancellationNode default parameters")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing EchoCancellationNode: {exc}") from exc
        finally:
            pass

    def m_get_delay_estimator(self) -> BulkDelayEstimator:
        """Return backing BulkDelayEstimator instance."""
        try:
            return self.__m_delay_est
        except Exception as exc:
            raise RuntimeError(f"Failed accessing BulkDelayEstimator: {exc}") from exc
        finally:
            pass

    def m_set_reference_buffer(self, ref_buffer: np.ndarray, has_signal: bool) -> bool:
        """Bind single-popped speaker loopback buffer without allocating on RT path."""
        try:
            block_length = int(ref_buffer.shape[0])
            if not self.__m_bank.m_ensure(block_length):
                return False
            SampleSanitizer.s_SanitizeInto(ref_buffer, self.__m_bank.m_ref_buf)
            self.__m_ref_len = block_length
            self.__m_ref_active = has_signal
            return True
        except Exception:
            return False
        finally:
            pass

    def m_set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Propagate sample rate updates to delay estimator, PBFDAF, and STFT post-filter."""
        try:
            res = super().m_set_sample_rate(sample_rate)
            if res.m_is_err():
                return res
            configured = (
                self.__m_delay_est.m_configure(self.m_sample_rate),
                self.__m_apply_settings(),
                self.__m_post.m_configure_sample_rate(self.m_sample_rate),
                self.__m_switch_fade.m_configure(self.m_sample_rate),
            )
            if not all(configured):
                return ServiceResult.s_Err(
                    AecConstants.MSG_SETUP_FAILED, code=StatusCode.ERROR, data=False
                )
            return res
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Sample rate update failed: {exc}", code=StatusCode.ERROR, data=False
            )
        finally:
            pass

    def m_clear_parameters(self) -> bool:
        """Restore the default settings before re-hydration or rollback."""
        try:
            cleared = super().m_clear_parameters() and self.__m_cfg.m_reset_defaults()
            self.m_parameters.update(self.__m_cfg.m_snapshot_params())
            return self.__m_apply_settings() and cleared
        except Exception:
            return False
        finally:
            pass

    def m_is_aec_effective(self) -> bool:
        """Return True when speaker cancellation is enabled and Basic strength > 0%."""
        try:
            return self.__m_cfg.m_get_settings().m_is_aec_effective(self.m_config_mode)
        except Exception:
            return False
        finally:
            pass

    def m_is_dereverb_effective(self) -> bool:
        """Return True when Room Dereverb is enabled with non-zero strength."""
        try:
            return self.__m_cfg.m_get_settings().m_is_dereverb_effective()
        except Exception:
            return False
        finally:
            pass

    def m_get_echo_reduction_db(self) -> float | None:
        """Return the echo reduction of the last published telemetry, or None."""
        try:
            custom = self.m_get_telemetry().m_to_dict().get(TelemetryKeys.CUSTOM_METRICS)
            if not isinstance(custom, dict):
                return None
            return JsonNumber.s_Float(custom.get(AecTelemetryKeys.ERLE_DB))
        except Exception:
            return None
        finally:
            pass

    def m_get_reference_device(self) -> str:
        """Return the loopback endpoint identifier this node wants to capture."""
        try:
            return self.__m_cfg.m_get_settings().m_ref_device
        except Exception:
            return AecConstants.DEFAULT_REF_DEVICE
        finally:
            pass

    def m_is_loopback_required(self) -> bool:
        """Return True when WASAPI loopback capture should be kept open for this node."""
        try:
            return self.m_is_enabled() and self.m_is_aec_effective()
        except Exception:
            return False
        finally:
            pass

    def m_get_latency_samples(self) -> int:
        """Return how far the output is behind the input; 0 while the sound passes through."""
        try:
            aec_on = self.m_is_aec_effective()
            if not aec_on and not self.m_is_dereverb_effective():
                return 0
            fifo = AecConstants.PBFDAF_BLOCK_SIZE if self.__m_is_framed else 0
            return fifo + self.__m_post.m_get_latency_samples(aec_on)
        except Exception:
            return 0
        finally:
            pass

    def __m_apply_settings(self) -> bool:
        """Hand the stored values to the engines; False if one of them refused."""
        try:
            settings = self.__m_cfg.m_get_settings()
            taken_over = (
                self.__m_dtd.m_set_sensitivity(settings.m_dtd_sensitivity),
                self.__m_pbfdaf.m_configure(self.m_sample_rate, settings.m_tail_ms),
                Aec_Configure_Post_Filter(self.__m_post, settings),
            )
            return all(taken_over)
        except Exception:
            return False
        finally:
            pass

    def m_apply_basic_macros(self) -> bool:
        """Derive the Advanced values from strength; False outside Basic, raises on failure."""
        try:
            if self.m_config_mode != NodeConfigMode.BASIC:
                return False
            self.m_parameters.update(self.__m_cfg.m_derive_basic())
            if not self.__m_apply_settings():
                raise RuntimeError(AecConstants.MSG_SETUP_FAILED)
            return True
        except Exception as exc:
            raise RuntimeError(f"AEC Basic strength was not applied: {exc}") from exc
        finally:
            pass

    def m_set_config_mode(self, mode: NodeConfigMode) -> bool:
        """Set configuration mode and enforce Basic macro derivations when entering BASIC."""
        try:
            res = super().m_set_config_mode(mode)
            if mode == NodeConfigMode.BASIC:
                return self.m_apply_basic_macros() and res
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
        """Atomically apply batch updates, letting Basic aecStrength derive Advanced keys."""
        try:
            res = super().m_apply_parameter_batch(params, enabled=enabled, mode=mode)
            should_derive = bool(params) or mode is not None
            derives = self.m_config_mode == NodeConfigMode.BASIC and should_derive
            if res.m_is_ok() and derives:
                self.m_apply_basic_macros()
            return res
        except Exception as exc:
            return ServiceResult.s_Err(
                f"AEC batch update failed: {exc}", code=StatusCode.ERROR, data=False
            )
        finally:
            pass

    def m_reset(self) -> bool:
        """Reset delay lock, adaptive weights, DTD hold, framer FIFOs, and STFT post-filter."""
        try:
            super().m_reset()
            self.__m_switch_fade.m_reset()
            self.__m_delay_est.m_reset()
            self.__m_dtd.m_reset()
            self.__m_pbfdaf.m_reset()
            self.__m_post.m_reset()
            self.__m_framer.m_reset()
            self.__m_hop_echo.fill(DspConstants.ZERO)
            self.__m_ref_len = 0
            self.__m_ref_active = False
            self.__m_was_active = False
            self.__m_was_aec_on = False
            self.__m_is_framed = True
            return Aec_Publish_Idle_Telemetry(self.m_telemetry)
        except Exception:
            return False
        finally:
            pass

    def m_validate_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Side-effect-free check of m_set_parameter: a batch is checked before any is set."""
        try:
            parsed = self.__m_cfg.m_parse(param_name, value)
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
        """Validate and apply all Basic macro and Advanced AEC/Dereverb parameters."""
        try:
            parsed = self.__m_cfg.m_parse(param_name, value)
            canonical = parsed.m_get_data()
            if parsed.m_is_err():
                return ServiceResult.s_Err(
                    parsed.m_get_message(), code=parsed.m_get_code(), data=False
                )
            changed = self.__m_cfg.m_store(param_name, canonical, self.m_config_mode)
            if changed and not self.__m_apply_settings():
                return ServiceResult.s_Err(
                    AecConstants.MSG_SETUP_FAILED, code=StatusCode.ERROR, data=False
                )
            self.m_parameters.update(changed)
            return super().m_set_parameter(param_name, canonical)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Failed setting AEC parameter: {exc}", code=StatusCode.ERROR, data=False
            )
        finally:
            pass

    def m_prepare_resume(self) -> int:
        """Clear queued audio before the next block; keep the learned echo path and delay."""
        try:
            self.__m_switch_fade.m_reset()  # the bypass blends for both
            if not self.m_is_aec_effective() and not self.m_is_dereverb_effective():
                return 0
            self.__m_was_active = False
            self.__m_was_aec_on = False
            return AecConstants.RESUME_WARMUP_SAMPLES
        except Exception as exc:
            raise RuntimeError(f"EchoCancellationNode resume failed: {exc}") from exc
        finally:
            pass

    def __m_run_hop_pipeline(
        self,
        mic_hop: np.ndarray,
        ref_hop: np.ndarray,
        aligned_hop: np.ndarray,
        error_hop: np.ndarray,
        echo_hop: np.ndarray,
        out_hop: np.ndarray,
        aec_on: bool,
    ) -> bool:
        """Run one 128-sample hop through GCC-PHAT, DTD, PBFDAF, and Wiener post-filter."""
        try:
            erle_db = DspConstants.ZERO
            settings = self.__m_cfg.m_get_settings()
            if aec_on:
                tail_spl = self.__m_pbfdaf.m_get_partitions() * AecConstants.PBFDAF_BLOCK_SIZE
                self.__m_delay_est.m_push_and_align(
                    ref_in=ref_hop,
                    mic_in=mic_hop,
                    aligned_out=aligned_hop,
                    manual_ms=settings.m_manual_delay_ms,
                    auto_mode=(settings.m_delay_mode == AecDelayMode.AUTO),
                    current_erle_db=self.__m_pbfdaf.m_get_erle_db(),
                    tail_samples=tail_spl,
                    dtd_active=self.__m_dtd.m_is_double_talk(),
                    has_ref=self.__m_ref_active,
                    divergence_resets=self.__m_pbfdaf.m_get_divergence_resets(),
                )
                if self.__m_delay_est.m_consume_delay_jump():
                    self.__m_pbfdaf.m_reset()
                    self.__m_dtd.m_reset()
                    self.__m_post.m_notify_linear_reset()
                    echo_hop.fill(DspConstants.ZERO)
                erle_db = self.__m_pbfdaf.m_process_hop(
                    mic_hop=mic_hop,
                    ref_hop=aligned_hop,
                    step_size=settings.m_step_size,
                    divergence_guard=settings.m_divergence_guard,
                    err_out=error_hop,
                    echo_out=echo_hop,
                    dtd=self.__m_dtd,
                    has_ref=self.__m_ref_active,
                )
            else:
                np.copyto(error_hop, mic_hop, casting="unsafe")
                echo_hop.fill(DspConstants.ZERO)

            self.__m_post.m_process_hop(
                err_hop=error_hop,
                echo_hop=echo_hop,
                aec_active=(aec_on and self.__m_ref_active),
                out_hop=out_hop,
                stft_required=aec_on,
                dtd_active=self.__m_dtd.m_is_double_talk(),
                aligned_ref=(aligned_hop if aec_on else None),
                linear_erle_db=erle_db,
                keep_path=self.__m_is_fading_out,
            )
            return True
        except Exception as exc:
            raise RuntimeError(f"AEC 128-hop pipeline failed: {exc}") from exc
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Execute delay alignment + Dual-Filter PBFDAF + shared-STFT RES/Dereverb.

        Both features off means untouched sound; that switch is blended like a bypass.
        """
        try:
            block_length = int(audio_buffer.shape[0])
            if block_length <= 0:
                return audio_buffer
            aec_on = self.m_is_aec_effective()
            derev_on = self.m_is_dereverb_effective()
            action = self.__m_switch_fade.m_begin_block(aec_on or derev_on)
            if action == BypassAction.PASSTHROUGH:
                self.__m_was_active = self.__m_was_aec_on = False
                Aec_Publish_Idle_Telemetry(self.m_telemetry)
                return audio_buffer
            if action == BypassAction.RESUME:
                self.__m_switch_fade.m_start_warmup(AecConstants.RESUME_WARMUP_SAMPLES)
            self.__m_is_fading_out = not aec_on and not derev_on
            if self.__m_is_fading_out:
                aec_on = self.__m_was_aec_on  # blend out what was heard until now

            if not self.__m_was_active:
                self.__m_framer.m_reset()
                self.__m_post.m_reset()
                self.__m_hop_echo.fill(DspConstants.ZERO)
                self.__m_was_active = True
            if aec_on and not self.__m_was_aec_on and not Aec_Clear_Reference_History(
                self.__m_delay_est, self.__m_dtd, self.__m_pbfdaf, self.__m_post
            ):
                raise RuntimeError("old speaker sound could not be cleared")
            self.__m_was_aec_on = aec_on

            if not self.__m_bank.m_ensure(block_length):
                raise RuntimeError("scratch buffers cannot be grown")
            SampleSanitizer.s_SanitizeInto(audio_buffer, self.__m_bank.m_mic_clean)
            if self.__m_ref_len < block_length:
                self.__m_bank.m_ref_buf[:block_length].fill(DspConstants.ZERO)
            ref_slice = self.__m_bank.m_ref_buf[:block_length]

            hop = AecConstants.PBFDAF_BLOCK_SIZE
            self.__m_is_framed = block_length != hop or not self.__m_framer.m_is_clean_aligned()
            if not self.__m_is_framed:
                self.__m_run_hop_pipeline(
                    mic_hop=self.__m_bank.m_mic_clean[:hop], ref_hop=ref_slice[:hop],
                    aligned_hop=self.__m_hop_aligned, error_hop=self.__m_hop_err,
                    echo_hop=self.__m_hop_echo, out_hop=self.__m_bank.m_out_buf[:hop],
                    aec_on=aec_on,
                )
            else:
                for start in range(0, block_length, AecConstants.HOP_QUEUE_STEP_SAMPLES):
                    count = min(AecConstants.HOP_QUEUE_STEP_SAMPLES, block_length - start)
                    stop = start + count
                    pushed = self.__m_framer.m_push_pair(
                        self.__m_bank.m_mic_clean[start:stop], ref_slice[start:stop], count
                    )
                    while self.__m_framer.m_pop_hop_pair(self.__m_hop_mic, self.__m_hop_ref):
                        self.__m_run_hop_pipeline(
                            mic_hop=self.__m_hop_mic, ref_hop=self.__m_hop_ref,
                            aligned_hop=self.__m_hop_aligned, error_hop=self.__m_hop_err,
                            echo_hop=self.__m_hop_echo, out_hop=self.__m_hop_out, aec_on=aec_on,
                        )
                        if self.__m_framer.m_push_output_hop(self.__m_hop_out) != hop:
                            raise RuntimeError(AecConstants.MSG_HOP_QUEUE_LOSS)
                    out_slice = self.__m_bank.m_out_buf[start:stop]
                    popped = self.__m_framer.m_pop_output(out_slice, count)
                    if pushed != count or popped != count:
                        raise RuntimeError(AecConstants.MSG_HOP_QUEUE_LOSS)

            Aec_Publish_Active_Telemetry(
                telemetry=self.m_telemetry, ref_slice=ref_slice, ref_active=self.__m_ref_active,
                aec_effective=aec_on, post=self.__m_post,
                delay_est=self.__m_delay_est, dtd=self.__m_dtd, pbfdaf=self.__m_pbfdaf,
            )
            processed = self.__m_bank.m_out_buf[:block_length]
            return self.__m_switch_fade.m_finish_block(audio_buffer, processed)
        except Exception as exc:
            raise RuntimeError(f"EchoCancellationNode processing failed: {exc}") from exc
        finally:
            pass
