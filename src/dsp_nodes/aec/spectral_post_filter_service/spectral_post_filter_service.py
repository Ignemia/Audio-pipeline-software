"""Combined WebRTC subtractive Wiener RES, MCRA Habets Dereverb & Howl Guard in one STFT."""

import numpy as np

from src.dsp_core import BypassAction, DspBaseConstants
from src.dsp_math import (
    BypassCrossfader,
    DspConstants,
    DspPrimitiveConstants,
    DspUnitConverter,
    FftEngine,
    LevelMeter,
    OnePoleSmoother,
    StftFrameProcessor,
)
from src.dsp_nodes.aec.aec_constants import AecConstants
from src.dsp_nodes.aec.aec_settings import AecSettings
from src.dsp_nodes.aec.closed_loop_howl_suppressor import ClosedLoopHowlSuppressor
from src.dsp_nodes.aec.late_reverb_suppressor import LateReverbSuppressor
from src.dsp_nodes.aec.residual_echo_suppressor import ResidualEchoSuppressor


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
            self.__m_psd_mic: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_psd_tmp: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_psd_inst: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_psd_now: np.ndarray = np.zeros(bins, dtype=np.float32)  # echo, then speaker
            self.__m_spec_work: np.ndarray = np.zeros(bins, dtype=np.complex64)
            self.__m_work: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_alpha: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_is_rising: np.ndarray = np.zeros(bins, dtype=np.bool_)
            self.__m_g_total: np.ndarray = np.ones(bins, dtype=np.float32)
            self.__m_g_part: np.ndarray = np.ones(bins, dtype=np.float32)
            self.__m_gain_smooth: np.ndarray = np.ones(bins, dtype=np.float32)
            self.__m_settings: AecSettings = AecSettings()
            self.__m_echo: ResidualEchoSuppressor = ResidualEchoSuppressor()
            self.__m_reverb: LateReverbSuppressor = LateReverbSuppressor(sample_rate)
            self.__m_howl_guard: ClosedLoopHowlSuppressor = ClosedLoopHowlSuppressor()
            self.__m_uses_stft: bool = False
            self.__m_tracks_echo: bool = False  # the last hop followed echo and speaker
            self.__m_path_fade: BypassCrossfader = BypassCrossfader(sample_rate)
        except Exception as exc:
            raise RuntimeError(f"Failed initializing SpectralPostFilterService: {exc}") from exc
        finally:
            pass

    def m_configure_sample_rate(self, sample_rate: int) -> bool:
        """Update sample rate used for RT60 and early-reflection frame delay math."""
        try:
            self.m_sample_rate = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
            is_set = self.__m_reverb.m_configure(self.m_sample_rate, self.__m_settings)
            is_fade_set = self.__m_path_fade.m_configure(self.m_sample_rate)
            return self.m_reset() and is_set and is_fade_set
        except Exception:
            return False
        finally:
            pass

    def m_configure_post_params(self, settings: AecSettings) -> bool:
        """Take over the residual-echo and dereverb settings; False if a part refused them."""
        try:
            self.__m_settings = settings
            is_echo_set = self.__m_echo.m_configure(settings.m_res_depth_db)
            return self.__m_reverb.m_configure(self.m_sample_rate, settings) and is_echo_set
        except Exception:
            return False
        finally:
            pass

    def m_get_dereverb_reduction_db(self) -> float:
        """Return smoothed Room Dereverb late-tail attenuation in positive dB."""
        try:
            return self.__m_reverb.m_get_reduction_db()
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
            suppresses = aec_in_use and self.__m_echo.m_is_enabled()
            return suppresses or self.__m_settings.m_is_dereverb_effective()
        except Exception as exc:
            raise RuntimeError(f"Post-filter path choice failed: {exc}") from exc
        finally:
            pass

    def m_get_latency_samples(self, aec_in_use: bool) -> int:
        """Return the overlap-add delay of the STFT; 0 while the sound skips it."""
        try:
            if not self.__m_is_stft_used(aec_in_use):
                return 0
            return AecConstants.POST_OVERLAP_SAMPLES
        except Exception:
            return 0
        finally:
            pass

    def m_notify_linear_reset(self) -> bool:
        """Arm post-reset non-linear render-envelope RES hold after PBFDAF resets."""
        try:
            return self.__m_echo.m_notify_linear_reset()
        except Exception:
            return False
        finally:
            pass

    def m_clear_reference_history(self) -> bool:
        """Forget the stored speaker spectra; the microphone path keeps running."""
        try:
            is_cleared = self.__m_ref_stft.m_reset()
            return self.__m_echo.m_clear_reference_history() and is_cleared
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Forget all sound; the next hop takes its path without a blend."""
        try:
            is_fade_idle = self.__m_path_fade.m_reset()
            return self.__m_clear_spectra() and is_fade_idle
        except Exception:
            return False
        finally:
            pass

    def __m_clear_spectra(self) -> bool:
        """Clear STFT analysis/synthesis histories, PSD smoothers, MCRA, howl, and reverb."""
        try:
            self.__m_err_stft.m_reset()
            self.__m_echo_stft.m_reset()
            self.__m_ref_stft.m_reset()
            self.__m_psd_mic.fill(DspConstants.ZERO)
            self.__m_psd_tmp.fill(DspConstants.ZERO)
            self.__m_g_total.fill(DspConstants.UNITY)
            self.__m_g_part.fill(DspConstants.UNITY)
            self.__m_gain_smooth.fill(DspConstants.UNITY)
            parts = (
                self.__m_echo.m_reset(),
                self.__m_reverb.m_reset(),
                self.__m_howl_guard.m_reset(),
            )
            return all(parts)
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
            inner, term = dst_psd[1:-1], self.__m_work[1:-1]
            np.multiply(src_psd[:-2], side_w, out=inner)
            np.multiply(src_psd[1:-1], ctr_w, out=term)
            np.add(inner, term, out=inner)
            np.multiply(src_psd[2:], side_w, out=term)
            np.add(inner, term, out=inner)
            return True
        except Exception as exc:
            raise RuntimeError(f"Post-filter spectrum smoothing failed: {exc}") from exc
        finally:
            pass

    def __m_analyze(self, err_hop: np.ndarray) -> np.ndarray:
        """Follow the spectrum of the microphone and return it."""
        try:
            spec_err = self.__m_err_stft.m_analyze_block(err_hop)
            FftEngine.s_PowerInto(spec_err, self.__m_spec_work, self.__m_psd_inst)
            self.__m_smooth_spectrum_3bin(self.__m_psd_inst, self.__m_psd_tmp)
            OnePoleSmoother.s_BlendInto(
                self.__m_psd_mic,
                self.__m_psd_tmp,
                AecConstants.RES_POST_PSD_SMOOTH,
                self.__m_work,
            )
            return spec_err
        except Exception as exc:
            raise RuntimeError(f"Post-filter analysis failed: {exc}") from exc
        finally:
            pass

    def __m_analyze_echo(self, echo_hop: np.ndarray, aligned_ref: np.ndarray | None) -> bool:
        """Follow the spectra of echo and speaker, from scratch when the last hop did not."""
        try:
            if not self.__m_tracks_echo:
                cleared = (
                    self.__m_echo_stft.m_reset(),
                    self.__m_ref_stft.m_reset(),
                    self.__m_echo.m_reset(),
                )
                if not all(cleared):
                    raise RuntimeError("the old echo could not be cleared")
            spec_echo = self.__m_echo_stft.m_analyze_block(echo_hop)
            FftEngine.s_PowerInto(spec_echo, self.__m_spec_work, self.__m_psd_now)
            self.__m_smooth_spectrum_3bin(self.__m_psd_now, self.__m_psd_tmp)
            psd_ref = None
            if aligned_ref is not None:
                spec_ref = self.__m_ref_stft.m_analyze_block(aligned_ref)
                psd_ref = self.__m_psd_now
                FftEngine.s_PowerInto(spec_ref, self.__m_spec_work, psd_ref)
            return self.__m_echo.m_track_spectra(self.__m_psd_mic, self.__m_psd_tmp, psd_ref)
        except Exception as exc:
            raise RuntimeError(f"Echo analysis failed: {exc}") from exc
        finally:
            pass

    def __m_compute_echo_gain(
        self,
        echo_hop: np.ndarray,
        aligned_ref: np.ndarray | None,
        aec_active: bool,
        dtd_active: bool,
        linear_erle_db: float,
    ) -> bool:
        """Write the gain against leftover echo; all ones and False while that is off."""
        try:
            if not self.__m_tracks_echo:
                self.__m_g_total.fill(DspConstants.UNITY)
                return False
            ref_energy = DspConstants.ZERO
            if aligned_ref is not None:
                ref_energy = LevelMeter.s_Power(aligned_ref, scratch=self.__m_squares)
            return self.__m_echo.m_compute_gain(
                psd_mic=self.__m_psd_mic,
                echo_energy=LevelMeter.s_Power(echo_hop, scratch=self.__m_squares),
                ref_energy=ref_energy,
                aec_active=aec_active,
                dtd_active=dtd_active,
                linear_erle_db=linear_erle_db,
                gain_floor=DspUnitConverter.s_DbToLinear(self.__m_settings.m_gain_floor_db),
                out_gain=self.__m_g_total,
            )
        except Exception as exc:
            raise RuntimeError(f"Leftover echo gain failed: {exc}") from exc
        finally:
            pass

    def __m_finish_gain(self, aec_active: bool, dtd_active: bool) -> bool:
        """Multiply the echo gain by those of reverberation and howling; smooth the product."""
        try:
            gain_floor = DspUnitConverter.s_DbToLinear(self.__m_settings.m_gain_floor_db)
            self.__m_reverb.m_compute_gain(self.__m_psd_mic, gain_floor, self.__m_g_part)
            self.__m_g_total *= self.__m_g_part
            self.__m_howl_guard.m_compute_gain(
                psd_raw=self.__m_psd_inst,
                has_ref=aec_active,
                dtd_active=dtd_active,
                gain_floor=gain_floor,
                out_gain=self.__m_g_part,
            )
            self.__m_g_total *= self.__m_g_part
            np.clip(self.__m_g_total, gain_floor, DspConstants.UNITY, out=self.__m_g_total)
            return self.__m_smooth_gain()
        except Exception as exc:
            raise RuntimeError(f"Post-filter gain failed: {exc}") from exc
        finally:
            pass

    def __m_smooth_gain(self) -> bool:
        """Let the gain follow the product: fast where it falls, slowly where it rises."""
        try:
            np.greater_equal(self.__m_g_total, self.__m_gain_smooth, out=self.__m_is_rising)
            self.__m_alpha.fill(AecConstants.POST_GAIN_ATTACK)  # a falling gain attacks
            np.copyto(
                self.__m_alpha,
                np.float32(AecConstants.POST_GAIN_RELEASE),
                where=self.__m_is_rising,
            )
            return OnePoleSmoother.s_BlendInto(
                self.__m_gain_smooth, self.__m_g_total, self.__m_alpha, self.__m_work
            )
        except Exception as exc:
            raise RuntimeError(f"Post-filter gain smoothing failed: {exc}") from exc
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

        One hop per call; it passes through while neither RES nor dereverb needs the STFT. That
        switch starts with cleared spectra and is blended like a bypass.
        keep_path: stay on the path of the last hop, so that the delay does not jump.
        """
        try:
            if not keep_path:
                self.__m_uses_stft = self.__m_is_stft_used(stft_required)
            action = self.__m_path_fade.m_begin_block(self.__m_uses_stft)
            if action == BypassAction.PASSTHROUGH:
                np.copyto(out_hop, err_hop, casting="unsafe")
                self.__m_reverb.m_show_no_reduction()
                return DspConstants.ZERO
            if action == BypassAction.RESUME:
                if not self.__m_clear_spectra():
                    raise RuntimeError("old sound could not be cleared")
                self.__m_path_fade.m_start_warmup(AecConstants.POST_OVERLAP_SAMPLES)

            spec_err = self.__m_analyze(err_hop)
            suppresses_echo = stft_required and self.__m_echo.m_is_enabled()
            if suppresses_echo:
                self.__m_analyze_echo(echo_hop, aligned_ref)
            self.__m_tracks_echo = suppresses_echo
            self.__m_compute_echo_gain(
                echo_hop, aligned_ref, aec_active, dtd_active, linear_erle_db
            )
            self.__m_finish_gain(aec_active, dtd_active)
            np.multiply(spec_err, self.__m_gain_smooth, out=self.__m_spec_work)
            self.__m_err_stft.m_synthesize_block(self.__m_spec_work, out_hop)
            np.copyto(out_hop, self.__m_path_fade.m_finish_block(err_hop, out_hop))
            return self.__m_reverb.m_get_reduction_db()
        except Exception as exc:
            raise RuntimeError(f"SpectralPostFilter 128-hop failed: {exc}") from exc
        finally:
            pass
