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
)
from src.dsp_nodes.aec.aec_constants import AecConstants
from src.dsp_nodes.aec.double_talk_detector import DoubleTalkDetector
from src.dsp_nodes.aec.pbfdaf_echo_canceller.dsp import (
    Aec_Foreground_Diverged,
    Aec_Project_Non_Amplifying,
)


class PbfdafEchoCanceller:
    """Dual-filter (shadow/foreground) 50% overlap-save PBFDAF NLMS with non-amplifying guard."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        tail_ms: float = AecConstants.DEFAULT_TAIL_MS,
    ) -> None:
        """Initialize partitioned frequency-domain adaptive filter state and spectra."""
        try:
            self.m_sample_rate: int = sample_rate
            self.__m_tail_ms: float = tail_ms
            default_p = AecConstants.DEFAULT_PARTITIONS
            self.__m_partitions: int = default_p
            self.__m_x_hist: np.ndarray = np.zeros(
                (default_p, AecConstants.PBFDAF_BINS), dtype=np.complex64
            )
            self.__m_weights: np.ndarray = np.zeros(
                (default_p, AecConstants.PBFDAF_BINS), dtype=np.complex64
            )
            self.__m_w_shadow: np.ndarray = np.zeros(
                (default_p, AecConstants.PBFDAF_BINS), dtype=np.complex64
            )
            self.__m_sxx: np.ndarray = (
                np.ones(AecConstants.PBFDAF_BINS, dtype=np.float32) * AecConstants.NLMS_REG_DELTA
            )
            self.__m_see: np.ndarray = (
                np.ones(AecConstants.PBFDAF_BINS, dtype=np.float32) * AecConstants.VALIN_SPEC_INIT
            )
            self.__m_syy: np.ndarray = (
                np.ones(AecConstants.PBFDAF_BINS, dtype=np.float32) * AecConstants.VALIN_SPEC_INIT
            )
            self.__m_leak_est: float = AecConstants.VALIN_LEAK_INIT
            self.__m_ref_overlap: np.ndarray = np.zeros(
                AecConstants.PBFDAF_FFT_SIZE, dtype=np.float32
            )
            self.__m_err_padded: np.ndarray = np.zeros(
                AecConstants.PBFDAF_FFT_SIZE, dtype=np.float32
            )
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
            sr = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
            t_ms = DspUnitConverter.s_Clamp(
                float(tail_ms), AecConstants.MIN_TAIL_MS, AecConstants.MAX_TAIL_MS
            )
            samples_per_ms = float(sr) / DspBaseConstants.MS_PER_SEC
            needed = math.ceil((t_ms * samples_per_ms) / float(AecConstants.PBFDAF_BLOCK_SIZE))
            new_p = DspUnitConverter.s_Clamp(
                needed, AecConstants.MIN_PARTITIONS, AecConstants.MAX_PARTITIONS
            )
            self.m_sample_rate = sr
            self.__m_tail_ms = t_ms

            if new_p != self.__m_partitions:
                old_w = self.__m_weights
                old_ws = self.__m_w_shadow
                old_x = self.__m_x_hist
                new_w = np.zeros((new_p, AecConstants.PBFDAF_BINS), dtype=np.complex64)
                new_ws = np.zeros((new_p, AecConstants.PBFDAF_BINS), dtype=np.complex64)
                new_x = np.zeros((new_p, AecConstants.PBFDAF_BINS), dtype=np.complex64)
                keep_p = min(new_p, old_w.shape[0])
                new_w[:keep_p] = old_w[:keep_p]
                new_ws[:keep_p] = old_ws[:keep_p]
                for p_idx in range(min(new_p, old_x.shape[0])):
                    src_idx = (self.__m_x_head - p_idx) % old_x.shape[0]
                    new_x[(-p_idx) % new_p] = old_x[src_idx]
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

    def m_reset(self) -> bool:
        """Clear frequency-domain histories, dual adaptive weights, and ERLE telemetry."""
        try:
            self.__m_weights.fill(0.0)
            self.__m_w_shadow.fill(0.0)
            self.__m_sxx.fill(AecConstants.NLMS_REG_DELTA)
            self.__m_see.fill(AecConstants.VALIN_SPEC_INIT)
            self.__m_syy.fill(AecConstants.VALIN_SPEC_INIT)
            self.__m_leak_est = AecConstants.VALIN_LEAK_INIT
            self.__m_err_padded.fill(DspConstants.ZERO)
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

    def __m_adapt_shadow(
        self,
        err_bg: np.ndarray,
        echo_bg_spec: np.ndarray,
        x_ordered: np.ndarray,
        inst_pow: np.ndarray,
        step_size: float,
        alpha_dtd: float,
        dtd: DoubleTalkDetector | None,
        has_ref: bool,
        e_ref: float,
        e_mic: float,
    ) -> bool:
        """Run Valin (2007) continuous per-bin error-normalized NLMS update on shadow weights."""
        try:
            blk = AecConstants.PBFDAF_BLOCK_SIZE
            n_fft = AecConstants.PBFDAF_FFT_SIZE
            p_count = self.__m_partitions
            mu_cap = (
                DspUnitConverter.s_Clamp(
                    float(step_size) * AecConstants.VALIN_MU_STEP_MULT,
                    AecConstants.VALIN_MU_MIN_CAP,
                    AecConstants.MAX_STEP_SIZE,
                )
                if float(step_size) > DspConstants.ZERO
                else DspConstants.ZERO
            )
            if alpha_dtd <= DspConstants.ZERO and dtd is None:
                mu_cap = DspConstants.ZERO
            if not (
                mu_cap > DspConstants.ZERO
                and has_ref
                and e_ref > AecConstants.DTD_MIN_REF_ENERGY
                and e_mic > AecConstants.ENERGY_ACTIVE_FLOOR
            ):
                return False

            self.__m_err_padded[:blk] = DspConstants.ZERO
            self.__m_err_padded[blk:] = err_bg
            err_spec = FftEngine.s_Rfft(self.__m_err_padded, n=n_fft).astype(
                np.complex64, copy=False
            )
            inst_see = np.real(err_spec * np.conj(err_spec)).astype(np.float32, copy=False)
            inst_syy = np.real(echo_bg_spec * np.conj(echo_bg_spec)).astype(
                np.float32, copy=False
            )
            self.__m_see = OnePoleSmoother.s_Blend(
                self.__m_see, inst_see, AecConstants.VALIN_SPEC_SMOOTH
            )
            self.__m_syy = OnePoleSmoother.s_Blend(
                self.__m_syy, inst_syy, AecConstants.VALIN_SPEC_SMOOTH
            )
            yy_tot = float(np.sum(self.__m_syy))
            ee_tot = float(np.sum(self.__m_see))
            if yy_tot > AecConstants.VALIN_YY_MIN_SUM:
                inst_eta = min(
                    AecConstants.VALIN_ETA_MAX,
                    max(
                        AecConstants.VALIN_ETA_MIN,
                        ee_tot / (yy_tot + DspPrimitiveConstants.EPSILON),
                    ),
                )
                self.__m_leak_est = OnePoleSmoother.s_BlendRiseFall(
                    self.__m_leak_est,
                    inst_eta,
                    rising=AecConstants.VALIN_ETA_UP_SMOOTH,
                    falling=AecConstants.VALIN_ETA_DOWN_SMOOTH,
                )

            g_cold = (
                DspUnitConverter.s_Clamp(
                    dtd.m_get_path_gain_estimate(),
                    AecConstants.VALIN_COLD_GAIN_MIN,
                    AecConstants.VALIN_COLD_GAIN_MAX,
                )
                if dtd is not None
                else AecConstants.VALIN_COLD_GAIN_MIN
            )
            echo_pow_proxy = np.maximum(
                self.__m_syy,
                (inst_pow / float(p_count)) * (AecConstants.VALIN_COLD_PROXY_HALF * g_cold),
            )
            scale = AecConstants.VALIN_COLD_FLOOR_SCALE
            res_echo_est = self.__m_leak_est * echo_pow_proxy + scale * (
                self.__m_sxx / float(p_count)
            )
            mu_k = np.minimum(
                mu_cap,
                AecConstants.VALIN_STEP_SCALE
                * res_echo_est
                / (np.maximum(inst_see, self.__m_see) + AecConstants.VALIN_SEE_EPS),
            ).astype(np.float32, copy=False)
            reg_floor = max(
                AecConstants.NLMS_REG_DELTA,
                AecConstants.NLMS_REG_FRACTION * float(np.mean(self.__m_sxx)),
            )
            norm_step = (mu_k / (self.__m_sxx + reg_floor)).astype(np.float32, copy=False)
            weighted_err = err_spec * norm_step
            self.__m_w_shadow *= np.float32(DspConstants.UNITY - AecConstants.NLMS_LEAK)
            self.__m_w_shadow += np.conj(x_ordered) * weighted_err[np.newaxis, :]
            w_time = FftEngine.s_Irfft(self.__m_w_shadow, n=n_fft, axis=1)
            w_time[:, blk:] = DspConstants.ZERO
            self.__m_w_shadow = FftEngine.s_Rfft(w_time, n=n_fft, axis=1).astype(
                np.complex64, copy=False
            )
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_process_hop(
        self,
        mic_hop: np.ndarray,
        ref_hop: np.ndarray,
        step_size: float,
        alpha_dtd: float,
        divergence_guard: bool,
        err_out: np.ndarray,
        echo_out: np.ndarray,
        dtd: DoubleTalkDetector | None = None,
        has_ref: bool = True,
    ) -> float:
        """Process one exact 128-sample frame through dual-filter shadow/foreground MDF AEC."""
        try:
            blk = AecConstants.PBFDAF_BLOCK_SIZE
            n_fft = AecConstants.PBFDAF_FFT_SIZE
            p_count = self.__m_partitions

            self.__m_ref_overlap[:blk] = self.__m_ref_overlap[blk:]
            self.__m_ref_overlap[blk:] = ref_hop[:blk]
            x_spec = FftEngine.s_Rfft(self.__m_ref_overlap, n=n_fft).astype(
                np.complex64, copy=False
            )
            self.__m_x_head = (self.__m_x_head + 1) % p_count
            self.__m_x_hist[self.__m_x_head] = x_spec
            indices = (self.__m_x_head - np.arange(p_count)) % p_count
            x_ordered = self.__m_x_hist[indices]

            echo_fg_spec = np.sum(self.__m_weights * x_ordered, axis=0)
            echo_bg_spec = np.sum(self.__m_w_shadow * x_ordered, axis=0)
            echo_fg = FftEngine.s_Irfft(echo_fg_spec, n=n_fft)[blk:].astype(
                np.float32, copy=False
            )
            echo_bg = FftEngine.s_Irfft(echo_bg_spec, n=n_fft)[blk:].astype(
                np.float32, copy=False
            )
            if dtd is not None:
                alpha_dtd = dtd.m_evaluate(
                    mic_blk=mic_hop[:blk],
                    ref_blk=ref_hop[:blk],
                    echo_est_blk=echo_fg,
                    has_ref=has_ref,
                    erle_db=self.__m_erle_db,
                )

            err_fg = mic_hop[:blk] - echo_fg
            err_bg = mic_hop[:blk] - echo_bg
            e_mic = LevelMeter.s_Power(mic_hop[:blk])
            e_ref = LevelMeter.s_Power(ref_hop[:blk])
            e_err_fg = LevelMeter.s_Power(err_fg)
            e_err_bg = LevelMeter.s_Power(err_bg)

            d = AecConstants.ERLE_SMOOTH_DECAY
            if (
                e_ref > AecConstants.DTD_MIN_REF_ENERGY
                and e_mic > AecConstants.ENERGY_ACTIVE_FLOOR
            ):
                self.__m_mic_energy_erle = OnePoleSmoother.s_Blend(
                    self.__m_mic_energy_erle, e_mic, d
                )
                self.__m_err_energy_erle = OnePoleSmoother.s_Blend(
                    self.__m_err_energy_erle, e_err_fg, d
                )
                self.__m_bg_err_smooth = OnePoleSmoother.s_Blend(
                    self.__m_bg_err_smooth, e_err_bg, d
                )

            if (
                divergence_guard
                and e_ref > AecConstants.DTD_MIN_REF_ENERGY
                and self.__m_mic_energy_erle > AecConstants.DIV_MIC_FLOOR
                and self.__m_bg_err_smooth
                > AecConstants.DIVERGENCE_RATIO * self.__m_mic_energy_erle
                + AecConstants.DIV_ENERGY_EPS
            ):
                self.__m_divergence_streak += 1
                if self.__m_divergence_streak >= AecConstants.DIVERGENCE_PATIENCE_BLOCKS:
                    np.copyto(self.__m_w_shadow, self.__m_weights)
                    self.__m_bg_err_smooth = self.__m_err_energy_erle
                    self.__m_divergence_resets += 1
                    self.__m_divergence_streak = 0
                    self.__m_promote_streak = 0
                    err_bg = err_fg
                    e_err_bg = e_err_fg
            else:
                self.__m_divergence_streak = 0

            if divergence_guard and Aec_Foreground_Diverged(
                e_ref, e_err_fg, e_mic, self.__m_err_energy_erle, self.__m_mic_energy_erle
            ):
                self.__m_weights *= np.float32(AecConstants.FG_DIV_DECAY)

            inst_pow = np.sum(np.real(x_ordered * np.conj(x_ordered)), axis=0).astype(
                np.float32, copy=False
            )
            self.__m_sxx = (
                AecConstants.SXX_DECAY * self.__m_sxx
                + (DspConstants.UNITY - AecConstants.SXX_DECAY) * inst_pow
            )
            self.__m_adapt_shadow(
                err_bg=err_bg, echo_bg_spec=echo_bg_spec, x_ordered=x_ordered, inst_pow=inst_pow,
                step_size=step_size, alpha_dtd=alpha_dtd, dtd=dtd, has_ref=has_ref, e_ref=e_ref,
                e_mic=e_mic,
            )

            if (
                e_ref > AecConstants.DTD_MIN_REF_ENERGY
                and e_mic > AecConstants.ENERGY_ACTIVE_FLOOR
                and e_err_bg < e_mic
                and self.__m_bg_err_smooth
                < AecConstants.SHADOW_PROMOTE_MIC_RATIO * self.__m_mic_energy_erle
                and self.__m_bg_err_smooth
                <= AecConstants.SHADOW_PROMOTE_RATIO * self.__m_err_energy_erle
                + AecConstants.PROMOTE_ENERGY_EPS
            ):
                self.__m_promote_streak += 1
                if self.__m_promote_streak >= AecConstants.SHADOW_PROMOTE_STREAK:
                    np.copyto(self.__m_weights, self.__m_w_shadow)
                    self.__m_err_energy_erle = self.__m_bg_err_smooth
                    echo_fg = echo_bg
                    err_fg = err_bg
                    e_err_fg = e_err_bg
                    self.__m_promote_streak = 0
            else:
                self.__m_promote_streak = 0

            Aec_Project_Non_Amplifying(
                mic_hop=mic_hop, echo_fg=echo_fg, err_fg=err_fg, e_err_fg=e_err_fg, e_mic=e_mic,
                err_out=err_out, echo_out=echo_out, blk=blk,
            )

            if (
                e_ref > AecConstants.DTD_MIN_REF_ENERGY
                and e_mic > AecConstants.ENERGY_ACTIVE_FLOOR
            ):
                ratio = self.__m_mic_energy_erle / max(
                    self.__m_err_energy_erle, DspPrimitiveConstants.EPSILON
                )
                erle = DspUnitConverter.s_PowerRatioToDb(ratio, DspConstants.UNITY)
                self.__m_erle_db = min(AecConstants.MAX_ERLE_DB, erle)
            else:
                self.__m_erle_db *= AecConstants.ERLE_IDLE_DECAY
            return self.__m_erle_db
        except Exception as exc:
            raise RuntimeError(f"PBFDAF 128-frame failed: {exc}") from exc
        finally:
            pass

    def m_process_block(
        self,
        mic_blk: np.ndarray,
        aligned_ref: np.ndarray,
        step_size: float,
        alpha_dtd: float,
        divergence_guard: bool,
        err_out: np.ndarray,
        echo_out: np.ndarray,
        dtd: DoubleTalkDetector | None = None,
        has_ref: bool = True,
    ) -> float:
        """Run PBFDAF across arbitrary multiples/sub-multiples of 128 samples."""
        try:
            n = int(mic_blk.shape[0])
            blk = AecConstants.PBFDAF_BLOCK_SIZE
            if n == blk:
                return self.__m_process_hop(
                    mic_blk,
                    aligned_ref,
                    step_size,
                    alpha_dtd,
                    divergence_guard,
                    err_out,
                    echo_out,
                    dtd=dtd,
                    has_ref=has_ref,
                )

            offset = 0
            last_erle = self.__m_erle_db
            while offset + blk <= n:
                last_erle = self.__m_process_hop(
                    mic_blk[offset : offset + blk],
                    aligned_ref[offset : offset + blk],
                    step_size,
                    alpha_dtd,
                    divergence_guard,
                    err_out[offset : offset + blk],
                    echo_out[offset : offset + blk],
                    dtd=dtd,
                    has_ref=has_ref,
                )
                offset += blk
            if offset < n:
                np.copyto(err_out[offset:n], mic_blk[offset:n], casting="unsafe")
                echo_out[offset:n] = DspConstants.ZERO
            return last_erle
        except Exception as exc:
            raise RuntimeError(f"PBFDAF block failed: {exc}") from exc
        finally:
            pass
