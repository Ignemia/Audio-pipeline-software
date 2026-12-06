"""Partitioned-Block Frequency-Domain Speaker AEC, GCC-PHAT Delay Estimator & Shared-STFT Room
Dereverb.

Grounded in docs/dsp_research/acoustic_echo_cancellation.md (Soo & Pang 1990, Ochiai et al. 1977,
Valin 2007 continuous per-bin step, Knapp & Carter 1976 GCC-PHAT, WebRTC AEC3 subtractive RES,
Cohen & Berdugo 2002 MCRA + Habets et al. 2009 LRSV Dereverb, and van Waterschoot & Moonen 2011).
"""

import numpy as np

from src.dsp_core import (
    AudioNode,
    DspBaseConstants,
    ILoopbackConsumer,
    IReferenceAwareNode,
    NodeConfigMode,
    NodeIds,
    NodeImplementationStatus,
    ServiceResult,
    StatusCode,
)
from src.dsp_math import (
    AudioHopFramer,
    DspConstants,
    DspUnitConverter,
    DspValueValidator,
    LevelMeter,
    ScratchBuffer,
)
from src.dsp_nodes.aec.bulk_delay_estimator import BulkDelayEstimator
from src.dsp_nodes.aec.constants import AecConstants
from src.dsp_nodes.aec.double_talk_detector import DoubleTalkDetector
from src.dsp_nodes.aec.keys import AecParamKeys, AecTelemetryKeys
from src.dsp_nodes.aec.modes import AecDelayMode, AecOperatingState
from src.dsp_nodes.aec.pbfdaf_echo_canceller import PbfdafEchoCanceller
from src.dsp_nodes.aec.spectral_post_filter import SpectralPostFilterService


class EchoCancellationNode(AudioNode, IReferenceAwareNode, ILoopbackConsumer):
    """Combined Speaker-to-Mic AEC (WASAPI Loopback PBFDAF) and toggleable Room Dereverb node."""

    def __init__(
        self,
        node_id: str = NodeIds.AEC,
        name: str = "Echo Cancellation",
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
    ) -> None:
        super().__init__(
            node_id=node_id,
            name=name,
            sample_rate=sample_rate,
            implementation_status=implementation_status,
        )
        self._cancel_speaker_loop: bool = True
        self._ref_device: str = AecConstants.DEFAULT_REF_DEVICE
        self._aec_strength: float = AecConstants.DEFAULT_AEC_STRENGTH
        self._tail_ms: float = AecConstants.DEFAULT_TAIL_MS
        self._delay_mode: AecDelayMode = AecDelayMode.AUTO
        self._manual_delay_ms: float = AecConstants.MIN_DELAY_MS
        self._step_size: float = AecConstants.DEFAULT_STEP_SIZE
        self._dtd_sensitivity: float = AecConstants.DEFAULT_DTD_SENS
        self._res_depth_db: float = AecConstants.DEFAULT_RES_DEPTH_DB
        self._gain_floor_db: float = AecConstants.DEFAULT_GAIN_FLOOR_DB
        self._dereverb_enabled: bool = False
        self._dereverb_strength: float = AecConstants.DEFAULT_DEREVERB_STRENGTH
        self._room_rt60_ms: float = AecConstants.DEFAULT_RT60_MS
        self._early_reflect_ms: float = AecConstants.DEFAULT_EARLY_REFLECT_MS
        self._divergence_guard: bool = True

        self._delay_est: BulkDelayEstimator = BulkDelayEstimator(sample_rate=sample_rate)
        self._dtd: DoubleTalkDetector = DoubleTalkDetector(sensitivity=self._dtd_sensitivity)
        self._pbfdaf: PbfdafEchoCanceller = PbfdafEchoCanceller(
            sample_rate=sample_rate,
            tail_ms=self._tail_ms,
        )
        self._post: SpectralPostFilterService = SpectralPostFilterService(sample_rate=sample_rate)
        self._framer: AudioHopFramer = AudioHopFramer(hop_size=AecConstants.PBFDAF_BLOCK_SIZE)
        self._was_active: bool = False

        cap = AecConstants.INITIAL_SCRATCH_CAPACITY
        hop = AecConstants.PBFDAF_BLOCK_SIZE
        self._ref_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._ref_len: int = 0
        self._ref_active: bool = False
        self._mic_clean: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._ref_aligned: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._err_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._echo_est: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._out_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._hop_mic: np.ndarray = np.zeros(hop, dtype=np.float32)
        self._hop_ref: np.ndarray = np.zeros(hop, dtype=np.float32)
        self._hop_aligned: np.ndarray = np.zeros(hop, dtype=np.float32)
        self._hop_err: np.ndarray = np.zeros(hop, dtype=np.float32)
        self._hop_echo: np.ndarray = np.zeros(hop, dtype=np.float32)
        self._hop_out: np.ndarray = np.zeros(hop, dtype=np.float32)
        self._init_default_parameters()

    def _init_default_parameters(self) -> bool:
        """Populate default Basic + Advanced parameter dictionary cleanly."""
        self.m_parameters.update(
            {
                AecParamKeys.CANCEL_SPEAKER_LOOP: self._cancel_speaker_loop,
                AecParamKeys.REF_DEVICE: self._ref_device,
                AecParamKeys.AEC_STRENGTH: self._aec_strength,
                AecParamKeys.TAIL_MS: self._tail_ms,
                AecParamKeys.DELAY_MODE: self._delay_mode.value,
                AecParamKeys.MANUAL_DELAY_MS: self._manual_delay_ms,
                AecParamKeys.STEP_SIZE: self._step_size,
                AecParamKeys.DTD_SENSITIVITY: self._dtd_sensitivity,
                AecParamKeys.RES_DEPTH_DB: self._res_depth_db,
                AecParamKeys.GAIN_FLOOR_DB: self._gain_floor_db,
                AecParamKeys.DEREVERB_ENABLED: self._dereverb_enabled,
                AecParamKeys.DEREVERB_STRENGTH: self._dereverb_strength,
                AecParamKeys.ROOM_RT60_MS: self._room_rt60_ms,
                AecParamKeys.EARLY_REFLECT_MS: self._early_reflect_ms,
                AecParamKeys.DIVERGENCE_GUARD: self._divergence_guard,
            }
        )
        self._sync_post_filter()
        return True

    def _sync_post_filter(self) -> bool:
        """Push post-filter config down cleanly."""
        return self._post.configure_post_params(
            res_depth_db=self._res_depth_db,
            gain_floor_db=self._gain_floor_db,
            dereverb_enabled=self._dereverb_enabled,
            dereverb_strength=self._dereverb_strength,
            room_rt60_ms=self._room_rt60_ms,
            early_reflect_ms=self._early_reflect_ms,
        )

    def _ensure_scratch_capacity(self, n: int) -> bool:
        """Grow pre-allocated arrays only if block size exceeds initial capacity."""
        self._ref_buf = ScratchBuffer.s_Ensure(self._ref_buf, n)
        self._mic_clean = ScratchBuffer.s_Ensure(self._mic_clean, n)
        self._ref_aligned = ScratchBuffer.s_Ensure(self._ref_aligned, n)
        self._err_buf = ScratchBuffer.s_Ensure(self._err_buf, n)
        self._echo_est = ScratchBuffer.s_Ensure(self._echo_est, n)
        self._out_buf = ScratchBuffer.s_Ensure(self._out_buf, n)
        return True

    def m_set_reference_buffer(self, ref_buffer: np.ndarray, has_signal: bool) -> bool:
        """Bind single-popped speaker loopback buffer without allocating on RT path."""
        n = int(ref_buffer.shape[0])
        self._ensure_scratch_capacity(n)
        DspUnitConverter.s_SanitizeInto(ref_buffer, self._ref_buf)
        self._ref_len = n
        self._ref_active = has_signal
        return True

    def m_has_reference_signal(self) -> bool:
        """Return True when active speaker loopback audio was supplied for current block."""
        return self._ref_active

    def m_set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Propagate sample rate updates to delay estimator, PBFDAF, and STFT post-filter."""
        res = super().m_set_sample_rate(sample_rate)
        if res.m_is_ok():
            self._delay_est.configure(self.m_sample_rate)
            self._pbfdaf.configure(self.m_sample_rate, self._tail_ms)
            self._post.configure_sample_rate(self.m_sample_rate)
        return res

    def m_clear_parameters(self) -> bool:
        """Reset all AEC fields and adaptive buffers before re-hydration or rollback."""
        res = super().m_clear_parameters()
        self._cancel_speaker_loop = True
        self._ref_device = AecConstants.DEFAULT_REF_DEVICE
        self._aec_strength = AecConstants.DEFAULT_AEC_STRENGTH
        self._tail_ms = AecConstants.DEFAULT_TAIL_MS
        self._delay_mode = AecDelayMode.AUTO
        self._manual_delay_ms = AecConstants.MIN_DELAY_MS
        self._step_size = AecConstants.DEFAULT_STEP_SIZE
        self._dtd_sensitivity = AecConstants.DEFAULT_DTD_SENS
        self._res_depth_db = AecConstants.DEFAULT_RES_DEPTH_DB
        self._gain_floor_db = AecConstants.DEFAULT_GAIN_FLOOR_DB
        self._dereverb_enabled = False
        self._dereverb_strength = AecConstants.DEFAULT_DEREVERB_STRENGTH
        self._room_rt60_ms = AecConstants.DEFAULT_RT60_MS
        self._early_reflect_ms = AecConstants.DEFAULT_EARLY_REFLECT_MS
        self._divergence_guard = True
        self._dtd.set_sensitivity(self._dtd_sensitivity)
        self._pbfdaf.configure(self.m_sample_rate, self._tail_ms)
        self._sync_post_filter()
        return res

    def is_aec_effective(self) -> bool:
        """Return True when speaker cancellation is enabled and Basic strength > 0%."""
        if not self._cancel_speaker_loop:
            return False
        return not (
            self.m_config_mode == NodeConfigMode.BASIC and self._aec_strength <= DspConstants.ZERO
        )

    def is_dereverb_effective(self) -> bool:
        """Return True when Room Dereverb is enabled with non-zero strength."""
        return self._dereverb_enabled and self._dereverb_strength > DspConstants.ZERO

    def m_get_reference_device(self) -> str:
        """Return the loopback endpoint identifier this node wants to capture."""
        return self._ref_device

    def m_is_loopback_required(self) -> bool:
        """Return True when WASAPI loopback capture should be kept open for this node."""
        return self.m_is_enabled() and self.is_aec_effective()

    def apply_basic_macros(self) -> bool:
        """Derive effective stepSize, resDepthDb, and dtdSensitivity cleanly from Basic Mode
        strength.
        """
        if self.m_config_mode != NodeConfigMode.BASIC:
            return False
        if self._aec_strength <= DspConstants.ZERO:
            self._step_size = DspConstants.ZERO
            self._res_depth_db = DspConstants.ZERO
            self.m_parameters[AecParamKeys.STEP_SIZE] = AecConstants.BASIC_MIN_STEP_SIZE
            self.m_parameters[AecParamKeys.RES_DEPTH_DB] = DspConstants.ZERO
        else:
            frac = self._aec_strength / AecConstants.PERCENT_DIVISOR
            self._step_size = round(
                AecConstants.BASIC_MIN_STEP_SIZE + AecConstants.BASIC_SPAN_STEP_SIZE * frac, 4
            )
            self._res_depth_db = round(AecConstants.BASIC_MAX_RES_DEPTH_DB * frac, 2)
            self._dtd_sensitivity = round(
                AecConstants.BASIC_MIN_DTD_SENS + AecConstants.BASIC_SPAN_DTD_SENS * frac, 4
            )
            self.m_parameters[AecParamKeys.STEP_SIZE] = self._step_size
            self.m_parameters[AecParamKeys.RES_DEPTH_DB] = self._res_depth_db
            self.m_parameters[AecParamKeys.DTD_SENSITIVITY] = self._dtd_sensitivity
        self._dtd.set_sensitivity(self._dtd_sensitivity)
        self._sync_post_filter()
        return True

    def m_set_config_mode(self, mode: NodeConfigMode) -> bool:
        """Set configuration mode and enforce Basic macro derivations when entering BASIC."""
        res = super().m_set_config_mode(mode)
        if mode == NodeConfigMode.BASIC:
            self.apply_basic_macros()
        return res

    def m_apply_parameter_batch(
        self,
        params: dict[str, object],
        enabled: bool | None = None,
        mode: NodeConfigMode | None = None,
    ) -> ServiceResult[bool]:
        """Atomically apply batch updates, letting Basic Mode aecStrength override stale Advanced
        keys.
        """
        res = super().m_apply_parameter_batch(params, enabled=enabled, mode=mode)
        if res.m_is_ok() and self.m_config_mode == NodeConfigMode.BASIC:
            self.apply_basic_macros()
        return res

    def m_reset(self) -> bool:
        """Reset delay lock, adaptive weights, DTD hold, framer FIFOs, and STFT post-filter."""
        self._delay_est.reset()
        self._dtd.reset()
        self._pbfdaf.reset()
        self._post.reset()
        self._framer.m_reset()
        self._hop_echo.fill(DspConstants.ZERO)
        self._echo_est.fill(DspConstants.ZERO)
        self._ref_len = 0
        self._ref_active = False
        self._was_active = False
        return True

    def m_set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Validate and apply all Basic macro and Advanced AEC/Dereverb parameters."""
        if param_name == AecParamKeys.CANCEL_SPEAKER_LOOP:
            parsed = DspValueValidator.s_ParseBool(value, AecConstants.MSG_INVALID_BOOL)
            flag = parsed.m_get_data()
            if parsed.m_is_err() or flag is None:
                return ServiceResult.s_Err(
                    parsed.m_get_message(), code=parsed.m_get_code(), data=False
                )
            self._cancel_speaker_loop = flag
            return super().m_set_parameter(param_name, flag)

        if param_name == AecParamKeys.REF_DEVICE:
            if not isinstance(value, str):
                return ServiceResult.s_Err(
                    AecConstants.MSG_INVALID_REF_DEVICE,
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            self._ref_device = value.strip() or AecConstants.DEFAULT_REF_DEVICE
            return super().m_set_parameter(param_name, self._ref_device)

        if param_name == AecParamKeys.AEC_STRENGTH:
            parsed_s = DspValueValidator.s_ParseFiniteFloat(
                value,
                AecConstants.MIN_AEC_STRENGTH,
                AecConstants.MAX_AEC_STRENGTH,
                AecConstants.MSG_INVALID_STRENGTH,
            )
            pct = parsed_s.m_get_data()
            if parsed_s.m_is_err() or pct is None:
                return ServiceResult.s_Err(
                    parsed_s.m_get_message(), code=parsed_s.m_get_code(), data=False
                )
            self._aec_strength = pct
            if self.m_config_mode == NodeConfigMode.BASIC:
                self.apply_basic_macros()
            return super().m_set_parameter(param_name, pct)

        if param_name == AecParamKeys.TAIL_MS:
            parsed_t = DspValueValidator.s_ParseFiniteFloat(
                value,
                AecConstants.MIN_TAIL_MS,
                AecConstants.MAX_TAIL_MS,
                AecConstants.MSG_INVALID_TAIL,
            )
            tail = parsed_t.m_get_data()
            if parsed_t.m_is_err() or tail is None:
                return ServiceResult.s_Err(
                    parsed_t.m_get_message(), code=parsed_t.m_get_code(), data=False
                )
            self._tail_ms = tail
            self._pbfdaf.configure(self.m_sample_rate, tail)
            return super().m_set_parameter(param_name, tail)

        if param_name == AecParamKeys.DELAY_MODE:
            parsed_m = DspValueValidator.s_ParseStrChoice(
                value,
                (AecDelayMode.AUTO.value, AecDelayMode.MANUAL.value),
                AecConstants.MSG_INVALID_DELAY_MODE,
            )
            mode_str = parsed_m.m_get_data()
            if parsed_m.m_is_err() or mode_str is None:
                return ServiceResult.s_Err(
                    parsed_m.m_get_message(), code=parsed_m.m_get_code(), data=False
                )
            self._delay_mode = AecDelayMode(mode_str)
            return super().m_set_parameter(param_name, mode_str)

        if param_name == AecParamKeys.MANUAL_DELAY_MS:
            parsed_d = DspValueValidator.s_ParseFiniteFloat(
                value,
                AecConstants.MIN_DELAY_MS,
                AecConstants.MAX_DELAY_MS,
                AecConstants.MSG_INVALID_DELAY_MS,
            )
            d_ms = parsed_d.m_get_data()
            if parsed_d.m_is_err() or d_ms is None:
                return ServiceResult.s_Err(
                    parsed_d.m_get_message(), code=parsed_d.m_get_code(), data=False
                )
            self._manual_delay_ms = d_ms
            return super().m_set_parameter(param_name, d_ms)

        if param_name == AecParamKeys.STEP_SIZE:
            parsed_mu = DspValueValidator.s_ParseFiniteFloat(
                value,
                AecConstants.MIN_STEP_SIZE,
                AecConstants.MAX_STEP_SIZE,
                AecConstants.MSG_INVALID_STEP,
            )
            mu = parsed_mu.m_get_data()
            if parsed_mu.m_is_err() or mu is None:
                return ServiceResult.s_Err(
                    parsed_mu.m_get_message(), code=parsed_mu.m_get_code(), data=False
                )
            self._step_size = mu
            return super().m_set_parameter(param_name, mu)

        if param_name == AecParamKeys.DTD_SENSITIVITY:
            parsed_dtd = DspValueValidator.s_ParseFiniteFloat(
                value,
                AecConstants.MIN_DTD_SENS,
                AecConstants.MAX_DTD_SENS,
                AecConstants.MSG_INVALID_DTD,
            )
            sens = parsed_dtd.m_get_data()
            if parsed_dtd.m_is_err() or sens is None:
                return ServiceResult.s_Err(
                    parsed_dtd.m_get_message(), code=parsed_dtd.m_get_code(), data=False
                )
            self._dtd_sensitivity = sens
            self._dtd.set_sensitivity(sens)
            return super().m_set_parameter(param_name, sens)

        if param_name == AecParamKeys.RES_DEPTH_DB:
            parsed_res = DspValueValidator.s_ParseFiniteFloat(
                value,
                AecConstants.MIN_RES_DEPTH_DB,
                AecConstants.MAX_RES_DEPTH_DB,
                AecConstants.MSG_INVALID_RES,
            )
            depth = parsed_res.m_get_data()
            if parsed_res.m_is_err() or depth is None:
                return ServiceResult.s_Err(
                    parsed_res.m_get_message(), code=parsed_res.m_get_code(), data=False
                )
            self._res_depth_db = depth
            self._sync_post_filter()
            return super().m_set_parameter(param_name, depth)

        if param_name == AecParamKeys.GAIN_FLOOR_DB:
            parsed_fl = DspValueValidator.s_ParseFiniteFloat(
                value,
                AecConstants.MIN_GAIN_FLOOR_DB,
                AecConstants.MAX_GAIN_FLOOR_DB,
                AecConstants.MSG_INVALID_FLOOR,
            )
            fl = parsed_fl.m_get_data()
            if parsed_fl.m_is_err() or fl is None:
                return ServiceResult.s_Err(
                    parsed_fl.m_get_message(), code=parsed_fl.m_get_code(), data=False
                )
            self._gain_floor_db = fl
            self._sync_post_filter()
            return super().m_set_parameter(param_name, fl)

        if param_name == AecParamKeys.DEREVERB_ENABLED:
            parsed_de = DspValueValidator.s_ParseBool(value, AecConstants.MSG_INVALID_BOOL)
            de = parsed_de.m_get_data()
            if parsed_de.m_is_err() or de is None:
                return ServiceResult.s_Err(
                    parsed_de.m_get_message(), code=parsed_de.m_get_code(), data=False
                )
            self._dereverb_enabled = de
            self._sync_post_filter()
            return super().m_set_parameter(param_name, de)

        if param_name == AecParamKeys.DEREVERB_STRENGTH:
            parsed_ds = DspValueValidator.s_ParseFiniteFloat(
                value,
                AecConstants.MIN_DEREVERB_STRENGTH,
                AecConstants.MAX_DEREVERB_STRENGTH,
                AecConstants.MSG_INVALID_STRENGTH,
            )
            ds = parsed_ds.m_get_data()
            if parsed_ds.m_is_err() or ds is None:
                return ServiceResult.s_Err(
                    parsed_ds.m_get_message(), code=parsed_ds.m_get_code(), data=False
                )
            self._dereverb_strength = ds
            self._sync_post_filter()
            return super().m_set_parameter(param_name, ds)

        if param_name == AecParamKeys.ROOM_RT60_MS:
            parsed_rt = DspValueValidator.s_ParseFiniteFloat(
                value,
                AecConstants.MIN_RT60_MS,
                AecConstants.MAX_RT60_MS,
                AecConstants.MSG_INVALID_RT60,
            )
            rt = parsed_rt.m_get_data()
            if parsed_rt.m_is_err() or rt is None:
                return ServiceResult.s_Err(
                    parsed_rt.m_get_message(), code=parsed_rt.m_get_code(), data=False
                )
            self._room_rt60_ms = rt
            self._sync_post_filter()
            return super().m_set_parameter(param_name, rt)

        if param_name == AecParamKeys.EARLY_REFLECT_MS:
            parsed_er = DspValueValidator.s_ParseFiniteFloat(
                value,
                AecConstants.MIN_EARLY_REFLECT_MS,
                AecConstants.MAX_EARLY_REFLECT_MS,
                AecConstants.MSG_INVALID_EARLY,
            )
            er = parsed_er.m_get_data()
            if parsed_er.m_is_err() or er is None:
                return ServiceResult.s_Err(
                    parsed_er.m_get_message(), code=parsed_er.m_get_code(), data=False
                )
            self._early_reflect_ms = er
            self._sync_post_filter()
            return super().m_set_parameter(param_name, er)

        if param_name == AecParamKeys.DIVERGENCE_GUARD:
            parsed_dg = DspValueValidator.s_ParseBool(value, AecConstants.MSG_INVALID_BOOL)
            dg = parsed_dg.m_get_data()
            if parsed_dg.m_is_err() or dg is None:
                return ServiceResult.s_Err(
                    parsed_dg.m_get_message(), code=parsed_dg.m_get_code(), data=False
                )
            self._divergence_guard = dg
            return super().m_set_parameter(param_name, dg)

        return super().m_set_parameter(param_name, value)

    def m_create_audition_clone(self) -> AudioNode:
        """Create an isolated shadow copy preserving parameters with independent filter memory."""
        return self.m_clone_by_construction()

    def _publish_telemetry(self, ref_slice: np.ndarray, erle_db: float, derev_db: float) -> bool:
        """Update real-time diagnostic metrics for browser popup telemetry card."""
        ref_dbfs = LevelMeter.s_RmsDbfs(ref_slice)
        self.m_telemetry.m_set_custom_metric(AecTelemetryKeys.LOOPBACK_DBFS, round(ref_dbfs, 1))
        self.m_telemetry.m_set_custom_metric(AecTelemetryKeys.LOOPBACK_ACTIVE, self._ref_active)
        self.m_telemetry.m_set_custom_metric(
            AecTelemetryKeys.ESTIMATED_DELAY_MS,
            round(self._delay_est.get_estimated_delay_ms(), 1),
        )
        self.m_telemetry.m_set_custom_metric(
            AecTelemetryKeys.DELAY_LOCKED,
            self._delay_est.is_locked(),
        )
        self.m_telemetry.m_set_custom_metric(AecTelemetryKeys.ERLE_DB, round(erle_db, 1))
        self.m_telemetry.m_set_custom_metric(
            AecTelemetryKeys.DTD_ACTIVE, self._dtd.is_double_talk()
        )
        self.m_telemetry.m_set_custom_metric(
            AecTelemetryKeys.DEREVERB_REDUCTION_DB,
            round(derev_db, 1),
        )
        self.m_telemetry.m_set_custom_metric(
            AecTelemetryKeys.DIVERGENCE_RESETS,
            float(self._pbfdaf.get_divergence_resets()),
        )
        aec_state = AecOperatingState.from_runtime_flags(
            has_ref=(self.is_aec_effective() and self._ref_active),
            locked=self._delay_est.is_locked(),
            dtd=self._dtd.is_double_talk(),
        )
        self.m_telemetry.m_set_custom_metric(AecTelemetryKeys.AEC_STATE, aec_state.value)
        self.m_telemetry.m_set_custom_metric(
            AecTelemetryKeys.HOWL_BINS_SUPPRESSED,
            self._post.get_howl_bins_attenuated(),
        )
        return True

    def _run_128_hop_pipeline(
        self,
        mic_128: np.ndarray,
        ref_128: np.ndarray,
        aligned_128: np.ndarray,
        err_128: np.ndarray,
        echo_128: np.ndarray,
        out_128: np.ndarray,
        aec_on: bool,
    ) -> tuple[float, float]:
        """Run one aligned 128-sample hop through GCC-PHAT, DTD, Dual-Filter PBFDAF, and Wiener
        post-
        filter.
        """
        erle_db = DspConstants.ZERO
        if aec_on:
            self._delay_est.push_and_align(
                ref_in=ref_128,
                mic_in=mic_128,
                aligned_out=aligned_128,
                manual_ms=self._manual_delay_ms,
                auto_mode=(self._delay_mode == AecDelayMode.AUTO),
                current_erle_db=self._pbfdaf.get_erle_db(),
                tail_samples=self._pbfdaf.get_partitions() * AecConstants.PBFDAF_BLOCK_SIZE,
                dtd_active=self._dtd.is_double_talk(),
                has_ref=self._ref_active,
                divergence_resets=self._pbfdaf.get_divergence_resets(),
            )
            if self._delay_est.consume_delay_jump():
                self._pbfdaf.reset()
                self._dtd.reset()
                self._post.notify_linear_reset()
                echo_128.fill(DspConstants.ZERO)
            erle_db = self._pbfdaf.process_block(
                mic_blk=mic_128,
                aligned_ref=aligned_128,
                step_size=self._step_size,
                alpha_dtd=AecConstants.DTD_MAX_ALPHA,
                divergence_guard=self._divergence_guard,
                err_out=err_128,
                echo_out=echo_128,
                dtd=self._dtd,
                has_ref=self._ref_active,
            )
        else:
            np.copyto(err_128, mic_128, casting="unsafe")
            echo_128.fill(DspConstants.ZERO)

        derev_db = self._post.process_block(
            err_blk=err_128,
            echo_est=echo_128,
            aec_active=(aec_on and self._ref_active),
            out_blk=out_128,
            stft_required=aec_on,
            dtd_active=self._dtd.is_double_talk(),
            aligned_ref=(aligned_128 if aec_on else None),
            linear_erle_db=erle_db,
        )
        return (erle_db, derev_db)

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Execute delay alignment + Dual-Filter PBFDAF + shared-STFT RES/Dereverb for any block
        size.
        """
        n = int(audio_buffer.shape[0])
        if n <= 0:
            return audio_buffer
        aec_on = self.is_aec_effective()
        derev_on = self.is_dereverb_effective()
        if not aec_on and not derev_on:
            if self._was_active:
                self.m_reset()
            self.m_telemetry.m_set_custom_metric(
                AecTelemetryKeys.LOOPBACK_DBFS, DspBaseConstants.SILENCE_DBFS
            )
            self.m_telemetry.m_set_custom_metric(AecTelemetryKeys.LOOPBACK_ACTIVE, False)
            self.m_telemetry.m_set_custom_metric(AecTelemetryKeys.ERLE_DB, DspConstants.ZERO)
            self.m_telemetry.m_set_custom_metric(AecTelemetryKeys.DTD_ACTIVE, False)
            self.m_telemetry.m_set_custom_metric(
                AecTelemetryKeys.DEREVERB_REDUCTION_DB,
                DspConstants.ZERO,
            )
            self.m_telemetry.m_set_custom_metric(
                AecTelemetryKeys.AEC_STATE,
                AecOperatingState.IDLE_NO_REF.value,
            )
            self.m_telemetry.m_set_custom_metric(AecTelemetryKeys.HOWL_BINS_SUPPRESSED, 0)
            return audio_buffer

        if not self._was_active:
            self._framer.m_reset()
            self._post.reset()
            self._hop_echo.fill(DspConstants.ZERO)
            self._echo_est.fill(DspConstants.ZERO)
            self._was_active = True

        self._ensure_scratch_capacity(n)
        DspUnitConverter.s_SanitizeInto(audio_buffer, self._mic_clean)
        if self._ref_len < n:
            self._ref_buf[:n].fill(DspConstants.ZERO)
        ref_slice = self._ref_buf[:n]

        hop = AecConstants.PBFDAF_BLOCK_SIZE
        if n == hop and self._framer.m_is_clean_aligned():
            erle_db, derev_db = self._run_128_hop_pipeline(
                mic_128=self._mic_clean[:hop],
                ref_128=ref_slice[:hop],
                aligned_128=self._ref_aligned[:hop],
                err_128=self._err_buf[:hop],
                echo_128=self._echo_est[:hop],
                out_128=self._out_buf[:hop],
                aec_on=aec_on,
            )
            self._publish_telemetry(ref_slice, erle_db, derev_db)
            return self._out_buf[:hop]

        # Arbitrary block sizes (64, 139, 140, 256, etc.) framed seamlessly in constant-latency
        # 128-spl hops
        self._framer.m_push_pair(self._mic_clean, ref_slice, n)
        erle_db = self._pbfdaf.get_erle_db() if aec_on else DspConstants.ZERO
        derev_db = self._post.get_dereverb_reduction_db() if derev_on else DspConstants.ZERO
        while self._framer.m_has_hop():
            self._framer.m_pop_hop_pair(self._hop_mic, self._hop_ref)
            erle_db, derev_db = self._run_128_hop_pipeline(
                mic_128=self._hop_mic,
                ref_128=self._hop_ref,
                aligned_128=self._hop_aligned,
                err_128=self._hop_err,
                echo_128=self._hop_echo,
                out_128=self._hop_out,
                aec_on=aec_on,
            )
            self._framer.m_push_output_hop(self._hop_out)

        self._framer.m_pop_output(self._out_buf, n)
        self._publish_telemetry(ref_slice, erle_db, derev_db)
        return self._out_buf[:n]
