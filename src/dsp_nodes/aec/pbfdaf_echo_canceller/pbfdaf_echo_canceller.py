"""Dual-filter (shadow/foreground) 50% overlap-save PBFDAF NLMS with non-amplifying guard."""

import math

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math import (
    DspConstants,
    DspPrimitiveConstants,
    DspUnitConverter,
    FftEngine,
    LevelMeter,
    OnePoleSmoother,
    WindowFactory,
)
from src.dsp_nodes.aec.aec_constants import AecConstants
from src.dsp_nodes.aec.double_talk_detector import DoubleTalkDetector
from src.dsp_nodes.aec.pbfdaf_echo_canceller.dsp import (
    Aec_Foreground_Diverged,
    Aec_Non_Amplifying_Scale,
    Aec_Subtract_Blended,
)
from src.dsp_nodes.aec.shadow_weight_adapter import ShadowWeightAdapter


class PbfdafEchoCanceller:
    """Dual-filter (shadow/foreground) 50% overlap-save PBFDAF NLMS with non-amplifying guard."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        tail_ms: float = AecConstants.DEFAULT_TAIL_MS,
    ) -> None:
        """Initialize partitioned frequency-domain adaptive filter state and spectra."""
        try:
            default_p = AecConstants.DEFAULT_PARTITIONS
            block, bins = AecConstants.PBFDAF_BLOCK_SIZE, AecConstants.PBFDAF_BINS
            self.__m_partitions: int = default_p
            # Every spectrum stands twice, one partition count apart, so the newest partitions
            # are always neighbours and are read without a copy.
            self.__m_x_hist: np.ndarray = np.zeros((2 * default_p, bins), dtype=np.complex64)
            self.__m_products: np.ndarray = np.zeros(
                (AecConstants.MAX_PARTITIONS, bins), dtype=np.complex64
            )
            self.__m_echo_spectrum: np.ndarray = np.zeros(bins, dtype=np.complex64)
            # What each filter predicts; the second half of the transform is the echo block.
            self.__m_echo_fg: np.ndarray = np.zeros(AecConstants.PBFDAF_FFT_SIZE, np.float32)
            self.__m_echo_bg: np.ndarray = np.zeros(AecConstants.PBFDAF_FFT_SIZE, np.float32)
            self.__m_err_fg: np.ndarray = np.zeros(block, dtype=np.float32)
            self.__m_err_bg: np.ndarray = np.zeros(block, dtype=np.float32)
            self.__m_weights: np.ndarray = np.zeros(
                (default_p, AecConstants.PBFDAF_BINS), dtype=np.complex64
            )
            self.__m_w_shadow: np.ndarray = np.zeros(
                (default_p, AecConstants.PBFDAF_BINS), dtype=np.complex64
            )
            self.__m_adapter: ShadowWeightAdapter = ShadowWeightAdapter()
            self.__m_ref_overlap: np.ndarray = np.zeros(
                AecConstants.PBFDAF_FFT_SIZE, dtype=np.float32
            )
            self.__m_fade_in: np.ndarray = WindowFactory.s_HannPeriodic(2 * block)[:block].astype(
                np.float32
            )
            self.__m_echo_before: np.ndarray = np.zeros(block, dtype=np.float32)
            self.__m_echo_now: np.ndarray = np.zeros(block, dtype=np.float32)
            self.__m_echo_scale: float = DspConstants.UNITY  # the last block ended with it
            self.__m_x_head: int = 0
            self.__m_mic_energy_erle: float = DspPrimitiveConstants.EPSILON
            self.__m_err_energy_erle: float = DspPrimitiveConstants.EPSILON
            self.__m_bg_err_smooth: float = DspPrimitiveConstants.EPSILON
            self.__m_erle_db: float = DspConstants.ZERO
            self.__m_divergence_streak: int = 0
            self.__m_promote_streak: int = 0
            self.__m_divergence_resets: int = 0
            if not self.m_configure(sample_rate=sample_rate, tail_ms=tail_ms):
                raise RuntimeError("Failed configuring PbfdafEchoCanceller")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing PbfdafEchoCanceller: {exc}") from exc
        finally:
            pass

    def m_configure(self, sample_rate: int, tail_ms: float) -> bool:
        """Compute partition count P for tail_ms and preserve compatible partitions."""
        try:
            rate_hz = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
            t_ms = DspUnitConverter.s_Clamp(
                float(tail_ms), AecConstants.MIN_TAIL_MS, AecConstants.MAX_TAIL_MS
            )
            needed = math.ceil(
                DspUnitConverter.s_MsToHops(t_ms, rate_hz, AecConstants.PBFDAF_BLOCK_SIZE)
            )
            new_p = DspUnitConverter.s_Clamp(
                needed, AecConstants.MIN_PARTITIONS, AecConstants.MAX_PARTITIONS
            )

            if new_p != self.__m_partitions:
                old_w = self.__m_weights
                old_ws = self.__m_w_shadow
                old_x = self.__m_x_hist
                new_w = np.zeros((new_p, AecConstants.PBFDAF_BINS), dtype=np.complex64)
                new_ws = np.zeros((new_p, AecConstants.PBFDAF_BINS), dtype=np.complex64)
                new_x = np.zeros((2 * new_p, AecConstants.PBFDAF_BINS), dtype=np.complex64)
                keep_p = min(new_p, old_w.shape[0])
                new_w[:keep_p] = old_w[:keep_p]
                new_ws[:keep_p] = old_ws[:keep_p]
                newest = old_x[self.__m_x_head : self.__m_x_head + keep_p]
                new_x[:keep_p] = newest
                new_x[new_p : new_p + keep_p] = newest
                self.__m_partitions = new_p
                self.__m_weights = new_w
                self.__m_w_shadow = new_ws
                self.__m_x_hist = new_x
                self.__m_x_head = 0
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_partitions(self) -> int:
        """Return active partition count P."""
        try:
            return self.__m_partitions
        except Exception:
            return AecConstants.DEFAULT_PARTITIONS
        finally:
            pass

    def m_get_erle_db(self) -> float:
        """Return smoothed Echo Return Loss Enhancement in dB."""
        try:
            return self.__m_erle_db
        except Exception:
            return DspConstants.ZERO
        finally:
            pass

    def m_get_divergence_resets(self) -> int:
        """Return cumulative divergence guard recovery count."""
        try:
            return self.__m_divergence_resets
        except Exception:
            return 0
        finally:
            pass

    def m_has_learned_path(self) -> bool:
        """Return True once the filter that is heard holds an echo path."""
        try:
            return bool(self.__m_weights.any())
        except Exception as exc:
            raise RuntimeError(f"The learned echo path is unknown: {exc}") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear frequency-domain histories, dual adaptive weights, and ERLE telemetry."""
        try:
            self.__m_weights.fill(0.0)
            self.__m_w_shadow.fill(0.0)
            if not self.__m_adapter.m_reset():
                return False
            self.__m_mic_energy_erle = DspPrimitiveConstants.EPSILON
            self.__m_err_energy_erle = DspPrimitiveConstants.EPSILON
            self.__m_bg_err_smooth = DspPrimitiveConstants.EPSILON
            self.__m_erle_db = DspConstants.ZERO
            return self.m_clear_history()
        except Exception:
            return False
        finally:
            pass

    def m_clear_history(self) -> bool:
        """Forget the stored reference spectra; keep both sets of learned weights."""
        try:
            self.__m_x_hist.fill(0.0)
            self.__m_ref_overlap.fill(DspConstants.ZERO)
            self.__m_x_head = 0
            self.__m_divergence_streak = 0
            self.__m_promote_streak = 0
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_push_reference(self, ref_block: np.ndarray) -> np.ndarray:
        """Store the speaker block; return its spectra, the newest partition first."""
        try:
            block = AecConstants.PBFDAF_BLOCK_SIZE
            count = self.__m_partitions
            self.__m_ref_overlap[:block] = self.__m_ref_overlap[block:]
            self.__m_ref_overlap[block:] = ref_block
            head = (self.__m_x_head - 1) % count
            self.__m_x_head = head
            FftEngine.s_Rfft(
                self.__m_ref_overlap, n=AecConstants.PBFDAF_FFT_SIZE, out=self.__m_x_hist[head]
            )
            self.__m_x_hist[head + count] = self.__m_x_hist[head]
            return self.__m_x_hist[head : head + count]
        except Exception as exc:
            raise RuntimeError(f"PBFDAF reference failed: {exc}") from exc
        finally:
            pass

    def __m_estimate_echo(
        self, weights: np.ndarray, ref_spectra: np.ndarray, overlapped: np.ndarray
    ) -> np.ndarray:
        """Return the echo block that weights predict, a part of overlapped.

        Its spectrum stays in the work array.
        """
        try:
            products = self.__m_products[: ref_spectra.shape[0]]
            np.multiply(weights, ref_spectra, out=products)
            np.sum(products, axis=0, out=self.__m_echo_spectrum)
            FftEngine.s_Irfft(
                self.__m_echo_spectrum, n=AecConstants.PBFDAF_FFT_SIZE, out=overlapped
            )
            return overlapped[AecConstants.PBFDAF_BLOCK_SIZE :]
        except Exception as exc:
            raise RuntimeError(f"PBFDAF echo estimate failed: {exc}") from exc
        finally:
            pass

    def __m_track_energies(self, mic: float, err_fg: float, err_bg: float) -> bool:
        """Smooth the power of the microphone and of what both filters leave over."""
        try:
            smoothing = AecConstants.ERLE_SMOOTH_DECAY
            self.__m_mic_energy_erle = OnePoleSmoother.s_Blend(
                self.__m_mic_energy_erle, mic, smoothing
            )
            self.__m_err_energy_erle = OnePoleSmoother.s_Blend(
                self.__m_err_energy_erle, err_fg, smoothing
            )
            self.__m_bg_err_smooth = OnePoleSmoother.s_Blend(
                self.__m_bg_err_smooth, err_bg, smoothing
            )
            return True
        except Exception as exc:
            raise RuntimeError(f"PBFDAF energies failed: {exc}") from exc
        finally:
            pass

    def __m_guard_shadow(self, is_guarded: bool) -> bool:
        """Put the shadow back to the foreground after it has added echo for too long."""
        try:
            limit = (
                AecConstants.DIVERGENCE_RATIO * self.__m_mic_energy_erle
                + AecConstants.DIV_ENERGY_EPS
            )
            is_diverging = (
                is_guarded
                and self.__m_mic_energy_erle > AecConstants.DIV_MIC_FLOOR
                and self.__m_bg_err_smooth > limit
            )
            if not is_diverging:
                self.__m_divergence_streak = 0
                return False
            self.__m_divergence_streak += 1
            if self.__m_divergence_streak < AecConstants.DIVERGENCE_PATIENCE_BLOCKS:
                return False
            np.copyto(self.__m_w_shadow, self.__m_weights)
            self.__m_bg_err_smooth = self.__m_err_energy_erle
            self.__m_divergence_resets += 1
            self.__m_divergence_streak = 0
            self.__m_promote_streak = 0
            return True
        except Exception as exc:
            raise RuntimeError(f"PBFDAF shadow guard failed: {exc}") from exc
        finally:
            pass

    def __m_guard_foreground(self, e_ref: float, e_err_fg: float, e_mic: float) -> bool:
        """Shrink the foreground weights while they add echo instead of removing it."""
        try:
            if not Aec_Foreground_Diverged(
                e_ref, e_err_fg, e_mic, self.__m_err_energy_erle, self.__m_mic_energy_erle
            ):
                return False
            self.__m_weights *= np.float32(AecConstants.FG_DIV_DECAY)
            self.__m_echo_scale /= AecConstants.FG_DIV_DECAY  # the blend starts where it was
            return True
        except Exception as exc:
            raise RuntimeError(f"PBFDAF foreground guard failed: {exc}") from exc
        finally:
            pass

    def __m_promote_shadow(self, is_candidate: bool) -> bool:
        """Copy the shadow into the foreground once it has been better for long enough."""
        try:
            is_better = (
                is_candidate
                and self.__m_bg_err_smooth
                < AecConstants.SHADOW_PROMOTE_MIC_RATIO * self.__m_mic_energy_erle
                and self.__m_bg_err_smooth
                <= AecConstants.SHADOW_PROMOTE_RATIO * self.__m_err_energy_erle
                + AecConstants.PROMOTE_ENERGY_EPS
            )
            if not is_better:
                self.__m_promote_streak = 0
                return False
            self.__m_promote_streak += 1
            if self.__m_promote_streak < AecConstants.SHADOW_PROMOTE_STREAK:
                return False
            np.copyto(self.__m_weights, self.__m_w_shadow)
            self.__m_err_energy_erle = self.__m_bg_err_smooth
            self.__m_promote_streak = 0
            return True
        except Exception as exc:
            raise RuntimeError(f"PBFDAF promotion failed: {exc}") from exc
        finally:
            pass

    def __m_subtract_echo(
        self,
        mic: np.ndarray,
        echo_before: np.ndarray,
        echo_now: np.ndarray,
        scale_now: float,
        e_mic: float,
        err_out: np.ndarray,
        echo_out: np.ndarray,
    ) -> bool:
        """Go over from the filter and scale of the last block to those of this one.

        At once in silence: nothing in the microphone would hide the end of the old estimate.
        """
        try:
            if e_mic <= AecConstants.ENERGY_ACTIVE_FLOOR:
                echo_before = echo_now
                self.__m_echo_scale = scale_now
            np.multiply(echo_before, np.float32(self.__m_echo_scale), out=self.__m_echo_before)
            np.multiply(echo_now, np.float32(scale_now), out=self.__m_echo_now)
            self.__m_echo_scale = scale_now
            return Aec_Subtract_Blended(
                mic=mic,
                echo_before=self.__m_echo_before,
                echo_now=self.__m_echo_now,
                fade_in=self.__m_fade_in,
                err_out=err_out,
                echo_out=echo_out,
            )
        except Exception as exc:
            raise RuntimeError(f"PBFDAF subtraction failed: {exc}") from exc
        finally:
            pass

    def __m_measure_erle(self, is_active: bool) -> float:
        """Return the echo reduction in dB; it fades out while there is no echo to measure."""
        try:
            if not is_active:
                self.__m_erle_db *= AecConstants.ERLE_IDLE_DECAY
                return self.__m_erle_db
            left_over = max(self.__m_err_energy_erle, DspPrimitiveConstants.EPSILON)
            erle_db = DspUnitConverter.s_PowerRatioToDb(
                self.__m_mic_energy_erle / left_over, DspConstants.UNITY
            )
            self.__m_erle_db = min(AecConstants.MAX_ERLE_DB, erle_db)
            return self.__m_erle_db
        except Exception as exc:
            raise RuntimeError(f"PBFDAF echo reduction failed: {exc}") from exc
        finally:
            pass

    def m_process_hop(
        self,
        mic_hop: np.ndarray,
        ref_hop: np.ndarray,
        step_size: float,
        divergence_guard: bool,
        err_out: np.ndarray,
        echo_out: np.ndarray,
        dtd: DoubleTalkDetector,
        has_ref: bool,
    ) -> float:
        """Process one exact 128-sample frame through dual-filter shadow/foreground MDF AEC."""
        try:
            blk = AecConstants.PBFDAF_BLOCK_SIZE
            mic = mic_hop[:blk]
            ref = ref_hop[:blk]
            spectra = self.__m_push_reference(ref)
            echo_fg = self.__m_estimate_echo(self.__m_weights, spectra, self.__m_echo_fg)
            echo_bg = self.__m_estimate_echo(self.__m_w_shadow, spectra, self.__m_echo_bg)
            dtd.m_evaluate(mic_blk=mic, ref_blk=ref, echo_est_blk=echo_fg, has_ref=has_ref)

            err_fg = np.subtract(mic, echo_fg, out=self.__m_err_fg)
            err_bg = np.subtract(mic, echo_bg, out=self.__m_err_bg)
            e_mic = LevelMeter.s_MeanSquare(mic)
            e_ref = LevelMeter.s_MeanSquare(ref)
            e_err_fg = LevelMeter.s_MeanSquare(err_fg)
            e_err_bg = LevelMeter.s_MeanSquare(err_bg)
            has_speaker = e_ref > AecConstants.DTD_MIN_REF_ENERGY
            is_active = has_speaker and e_mic > AecConstants.ENERGY_ACTIVE_FLOOR
            if is_active:
                self.__m_track_energies(e_mic, e_err_fg, e_err_bg)
            if self.__m_guard_shadow(divergence_guard and has_speaker):
                err_bg, e_err_bg = err_fg, e_err_fg
            # Before the shadow learns: the foreground takes over the filter that gave echo_bg.
            is_promoted = self.__m_promote_shadow(is_active and e_err_bg < e_mic)
            echo_now, e_err_now = (echo_bg, e_err_bg) if is_promoted else (echo_fg, e_err_fg)
            self.__m_subtract_echo(
                mic=mic,
                echo_before=echo_fg,
                echo_now=echo_now,
                scale_now=Aec_Non_Amplifying_Scale(mic, echo_now, e_err_now, e_mic),
                e_mic=e_mic,
                err_out=err_out[:blk],
                echo_out=echo_out[:blk],
            )
            if divergence_guard and not is_promoted:
                self.__m_guard_foreground(e_ref, e_err_fg, e_mic)

            self.__m_adapter.m_track_reference(spectra)
            if has_ref and is_active:
                self.__m_adapter.m_adapt(
                    weights=self.__m_w_shadow,
                    ref_spectra=spectra,
                    error_block=err_bg,
                    echo_spectrum=self.__m_echo_spectrum,  # of the shadow, the last estimate
                    step_size=step_size,
                    path_gain=dtd.m_get_path_gain_estimate(),
                )
            return self.__m_measure_erle(is_active)
        except Exception as exc:
            raise RuntimeError(f"PBFDAF 128-frame failed: {exc}") from exc
        finally:
            pass
