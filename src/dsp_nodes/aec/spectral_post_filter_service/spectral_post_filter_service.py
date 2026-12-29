"""Combined WebRTC subtractive Wiener RES, MCRA Habets Dereverb & Howl Guard in one STFT."""

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math import (
    DspConstants,
    DspPrimitiveConstants,
    DspUnitConverter,
    FftEngine,
    LevelMeter,
    OnePoleSmoother,
    StftFrameProcessor,
)
from src.dsp_nodes.aec.aec_constants import AecConstants
from src.dsp_nodes.aec.closed_loop_howl_suppressor import ClosedLoopHowlSuppressor
from src.dsp_nodes.aec.spectral_post_filter_service.dsp import Aec_Apply_Res_Spectral_Gain
from src.dsp_nodes.aec.stationary_psd_tracker import StationaryPsdTracker


class SpectralPostFilterService:
    """Combines WebRTC RES, MCRA Habets Dereverb & Howl Guard in one 512/128 STFT."""

    def __init__(self, sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE) -> None:
        """Initialize 512/128 STFT processors and spectral estimation buffers."""
        try:
            self.m_sample_rate: int = sample_rate
            self.__m_err_stft: StftFrameProcessor = StftFrameProcessor(
                fft_size=DspPrimitiveConstants.DEFAULT_STFT_SIZE,
                hop_size=DspPrimitiveConstants.DEFAULT_STFT_HOP,
            )
            self.__m_echo_stft: StftFrameProcessor = StftFrameProcessor(
                fft_size=DspPrimitiveConstants.DEFAULT_STFT_SIZE,
                hop_size=DspPrimitiveConstants.DEFAULT_STFT_HOP,
            )
            self.__m_ref_stft: StftFrameProcessor = StftFrameProcessor(
                fft_size=DspPrimitiveConstants.DEFAULT_STFT_SIZE,
                hop_size=DspPrimitiveConstants.DEFAULT_STFT_HOP,
            )
            bins = AecConstants.POST_BINS
            self.__m_squares: np.ndarray = np.zeros(
                DspPrimitiveConstants.DEFAULT_STFT_HOP, dtype=np.float32
            )
            self.__m_psd_ring: np.ndarray = np.zeros(
                (AecConstants.POST_PSD_RING_FRAMES, bins), dtype=np.float32
            )
            self.__m_ring_head: int = 0
            self.__m_reverb_psd: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_psd_err_smooth: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_psd_echo_smooth: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_psd_ref_hold: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_r_linear_buf: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_r_eff_buf: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_psd_transient: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_psd_tmp: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_sub_erle: np.ndarray = (
                np.ones(bins, dtype=np.float32) * AecConstants.RES_SUB_ERLE_INIT
            )
            self.__m_g_total: np.ndarray = np.ones(bins, dtype=np.float32)
            self.__m_g_term: np.ndarray = np.ones(bins, dtype=np.float32)
            self.__m_g_howl: np.ndarray = np.ones(bins, dtype=np.float32)
            self.__m_gain_smooth: np.ndarray = np.ones(bins, dtype=np.float32)
            self.__m_stat_tracker: StationaryPsdTracker = StationaryPsdTracker()
            self.__m_howl_guard: ClosedLoopHowlSuppressor = ClosedLoopHowlSuppressor()

            self.__m_cold_echo_hops: int = 0
            self.__m_low_erle_hops: int = 0
            self.__m_post_reset_hold_hops: int = 0

            self.__m_res_depth_db: float = AecConstants.DEFAULT_RES_DEPTH_DB
            self.__m_gain_floor_db: float = AecConstants.DEFAULT_GAIN_FLOOR_DB
            self.__m_dereverb_enabled: bool = AecConstants.DEFAULT_DEREVERB_ENABLED
            self.__m_dereverb_strength: float = AecConstants.DEFAULT_DEREVERB_STRENGTH
            self.__m_room_rt60_ms: float = AecConstants.DEFAULT_RT60_MS
            self.__m_early_reflect_ms: float = AecConstants.DEFAULT_EARLY_REFLECT_MS
            self.__m_uses_stft: bool = False
            self.__m_dereverb_reduction_db: float = DspConstants.ZERO
            self.__m_early_frames: int = 1
            self.__m_alpha_rt60: float = DspConstants.ZERO
            if not self.__m_update_reverb_timing():
                raise RuntimeError("Failed computing the reverberation timing")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing SpectralPostFilterService: {exc}") from exc
        finally:
            pass

    def m_configure_sample_rate(self, sample_rate: int) -> bool:
        """Update sample rate used for RT60 and early-reflection frame delay math."""
        try:
            self.m_sample_rate = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
            return all((self.__m_update_reverb_timing(), self.m_reset()))
        except Exception:
            return False
        finally:
            pass

    def m_configure_post_params(
        self,
        res_depth_db: float,
        gain_floor_db: float,
        dereverb_enabled: bool,
        dereverb_strength: float,
        room_rt60_ms: float,
        early_reflect_ms: float,
    ) -> bool:
        """Update RES and Room Dereverberation spectral parameters."""
        try:
            self.__m_res_depth_db = float(res_depth_db)
            self.__m_gain_floor_db = float(gain_floor_db)
            self.__m_dereverb_enabled = dereverb_enabled
            self.__m_dereverb_strength = float(dereverb_strength)
            self.__m_room_rt60_ms = float(room_rt60_ms)
            self.__m_early_reflect_ms = float(early_reflect_ms)
            return self.__m_update_reverb_timing()
        except Exception:
            return False
        finally:
            pass

    def __m_update_reverb_timing(self) -> bool:
        """Compute the early-reflection delay and the late-tail decay from settings and rate."""
        try:
            hop = DspPrimitiveConstants.DEFAULT_STFT_HOP
            early_hops = DspUnitConverter.s_MsToHops(
                self.__m_early_reflect_ms, self.m_sample_rate, hop
            )
            self.__m_early_frames = DspUnitConverter.s_Clamp(
                round(early_hops), 1, AecConstants.POST_PSD_RING_FRAMES - 1
            )
            self.__m_alpha_rt60 = DspUnitConverter.s_Rt60ToCoeff(
                self.__m_room_rt60_ms, hop, self.m_sample_rate
            )
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_dereverb_reduction_db(self) -> float:
        """Return smoothed Room Dereverb late-tail attenuation in positive dB."""
        try:
            return self.__m_dereverb_reduction_db
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    def m_get_howl_bins_attenuated(self) -> int:
        """Return count of narrowband howling bins notched on latest hop."""
        try:
            return self.__m_howl_guard.m_get_howl_bins_attenuated()
        except Exception:
            return 0
        finally:
            pass

    def __m_is_stft_used(self, aec_in_use: bool) -> bool:
        """Return True when dereverb or residual echo suppression needs the STFT."""
        try:
            suppresses = aec_in_use and self.__m_res_depth_db > DspConstants.ZERO
            dereverbs = self.__m_dereverb_strength > DspConstants.ZERO
            return (self.__m_dereverb_enabled and dereverbs) or suppresses
        except Exception as exc:
            raise RuntimeError(f"Post-filter path choice failed: {exc}") from exc
        finally:
            pass

    def m_get_latency_samples(self, aec_in_use: bool) -> int:
        """Return the overlap-add delay of the STFT; 0 while the sound skips it."""
        try:
            if not self.__m_is_stft_used(aec_in_use):
                return 0
            return DspPrimitiveConstants.DEFAULT_STFT_SIZE - DspPrimitiveConstants.DEFAULT_STFT_HOP
        except Exception:
            return 0
        finally:
            pass

    def m_notify_linear_reset(self) -> bool:
        """Arm post-reset non-linear render-envelope RES hold after PBFDAF resets."""
        try:
            self.__m_post_reset_hold_hops = AecConstants.RES_FALLBACK_POST_RESET_HOPS
            return True
        except Exception:
            return False
        finally:
            pass

    def m_clear_reference_history(self) -> bool:
        """Forget the stored speaker spectra; the microphone path keeps running."""
        try:
            self.__m_ref_stft.m_reset()
            self.__m_psd_ref_hold.fill(DspConstants.ZERO)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear STFT analysis/synthesis histories, PSD smoothers, MCRA, howl, and reverb."""
        try:
            self.__m_err_stft.m_reset()
            self.__m_echo_stft.m_reset()
            self.__m_ref_stft.m_reset()
            self.__m_psd_ring.fill(DspConstants.ZERO)
            self.__m_ring_head = 0
            self.__m_reverb_psd.fill(DspConstants.ZERO)
            self.__m_psd_err_smooth.fill(DspConstants.ZERO)
            self.__m_psd_echo_smooth.fill(DspConstants.ZERO)
            self.__m_psd_ref_hold.fill(DspConstants.ZERO)
            self.__m_r_linear_buf.fill(DspConstants.ZERO)
            self.__m_r_eff_buf.fill(DspConstants.ZERO)
            self.__m_psd_transient.fill(DspConstants.ZERO)
            self.__m_psd_tmp.fill(DspConstants.ZERO)
            self.__m_sub_erle.fill(AecConstants.RES_SUB_ERLE_INIT)
            self.__m_g_total.fill(DspConstants.UNITY)
            self.__m_g_term.fill(DspConstants.UNITY)
            self.__m_g_howl.fill(DspConstants.UNITY)
            self.__m_gain_smooth.fill(DspConstants.UNITY)
            self.__m_stat_tracker.m_reset()
            self.__m_howl_guard.m_reset()
            self.__m_cold_echo_hops = 0
            self.__m_low_erle_hops = 0
            self.__m_post_reset_hold_hops = 0
            self.__m_dereverb_reduction_db = DspConstants.ZERO
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_smooth_spectrum_3bin(self, src_psd: np.ndarray, dst_psd: np.ndarray) -> bool:
        """Apply light [0.2, 0.6, 0.2] inter-bin smoothing to prevent musical-noise tone spikes."""
        try:
            np.copyto(dst_psd, src_psd, casting="unsafe")
            side_w = AecConstants.POST_SPEC_SIDE_WEIGHT
            ctr_w = AecConstants.POST_SPEC_CENTER_WEIGHT
            dst_psd[1:-1] = side_w * src_psd[:-2] + ctr_w * src_psd[1:-1] + side_w * src_psd[2:]
            return True
        except Exception as exc:
            raise RuntimeError(f"Post-filter spectrum smoothing failed: {exc}") from exc
        finally:
            pass

    def __m_apply_dereverb_hop(self, gain_floor: float) -> bool:
        """Update Habets LRSV late-tail PSD estimator and apply dereverb suppression gain."""
        try:
            if not (self.__m_dereverb_enabled and self.__m_dereverb_strength > DspConstants.ZERO):
                self.__m_dereverb_reduction_db = DspConstants.ZERO
                return False
            self.__m_ring_head = (self.__m_ring_head + 1) % AecConstants.POST_PSD_RING_FRAMES
            np.copyto(
                self.__m_psd_ring[self.__m_ring_head],
                self.__m_psd_transient,
                casting="unsafe",
            )
            delayed_psd = self.__m_psd_ring[
                (self.__m_ring_head - self.__m_early_frames) % AecConstants.POST_PSD_RING_FRAMES
            ]
            alpha_rt60 = self.__m_alpha_rt60
            self.__m_reverb_psd = (
                alpha_rt60 * self.__m_reverb_psd
                + (DspConstants.UNITY - alpha_rt60) * AecConstants.DEREVERB_OVER_SUB * delayed_psd
            )
            strength_scale = self.__m_dereverb_strength / AecConstants.PERCENT_DIVISOR
            derev_floor = max(
                gain_floor,
                DspConstants.UNITY - AecConstants.DEREVERB_FLOOR_SPAN * strength_scale,
            )
            rev_ratio = self.__m_reverb_psd / (
                self.__m_psd_err_smooth + DspPrimitiveConstants.EPSILON
            )
            np.divide(
                DspConstants.UNITY,
                DspConstants.UNITY + strength_scale * rev_ratio,
                out=self.__m_g_term,
            )
            np.clip(self.__m_g_term, derev_floor, DspConstants.UNITY, out=self.__m_g_term)
            self.__m_g_total *= self.__m_g_term

            pre_pow = float(np.sum(self.__m_psd_err_smooth)) + DspPrimitiveConstants.EPSILON
            post_pow = (
                float(np.sum(self.__m_psd_err_smooth * np.square(self.__m_g_term)))
                + DspPrimitiveConstants.EPSILON
            )
            inst_red = max(
                DspConstants.ZERO, DspUnitConverter.s_PowerRatioToDb(pre_pow / post_pow)
            )
            self.__m_dereverb_reduction_db = OnePoleSmoother.s_Blend(
                self.__m_dereverb_reduction_db, inst_red, AecConstants.DEREVERB_TELEM_SMOOTH
            )
            return True
        except Exception as exc:
            raise RuntimeError(f"Dereverb gain failed: {exc}") from exc
        finally:
            pass

    def m_process_hop(
        self,
        err_hop: np.ndarray,
        echo_hop: np.ndarray,
        aec_active: bool,
        out_hop: np.ndarray,
        stft_required: bool,
        dtd_active: bool = False,
        aligned_ref: np.ndarray | None = None,
        linear_erle_db: float = DspConstants.ZERO,
        keep_path: bool = False,
    ) -> float:
        """Run 512/128 STFT analysis, RES * MCRA Dereverb * Howl guard, and OLA.

        One hop per call; it passes through while neither RES nor dereverb needs the STFT.
        keep_path: stay on the path of the last hop, so that the delay does not jump.
        """
        try:
            if not keep_path:
                self.__m_uses_stft = self.__m_is_stft_used(stft_required)
            if not self.__m_uses_stft:
                np.copyto(out_hop[: err_hop.shape[0]], err_hop, casting="unsafe")
                self.__m_dereverb_reduction_db = DspConstants.ZERO
                return DspConstants.ZERO

            hop = DspPrimitiveConstants.DEFAULT_STFT_HOP
            spec_err = self.__m_err_stft.m_analyze_block(err_hop)
            psd_inst = FftEngine.s_Power(spec_err)
            self.__m_smooth_spectrum_3bin(psd_inst, self.__m_psd_tmp)
            s_err = AecConstants.RES_POST_PSD_SMOOTH
            self.__m_psd_err_smooth = OnePoleSmoother.s_Blend(
                self.__m_psd_err_smooth, self.__m_psd_tmp, s_err
            )
            gain_floor = DspUnitConverter.s_DbToLinear(self.__m_gain_floor_db)
            self.__m_g_total.fill(DspConstants.UNITY)

            spec_echo = self.__m_echo_stft.m_analyze_block(echo_hop)
            psd_echo_inst = FftEngine.s_Power(spec_echo)
            self.__m_smooth_spectrum_3bin(psd_echo_inst, self.__m_psd_tmp)
            self.__m_psd_echo_smooth = OnePoleSmoother.s_Blend(
                self.__m_psd_echo_smooth, self.__m_psd_tmp, s_err
            )

            hold_decay = np.float32(AecConstants.RES_FALLBACK_HOLD_DECAY)
            if aligned_ref is not None:
                spec_ref = self.__m_ref_stft.m_analyze_block(aligned_ref[:hop])
                psd_ref = FftEngine.s_Power(spec_ref)
                np.maximum(psd_ref, hold_decay * self.__m_psd_ref_hold, out=self.__m_psd_ref_hold)
                ref_energy = LevelMeter.s_Power(aligned_ref[:hop], scratch=self.__m_squares)
            else:
                self.__m_psd_ref_hold *= hold_decay
                ref_energy = DspConstants.ZERO

            inst_erle_k = np.clip(
                (self.__m_psd_echo_smooth + self.__m_psd_err_smooth)
                / (self.__m_psd_err_smooth + DspPrimitiveConstants.EPSILON),
                DspConstants.UNITY,
                AecConstants.RES_SUB_ERLE_MAX,
            )
            echo_dom = (self.__m_psd_echo_smooth > AecConstants.RES_ECHO_DOM_MIN_PSD) & (
                self.__m_psd_echo_smooth
                > AecConstants.RES_ECHO_DOM_RATIO * self.__m_psd_err_smooth
            )
            self.__m_sub_erle = np.where(
                echo_dom,
                OnePoleSmoother.s_Blend(
                    self.__m_sub_erle, inst_erle_k, AecConstants.RES_SUB_ERLE_SMOOTH
                ),
                self.__m_sub_erle,
            )
            echo_energy = LevelMeter.s_Power(echo_hop[:hop], scratch=self.__m_squares)
            if aec_active and echo_energy <= AecConstants.POST_RES_MIN_ECHO_ENERGY:
                self.__m_cold_echo_hops += 1
            else:
                self.__m_cold_echo_hops = 0

            if (
                aec_active
                and not dtd_active
                and ref_energy > AecConstants.POST_RES_MIN_ECHO_ENERGY
                and linear_erle_db < AecConstants.RES_FALLBACK_MIN_ERLE_DB
            ):
                self.__m_low_erle_hops += 1
            else:
                self.__m_low_erle_hops = 0

            if (
                echo_energy > AecConstants.POST_RES_MIN_ECHO_ENERGY
                and linear_erle_db >= AecConstants.DELAY_RESET_BYPASS_ERLE_DB
            ):
                self.__m_post_reset_hold_hops = 0

            use_linear = (
                aec_active
                and self.__m_res_depth_db > DspConstants.ZERO
                and echo_energy > AecConstants.POST_RES_MIN_ECHO_ENERGY
            )
            use_fallback = (
                aec_active
                and self.__m_res_depth_db > DspConstants.ZERO
                and aligned_ref is not None
                and ref_energy > AecConstants.POST_RES_MIN_ECHO_ENERGY
                and (
                    self.__m_post_reset_hold_hops > 0
                    or self.__m_cold_echo_hops >= AecConstants.RES_FALLBACK_COLD_HOPS
                    or self.__m_low_erle_hops >= AecConstants.RES_FALLBACK_LOW_ERLE_HOPS
                )
            )
            Aec_Apply_Res_Spectral_Gain(
                psd_err_smooth=self.__m_psd_err_smooth,
                psd_echo_smooth=self.__m_psd_echo_smooth,
                psd_ref_hold=self.__m_psd_ref_hold,
                sub_erle=self.__m_sub_erle,
                r_linear_buf=self.__m_r_linear_buf,
                r_eff_buf=self.__m_r_eff_buf,
                g_term=self.__m_g_term,
                g_total=self.__m_g_total,
                res_depth_db=self.__m_res_depth_db,
                gain_floor=gain_floor,
                use_linear=use_linear,
                use_fallback=use_fallback,
                dtd_active=dtd_active,
            )
            if self.__m_post_reset_hold_hops > 0:
                self.__m_post_reset_hold_hops -= 1

            self.__m_stat_tracker.m_update_and_extract_transient(
                self.__m_psd_err_smooth, self.__m_psd_transient
            )
            self.__m_apply_dereverb_hop(gain_floor)
            self.__m_howl_guard.m_compute_gain(
                psd_raw=psd_inst,
                has_ref=aec_active,
                dtd_active=dtd_active,
                gain_floor=gain_floor,
                out_gain=self.__m_g_howl,
            )
            self.__m_g_total *= self.__m_g_howl
            np.clip(self.__m_g_total, gain_floor, DspConstants.UNITY, out=self.__m_g_total)
            self.__m_gain_smooth = OnePoleSmoother.s_BlendRiseFall(
                self.__m_gain_smooth,
                self.__m_g_total,
                rising=np.float32(AecConstants.POST_GAIN_RELEASE),
                falling=np.float32(AecConstants.POST_GAIN_ATTACK),  # a falling gain attacks
                tie_rises=True,
            )
            self.__m_err_stft.m_synthesize_block(spec_err * self.__m_gain_smooth, out_hop)
            return self.__m_dereverb_reduction_db
        except Exception as exc:
            raise RuntimeError(f"SpectralPostFilter 128-hop failed: {exc}") from exc
        finally:
            pass
