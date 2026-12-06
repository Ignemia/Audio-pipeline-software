"""Real-time Dynamic Range Compressor & Uniform Vocal Leveler DSP node (Task 12-001).

Grounded in:
- docs/dsp_research/compressor_and_limiter.md (§3, §7.2-§7.6, §8)
- docs/dsp_research/compressor_node_validation.md (§2-§4)
"""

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
    CircularDelayLine,
    DspConstants,
    DspUnitConverter,
    DspValueValidator,
    KWeightingLoudnessMeter,
    LevelMeter,
    ParameterSmoother,
    ScratchBuffer,
)
from src.dsp_nodes.compressor.ballistics_smoother import CompressorBallisticsSmoother
from src.dsp_nodes.compressor.constants import CompressorConstants
from src.dsp_nodes.compressor.effective_profile import EffectiveCompressorProfile
from src.dsp_nodes.compressor.gain_computer import SoftKneeGainComputer
from src.dsp_nodes.compressor.keys import CompressorParamKeys, CompressorTelemetryKeys
from src.dsp_nodes.compressor.level_detector import CompressorLevelDetector
from src.dsp_nodes.compressor.macro_mapper import CompressorMacroMapper
from src.dsp_nodes.compressor.modes import CompressorDetectMode
from src.dsp_nodes.compressor.sidechain_hpf import CompressorSidechainFilter


class CompressorNode(AudioNode):
    """Log-domain feed-forward vocal compressor with SC-HPF, charge-form PDR, and upward lift."""

    def __init__(
        self,
        node_id: str = NodeIds.COMP,
        name: str = CompressorConstants.DEFAULT_NAME,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
    ) -> None:
        super().__init__(
            node_id=node_id,
            name=name,
            sample_rate=sample_rate,
            implementation_status=implementation_status,
        )
        self._thresh_db: float = CompressorConstants.DEFAULT_THRESH_DB
        self._ratio: float = CompressorConstants.DEFAULT_RATIO
        self._knee_db: float = CompressorConstants.DEFAULT_KNEE_DB
        self._attack_ms: float = CompressorConstants.DEFAULT_ATTACK_MS
        self._release_ms: float = CompressorConstants.DEFAULT_RELEASE_MS
        self._lookahead_ms: float = CompressorConstants.DEFAULT_LOOKAHEAD_MS
        self._makeup_db: float = CompressorConstants.DEFAULT_MAKEUP_DB
        self._whisper_boost_db: float = CompressorConstants.DEFAULT_WHISPER_BOOST_DB
        self._yell_tame_pct: float = CompressorConstants.DEFAULT_YELL_TAME_PCT
        self._target_vol_db: float = CompressorConstants.DEFAULT_TARGET_VOL_DB
        self._detect_mode: CompressorDetectMode = CompressorDetectMode.RMS
        self._rms_window_ms: float = CompressorConstants.DEFAULT_RMS_WINDOW_MS
        self._sidechain_hpf_hz: float = CompressorConstants.DEFAULT_SIDECHAIN_HPF_HZ
        self._auto_release: bool = CompressorConstants.DEFAULT_AUTO_RELEASE
        self._has_processed: bool = False

        self._sc_filter: CompressorSidechainFilter = CompressorSidechainFilter(
            sample_rate=sample_rate,
            hpf_hz=self._sidechain_hpf_hz,
        )
        self._detector: CompressorLevelDetector = CompressorLevelDetector(
            sample_rate=sample_rate,
            mode=self._detect_mode,
            rms_window_ms=self._rms_window_ms,
        )
        self._ballistics: CompressorBallisticsSmoother = CompressorBallisticsSmoother(
            sample_rate=sample_rate,
            attack_ms=self._attack_ms,
            release_ms=self._release_ms,
            auto_release=self._auto_release,
        )
        self._delay: CircularDelayLine = CircularDelayLine(
            max_delay_samples=CompressorConstants.MAX_DELAY_SAMPLES
        )
        self._mk_smoother: ParameterSmoother = ParameterSmoother(
            initial_value=self._makeup_db,
            sample_rate=sample_rate,
            smooth_ms=CompressorConstants.MAKEUP_SMOOTH_MS,
        )
        self._lufs: KWeightingLoudnessMeter = KWeightingLoudnessMeter(sample_rate=sample_rate)

        cap = CompressorConstants.INITIAL_SCRATCH_CAPACITY
        self._sanitized_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._delayed_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._sc_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._down_db_buf: np.ndarray = np.zeros(cap, dtype=np.float64)
        self._up_db_buf: np.ndarray = np.zeros(cap, dtype=np.float64)
        self._gr_target_buf: np.ndarray = np.zeros(cap, dtype=np.float64)
        self._up_target_buf: np.ndarray = np.zeros(cap, dtype=np.float64)
        self._gr_smooth_buf: np.ndarray = np.zeros(cap, dtype=np.float64)
        self._up_smooth_buf: np.ndarray = np.zeros(cap, dtype=np.float64)
        self._mk_buf: np.ndarray = np.zeros(cap, dtype=np.float64)
        self._total_gain_db_buf: np.ndarray = np.zeros(cap, dtype=np.float64)
        self._gain_lin_buf: np.ndarray = np.ones(cap, dtype=np.float32)
        self._out_buf: np.ndarray = np.zeros(cap, dtype=np.float32)
        self._init_default_parameters()

    def _init_default_parameters(self) -> bool:
        self._thresh_db = CompressorConstants.DEFAULT_THRESH_DB
        self._ratio = CompressorConstants.DEFAULT_RATIO
        self._knee_db = CompressorConstants.DEFAULT_KNEE_DB
        self._attack_ms = CompressorConstants.DEFAULT_ATTACK_MS
        self._release_ms = CompressorConstants.DEFAULT_RELEASE_MS
        self._lookahead_ms = CompressorConstants.DEFAULT_LOOKAHEAD_MS
        self._makeup_db = CompressorConstants.DEFAULT_MAKEUP_DB
        self._whisper_boost_db = CompressorConstants.DEFAULT_WHISPER_BOOST_DB
        self._yell_tame_pct = CompressorConstants.DEFAULT_YELL_TAME_PCT
        self._target_vol_db = CompressorConstants.DEFAULT_TARGET_VOL_DB
        self._detect_mode = CompressorDetectMode.RMS
        self._rms_window_ms = CompressorConstants.DEFAULT_RMS_WINDOW_MS
        self._sidechain_hpf_hz = CompressorConstants.DEFAULT_SIDECHAIN_HPF_HZ
        self._auto_release = CompressorConstants.DEFAULT_AUTO_RELEASE
        self.m_parameters = {
            CompressorParamKeys.THRESH: self._thresh_db,
            CompressorParamKeys.RATIO: self._ratio,
            CompressorParamKeys.KNEE: self._knee_db,
            CompressorParamKeys.ATTACK: self._attack_ms,
            CompressorParamKeys.RELEASE: self._release_ms,
            CompressorParamKeys.LOOKAHEAD: self._lookahead_ms,
            CompressorParamKeys.MAKEUP: self._makeup_db,
            CompressorParamKeys.WHISPER_BOOST: self._whisper_boost_db,
            CompressorParamKeys.YELL_TAME: self._yell_tame_pct,
            CompressorParamKeys.TARGET_VOL: self._target_vol_db,
            CompressorParamKeys.DETECT_MODE: self._detect_mode.value,
            CompressorParamKeys.RMS_WINDOW_MS: self._rms_window_ms,
            CompressorParamKeys.SIDECHAIN_HPF_HZ: self._sidechain_hpf_hz,
            CompressorParamKeys.AUTO_RELEASE: self._auto_release,
        }
        self._refresh_active_engines(snap_makeup=True)
        return True

    def _resolve_active_profile(self) -> EffectiveCompressorProfile:
        if self.m_config_mode == NodeConfigMode.BASIC:
            return CompressorMacroMapper.resolve_basic(
                whisper_boost_db=self._whisper_boost_db,
                yell_tame_pct=self._yell_tame_pct,
                target_vol_db=self._target_vol_db,
                knee_db=self._knee_db,
                release_ms=self._release_ms,
            )
        return CompressorMacroMapper.resolve_advanced(
            thresh_db=self._thresh_db,
            ratio=self._ratio,
            knee_db=self._knee_db,
            attack_ms=self._attack_ms,
            release_ms=self._release_ms,
            makeup_db=self._makeup_db,
        )

    def _refresh_active_engines(self, snap_makeup: bool = False) -> bool:
        profile = self._resolve_active_profile()
        self._sc_filter.configure(self.m_sample_rate, self._sidechain_hpf_hz)
        self._detector.configure(self.m_sample_rate, self._detect_mode, self._rms_window_ms)
        self._ballistics.configure(
            sample_rate=self.m_sample_rate,
            attack_ms=profile.attack_ms,
            release_ms=profile.release_ms,
            auto_release=self._auto_release,
        )
        self._mk_smoother.m_set_target(
            profile.makeup_db,
            immediate=snap_makeup or (not self._has_processed),
        )
        return True

    def _ensure_scratch(self, n: int) -> bool:
        if n <= self._sanitized_buf.shape[0]:
            return True
        cap = max(n, CompressorConstants.INITIAL_SCRATCH_CAPACITY)
        self._sanitized_buf = ScratchBuffer.s_Ensure(self._sanitized_buf, cap, fill=0.0)
        self._delayed_buf = ScratchBuffer.s_Ensure(self._delayed_buf, cap, fill=0.0)
        self._sc_buf = ScratchBuffer.s_Ensure(self._sc_buf, cap, fill=0.0)
        self._down_db_buf = ScratchBuffer.s_Ensure(self._down_db_buf, cap, fill=0.0)
        self._up_db_buf = ScratchBuffer.s_Ensure(self._up_db_buf, cap, fill=0.0)
        self._gr_target_buf = ScratchBuffer.s_Ensure(self._gr_target_buf, cap, fill=0.0)
        self._up_target_buf = ScratchBuffer.s_Ensure(self._up_target_buf, cap, fill=0.0)
        self._gr_smooth_buf = ScratchBuffer.s_Ensure(self._gr_smooth_buf, cap, fill=0.0)
        self._up_smooth_buf = ScratchBuffer.s_Ensure(self._up_smooth_buf, cap, fill=0.0)
        self._mk_buf = ScratchBuffer.s_Ensure(self._mk_buf, cap, fill=0.0)
        self._total_gain_db_buf = ScratchBuffer.s_Ensure(self._total_gain_db_buf, cap, fill=0.0)
        self._gain_lin_buf = ScratchBuffer.s_Ensure(
            self._gain_lin_buf, cap, fill=DspConstants.UNITY
        )
        self._out_buf = ScratchBuffer.s_Ensure(self._out_buf, cap, fill=0.0)
        return True

    def get_latency_samples(self) -> int:
        """Return integer lookahead delay latency in samples (0 at default 0.0 ms)."""
        return max(
            0,
            round(self._lookahead_ms * float(self.m_sample_rate) / DspConstants.MS_PER_SEC),
        )

    def get_transfer_curve(self) -> list[list[float]]:
        """Return static [input_dbfs, output_dbfs] transfer curve for active mode."""
        return SoftKneeGainComputer.sample_transfer_curve(self._resolve_active_profile())

    def m_set_config_mode(self, mode: NodeConfigMode) -> bool:
        """Switch between BASIC (decoupled macros + upward lift) and ADVANCED (pure downward)."""
        res = super().m_set_config_mode(mode)
        self._refresh_active_engines(snap_makeup=not self._has_processed)
        return res

    def m_set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Update sample rate across sidechain, detector, ballistics, makeup smoother, and LUFS."""
        res = super().m_set_sample_rate(sample_rate)
        if res.m_is_err():
            return res
        self._mk_smoother.m_configure(
            sample_rate=self.m_sample_rate,
            smooth_ms=CompressorConstants.MAKEUP_SMOOTH_MS,
        )
        self._lufs.m_configure(self.m_sample_rate)
        self._delay.m_configure(
            max_delay_samples=max(
                CompressorConstants.MAX_DELAY_SAMPLES, self.get_latency_samples() + 1
            )
        )
        self._refresh_active_engines(snap_makeup=True)
        return res

    @classmethod
    def _float_param_specs(cls) -> dict[str, tuple[float, float, str, str]]:
        """Return (min, max, error message, attribute) for every bounded float parameter."""
        return {
            CompressorParamKeys.THRESH: (
                CompressorConstants.MIN_THRESH_DB,
                CompressorConstants.MAX_THRESH_DB,
                CompressorConstants.MSG_INVALID_THRESH,
                "_thresh_db",
            ),
            CompressorParamKeys.RATIO: (
                CompressorConstants.MIN_RATIO,
                CompressorConstants.MAX_RATIO,
                CompressorConstants.MSG_INVALID_RATIO,
                "_ratio",
            ),
            CompressorParamKeys.KNEE: (
                CompressorConstants.MIN_KNEE_DB,
                CompressorConstants.MAX_KNEE_DB,
                CompressorConstants.MSG_INVALID_KNEE,
                "_knee_db",
            ),
            CompressorParamKeys.ATTACK: (
                CompressorConstants.MIN_ATTACK_MS,
                CompressorConstants.MAX_ATTACK_MS,
                CompressorConstants.MSG_INVALID_ATTACK,
                "_attack_ms",
            ),
            CompressorParamKeys.RELEASE: (
                CompressorConstants.MIN_RELEASE_MS,
                CompressorConstants.MAX_RELEASE_MS,
                CompressorConstants.MSG_INVALID_RELEASE,
                "_release_ms",
            ),
            CompressorParamKeys.LOOKAHEAD: (
                CompressorConstants.MIN_LOOKAHEAD_MS,
                CompressorConstants.MAX_LOOKAHEAD_MS,
                CompressorConstants.MSG_INVALID_LOOKAHEAD,
                "_lookahead_ms",
            ),
            CompressorParamKeys.MAKEUP: (
                CompressorConstants.MIN_MAKEUP_DB,
                CompressorConstants.MAX_MAKEUP_DB,
                CompressorConstants.MSG_INVALID_MAKEUP,
                "_makeup_db",
            ),
            CompressorParamKeys.WHISPER_BOOST: (
                CompressorConstants.MIN_WHISPER_BOOST_DB,
                CompressorConstants.MAX_WHISPER_BOOST_DB,
                CompressorConstants.MSG_INVALID_WHISPER_BOOST,
                "_whisper_boost_db",
            ),
            CompressorParamKeys.YELL_TAME: (
                CompressorConstants.MIN_YELL_TAME_PCT,
                CompressorConstants.MAX_YELL_TAME_PCT,
                CompressorConstants.MSG_INVALID_YELL_TAME,
                "_yell_tame_pct",
            ),
            CompressorParamKeys.TARGET_VOL: (
                CompressorConstants.MIN_TARGET_VOL_DB,
                CompressorConstants.MAX_TARGET_VOL_DB,
                CompressorConstants.MSG_INVALID_TARGET_VOL,
                "_target_vol_db",
            ),
            CompressorParamKeys.RMS_WINDOW_MS: (
                CompressorConstants.MIN_RMS_WINDOW_MS,
                CompressorConstants.MAX_RMS_WINDOW_MS,
                CompressorConstants.MSG_INVALID_RMS_WINDOW,
                "_rms_window_ms",
            ),
            CompressorParamKeys.SIDECHAIN_HPF_HZ: (
                CompressorConstants.MIN_SIDECHAIN_HPF_HZ,
                CompressorConstants.MAX_SIDECHAIN_HPF_HZ,
                CompressorConstants.MSG_INVALID_SC_HPF,
                "_sidechain_hpf_hz",
            ),
        }

    def m_validate_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Side-effect-free validation mirroring set_parameter (same validators and messages)."""
        float_specs = self._float_param_specs()
        if param_name in float_specs:
            lo, hi, msg, _attr = float_specs[param_name]
            parsed = DspValueValidator.s_ParseFiniteFloat(value, lo, hi, msg)
            if parsed.m_is_err() or parsed.m_get_data() is None:
                return ServiceResult.s_Err(
                    parsed.m_get_message(), code=parsed.m_get_code(), data=False
                )
        elif param_name == CompressorParamKeys.DETECT_MODE:
            if CompressorDetectMode.try_from_str(value) is None:
                return ServiceResult.s_Err(
                    CompressorConstants.MSG_INVALID_DETECT_MODE,
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
        elif param_name == CompressorParamKeys.AUTO_RELEASE:
            parsed_b = DspValueValidator.s_ParseBool(value, CompressorConstants.MSG_INVALID_BOOL)
            if parsed_b.m_is_err() or parsed_b.m_get_data() is None:
                return ServiceResult.s_Err(
                    parsed_b.m_get_message(), code=parsed_b.m_get_code(), data=False
                )
        return super().m_validate_parameter(param_name, value)

    def m_set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Validate and apply a compressor parameter with immediate coefficient refresh."""
        float_specs = self._float_param_specs()
        if param_name in float_specs:
            lo, hi, msg, attr = float_specs[param_name]
            parsed = DspValueValidator.s_ParseFiniteFloat(value, lo, hi, msg)
            num = parsed.m_get_data()
            if parsed.m_is_err() or num is None:
                return ServiceResult.s_Err(
                    parsed.m_get_message(), code=parsed.m_get_code(), data=False
                )
            setattr(self, attr, num)
            self._refresh_active_engines()
            return super().m_set_parameter(param_name, num)

        if param_name == CompressorParamKeys.DETECT_MODE:
            mode = CompressorDetectMode.try_from_str(value)
            if mode is None:
                return ServiceResult.s_Err(
                    CompressorConstants.MSG_INVALID_DETECT_MODE,
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            self._detect_mode = mode
            self._refresh_active_engines()
            return super().m_set_parameter(param_name, mode.value)

        if param_name == CompressorParamKeys.AUTO_RELEASE:
            parsed_b = DspValueValidator.s_ParseBool(value, CompressorConstants.MSG_INVALID_BOOL)
            flag = parsed_b.m_get_data()
            if parsed_b.m_is_err() or flag is None:
                return ServiceResult.s_Err(
                    parsed_b.m_get_message(), code=parsed_b.m_get_code(), data=False
                )
            self._auto_release = flag
            self._refresh_active_engines()
            return super().m_set_parameter(param_name, flag)

        return super().m_set_parameter(param_name, value)

    def m_clear_parameters(self) -> bool:
        """Restore calibrated default parameters and clear DSP state before hydration."""
        res = super().m_clear_parameters()
        self._init_default_parameters()
        self.m_reset()
        return res

    def m_reset(self) -> bool:
        """Reset base telemetry, sidechain filter, detectors, ballistics, delay, makeup, and LUFS.

        Mirrors ``PeakLimiterNode.reset``: the base reset clears execution timing and the
        peak/RMS level pair, then the published compressor meters are returned to idle so a
        settings reset never shows pre-reset levels (docs/dsp_research/compressor_node_validation.md
        section 5).
        """
        base_ok = super().m_reset()
        self._has_processed = False
        self._sc_filter.reset()
        self._detector.reset()
        self._ballistics.reset()
        self._delay.m_reset()
        self._lufs.m_reset()
        profile = self._resolve_active_profile()
        self._mk_smoother.m_reset(profile.makeup_db)
        idle_ok = self._publish_idle_telemetry(profile)
        return base_ok and idle_ok

    def _publish_idle_telemetry(self, profile: EffectiveCompressorProfile) -> bool:
        """Publish the idle meter state: silent levels, no gain change, makeup at its rest value."""
        silence = DspBaseConstants.SILENCE_DBFS
        rest_makeup = round(profile.makeup_db, 2)
        self.m_telemetry.m_set_custom_metric(CompressorTelemetryKeys.INPUT_DBFS, silence)
        self.m_telemetry.m_set_custom_metric(CompressorTelemetryKeys.OUTPUT_DBFS, silence)
        self.m_telemetry.m_set_custom_metric(
            CompressorTelemetryKeys.GAIN_REDUCTION_DB, DspConstants.ZERO
        )
        self.m_telemetry.m_set_custom_metric(
            CompressorTelemetryKeys.WHISPER_BOOST_DB, DspConstants.ZERO
        )
        self.m_telemetry.m_set_custom_metric(CompressorTelemetryKeys.MAKEUP_DB, rest_makeup)
        self.m_telemetry.m_set_custom_metric(CompressorTelemetryKeys.TOTAL_GAIN_DB, rest_makeup)
        self.m_telemetry.m_set_custom_metric(
            CompressorTelemetryKeys.MOMENTARY_LUFS, self._lufs.m_get_momentary_lufs()
        )
        self.m_telemetry.m_set_custom_metric(CompressorTelemetryKeys.IS_COMPRESSING, False)
        self.m_telemetry.m_set_custom_metric(CompressorTelemetryKeys.IS_BOOSTING_WHISPERS, False)
        self._publish_descriptor_telemetry(profile)
        return True

    def m_create_audition_clone(self) -> AudioNode:
        """Build an isolated audition clone sharing config via _clone_by_construction."""
        return self.m_clone_by_construction()

    def _publish_telemetry(
        self,
        n: int,
        profile: EffectiveCompressorProfile,
        momentary_lufs: float,
    ) -> bool:
        in_dbfs = LevelMeter.s_RmsDbfs(self._sanitized_buf[:n])
        out_dbfs = LevelMeter.s_RmsDbfs(self._out_buf[:n])
        max_gr_pos = float(np.max(self._gr_smooth_buf[:n]))
        max_up_pos = float(np.max(self._up_smooth_buf[:n]))
        end_mk = float(self._mk_buf[n - 1])
        end_tot = float(self._total_gain_db_buf[n - 1])
        self.m_telemetry.m_set_custom_metric(CompressorTelemetryKeys.INPUT_DBFS, round(in_dbfs, 2))
        self.m_telemetry.m_set_custom_metric(
            CompressorTelemetryKeys.OUTPUT_DBFS, round(out_dbfs, 2)
        )
        self.m_telemetry.m_set_custom_metric(
            CompressorTelemetryKeys.GAIN_REDUCTION_DB, round(-max_gr_pos, 2)
        )
        self.m_telemetry.m_set_custom_metric(
            CompressorTelemetryKeys.WHISPER_BOOST_DB, round(max_up_pos, 2)
        )
        self.m_telemetry.m_set_custom_metric(CompressorTelemetryKeys.MAKEUP_DB, round(end_mk, 2))
        self.m_telemetry.m_set_custom_metric(
            CompressorTelemetryKeys.TOTAL_GAIN_DB, round(end_tot, 2)
        )
        self.m_telemetry.m_set_custom_metric(
            CompressorTelemetryKeys.MOMENTARY_LUFS, round(momentary_lufs, 2)
        )
        self.m_telemetry.m_set_custom_metric(
            CompressorTelemetryKeys.IS_COMPRESSING,
            max_gr_pos > CompressorConstants.ACTIVE_GR_THRESHOLD_DB,
        )
        self.m_telemetry.m_set_custom_metric(
            CompressorTelemetryKeys.IS_BOOSTING_WHISPERS,
            max_up_pos > CompressorConstants.ACTIVE_UPWARD_THRESHOLD_DB,
        )
        self._publish_descriptor_telemetry(profile)
        return True

    def _publish_descriptor_telemetry(self, profile: EffectiveCompressorProfile) -> bool:
        self.m_telemetry.m_set_custom_metric(
            CompressorTelemetryKeys.DETECT_MODE, self._detect_mode.value
        )
        self.m_telemetry.m_set_custom_metric(
            CompressorTelemetryKeys.EFFECTIVE_THRESH_DB, round(profile.thresh_db, 2)
        )
        self.m_telemetry.m_set_custom_metric(
            CompressorTelemetryKeys.EFFECTIVE_RATIO, round(profile.ratio, 2)
        )
        self.m_telemetry.m_set_custom_metric(
            CompressorTelemetryKeys.LATENCY_SAMPLES, self.get_latency_samples()
        )
        self.m_telemetry.m_set_custom_metric(
            CompressorTelemetryKeys.AUTO_RELEASE, self._auto_release
        )
        return True

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        n = int(audio_buffer.shape[0])
        if n == 0:
            return audio_buffer
        self._ensure_scratch(n)
        sanitized = self._sanitized_buf[:n]
        DspUnitConverter.s_SanitizeInto(audio_buffer, sanitized)
        profile = self._resolve_active_profile()

        self._delay.m_write_and_read(sanitized, self._delayed_buf[:n], self.get_latency_samples())

        self._sc_filter.process_into(sanitized, self._sc_buf, n)
        self._detector.detect_downward_db_into(self._sc_buf, self._down_db_buf, n)
        SoftKneeGainComputer.compute_downward_gr_into(
            self._down_db_buf,
            self._gr_target_buf,
            n,
            profile.thresh_db,
            profile.ratio,
            profile.knee_db,
        )

        # The 28 ms upward RMS detector tracks the sidechain on EVERY block, even while the
        # boost is inactive, so toggling whisperBoost or Basic/Advanced resumes from the true
        # recent energy instead of stale pre-toggle energy (compressor_node_validation.md s.5).
        self._detector.detect_upward_rms_db_into(self._sc_buf, self._up_db_buf, n)
        if profile.upward_max_db > DspConstants.ZERO:
            SoftKneeGainComputer.compute_upward_boost_into(
                self._up_db_buf,
                self._up_target_buf,
                n,
                profile.upward_max_db,
                profile.upward_ratio,
                profile.upward_thresh_db,
                profile.upward_floor_db,
                profile.upward_cutoff_db,
            )
        else:
            self._up_target_buf[:n].fill(DspConstants.ZERO)

        self._ballistics.smooth_into(
            self._gr_target_buf,
            self._up_target_buf,
            self._gr_smooth_buf,
            self._up_smooth_buf,
            n,
        )
        self._mk_smoother.m_fill_ramp(self._mk_buf[:n], n)

        tot = self._total_gain_db_buf[:n]
        np.negative(self._gr_smooth_buf[:n], out=tot)
        np.add(tot, self._up_smooth_buf[:n], out=tot)
        np.add(tot, self._mk_buf[:n], out=tot)
        DspUnitConverter.s_DbToLinearInto(tot, self._gain_lin_buf[:n])
        np.multiply(self._delayed_buf[:n], self._gain_lin_buf[:n], out=self._out_buf[:n])

        momentary_lufs = self._lufs.m_process_block(self._out_buf, n)
        self._has_processed = True
        self._publish_telemetry(n, profile, momentary_lufs)
        return self._out_buf[:n]
