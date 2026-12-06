"""AEC pbfdaf echo canceller."""

import math

import numpy as np

from src.dsp_core import (
    DspBaseConstants,
)
from src.dsp_math import (
    DspConstants,
    DspPrimitiveConstants,
    DspUnitConverter,
    FftEngine,
    OnePoleSmoother,
)
from src.dsp_nodes.aec.constants import AecConstants
from src.dsp_nodes.aec.double_talk_detector import DoubleTalkDetector


class PbfdafEchoCanceller:
    """Dual-filter (shadow/foreground) 50% overlap-save PBFDAF NLMS with non-amplifying guard."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        tail_ms: float = AecConstants.DEFAULT_TAIL_MS,
    ) -> None:
        self.m_sample_rate: int = sample_rate
        self._tail_ms: float = tail_ms
        default_p = AecConstants.DEFAULT_PARTITIONS
        self._partitions: int = default_p
        self._x_hist: np.ndarray = np.zeros(
            (default_p, AecConstants.PBFDAF_BINS), dtype=np.complex64
        )
        self._weights: np.ndarray = np.zeros(
            (default_p, AecConstants.PBFDAF_BINS), dtype=np.complex64
        )
        self._w_shadow: np.ndarray = np.zeros(
            (default_p, AecConstants.PBFDAF_BINS), dtype=np.complex64
        )
        self._sxx: np.ndarray = (
            np.ones(AecConstants.PBFDAF_BINS, dtype=np.float32) * AecConstants.NLMS_REG_DELTA
        )
        self._see: np.ndarray = (
            np.ones(AecConstants.PBFDAF_BINS, dtype=np.float32) * AecConstants.VALIN_SPEC_INIT
        )
        self._syy: np.ndarray = (
            np.ones(AecConstants.PBFDAF_BINS, dtype=np.float32) * AecConstants.VALIN_SPEC_INIT
        )
        self._leak_est: float = AecConstants.VALIN_LEAK_INIT
        self._ref_overlap: np.ndarray = np.zeros(AecConstants.PBFDAF_FFT_SIZE, dtype=np.float32)
        self._err_padded: np.ndarray = np.zeros(AecConstants.PBFDAF_FFT_SIZE, dtype=np.float32)
        self._x_head: int = 0
        self._mic_energy_erle: float = DspPrimitiveConstants.EPSILON
        self._err_energy_erle: float = DspPrimitiveConstants.EPSILON
        self._bg_err_smooth: float = DspPrimitiveConstants.EPSILON
        self._erle_db: float = DspConstants.ZERO
        self._divergence_streak: int = 0
        self._promote_streak: int = 0
        self._divergence_resets: int = 0
        self.configure(sample_rate=sample_rate, tail_ms=tail_ms)

    def configure(self, sample_rate: int, tail_ms: float) -> bool:
        """Compute partition count P for tail_ms cleanly and preserve compatible partitions."""
        sr = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
        t_ms = max(AecConstants.MIN_TAIL_MS, min(AecConstants.MAX_TAIL_MS, float(tail_ms)))
        samples_per_ms = float(sr) / DspConstants.MS_PER_SEC
        needed = math.ceil((t_ms * samples_per_ms) / float(AecConstants.PBFDAF_BLOCK_SIZE))
        new_p = max(AecConstants.MIN_PARTITIONS, min(AecConstants.MAX_PARTITIONS, needed))
        self.m_sample_rate = sr
        self._tail_ms = t_ms

        if new_p != self._partitions:
            old_w = self._weights
            old_ws = self._w_shadow
            old_x = self._x_hist
            new_w = np.zeros((new_p, AecConstants.PBFDAF_BINS), dtype=np.complex64)
            new_ws = np.zeros((new_p, AecConstants.PBFDAF_BINS), dtype=np.complex64)
            new_x = np.zeros((new_p, AecConstants.PBFDAF_BINS), dtype=np.complex64)
            keep_p = min(new_p, old_w.shape[0])
            new_w[:keep_p] = old_w[:keep_p]
            new_ws[:keep_p] = old_ws[:keep_p]
            for p_idx in range(min(new_p, old_x.shape[0])):
                src_idx = (self._x_head - p_idx) % old_x.shape[0]
                new_x[(-p_idx) % new_p] = old_x[src_idx]
            self._partitions = new_p
            self._weights = new_w
            self._w_shadow = new_ws
            self._x_hist = new_x
            self._x_head = 0
        return True

    def get_partitions(self) -> int:
        """Return active partition count P."""
        return self._partitions

    def get_erle_db(self) -> float:
        """Return smoothed Echo Return Loss Enhancement in dB."""
        return self._erle_db

    def get_divergence_resets(self) -> int:
        """Return cumulative divergence guard recovery count."""
        return self._divergence_resets

    def reset(self) -> bool:
        """Clear frequency-domain histories, dual adaptive weights, and ERLE telemetry."""
        self._x_hist.fill(0.0)
        self._weights.fill(0.0)
        self._w_shadow.fill(0.0)
        self._sxx.fill(AecConstants.NLMS_REG_DELTA)
        self._see.fill(AecConstants.VALIN_SPEC_INIT)
        self._syy.fill(AecConstants.VALIN_SPEC_INIT)
        self._leak_est = AecConstants.VALIN_LEAK_INIT
        self._ref_overlap.fill(DspConstants.ZERO)
        self._err_padded.fill(DspConstants.ZERO)
        self._x_head = 0
        self._mic_energy_erle = DspPrimitiveConstants.EPSILON
        self._err_energy_erle = DspPrimitiveConstants.EPSILON
        self._bg_err_smooth = DspPrimitiveConstants.EPSILON
        self._erle_db = DspConstants.ZERO
        self._divergence_streak = 0
        self._promote_streak = 0
        return True

    def _process_128_frame(
        self,
        mic_128: np.ndarray,
        ref_128: np.ndarray,
        step_size: float,
        alpha_dtd: float,
        divergence_guard: bool,
        err_out: np.ndarray,
        echo_out: np.ndarray,
        dtd: DoubleTalkDetector | None = None,
        has_ref: bool = True,
    ) -> float:
        """Process one exact 128-sample frame through dual-filter shadow/foreground MDF AEC."""
        blk = AecConstants.PBFDAF_BLOCK_SIZE
        n_fft = AecConstants.PBFDAF_FFT_SIZE
        p_count = self._partitions

        # Shift 50% overlap input frame and store newest spectrum at circular head
        self._ref_overlap[:blk] = self._ref_overlap[blk:]
        self._ref_overlap[blk:] = ref_128[:blk]
        x_spec = FftEngine.s_Rfft(self._ref_overlap, n=n_fft).astype(np.complex64, copy=False)

        self._x_head = (self._x_head + 1) % p_count
        self._x_hist[self._x_head] = x_spec

        # Partition indices ordered newest -> oldest cleanly
        indices = (self._x_head - np.arange(p_count)) % p_count
        x_ordered = self._x_hist[indices]

        echo_fg_spec = np.sum(self._weights * x_ordered, axis=0)
        echo_bg_spec = np.sum(self._w_shadow * x_ordered, axis=0)
        echo_fg = FftEngine.s_Irfft(echo_fg_spec, n=n_fft)[blk:].astype(np.float32, copy=False)
        echo_bg = FftEngine.s_Irfft(echo_bg_spec, n=n_fft)[blk:].astype(np.float32, copy=False)

        if dtd is not None:
            # Evaluate DTD using sample-exact current-hop echo_fg (zero 128-sample lag bias)
            alpha_dtd = dtd.evaluate(
                mic_blk=mic_128[:blk],
                ref_blk=ref_128[:blk],
                echo_est_blk=echo_fg,
                has_ref=has_ref,
                erle_db=self._erle_db,
            )

        err_fg = mic_128[:blk] - echo_fg
        err_bg = mic_128[:blk] - echo_bg

        e_mic = float(np.mean(np.square(mic_128[:blk], dtype=np.float32)))
        e_ref = float(np.mean(np.square(ref_128[:blk], dtype=np.float32)))
        e_err_fg = float(np.mean(np.square(err_fg, dtype=np.float32)))
        e_err_bg = float(np.mean(np.square(err_bg, dtype=np.float32)))

        d = AecConstants.ERLE_SMOOTH_DECAY
        if e_ref > AecConstants.DTD_MIN_REF_ENERGY and e_mic > AecConstants.ENERGY_ACTIVE_FLOOR:
            self._mic_energy_erle = OnePoleSmoother.s_Blend(self._mic_energy_erle, e_mic, d)
            self._err_energy_erle = OnePoleSmoother.s_Blend(self._err_energy_erle, e_err_fg, d)
            self._bg_err_smooth = OnePoleSmoother.s_Blend(self._bg_err_smooth, e_err_bg, d)

        # Divergence guard monitors smoothed shadow energy separately before any promotion
        if (
            divergence_guard
            and e_ref > AecConstants.DTD_MIN_REF_ENERGY
            and self._mic_energy_erle > AecConstants.DIV_MIC_FLOOR
            and self._bg_err_smooth
            > AecConstants.DIVERGENCE_RATIO * self._mic_energy_erle + AecConstants.DIV_ENERGY_EPS
        ):
            self._divergence_streak += 1
            if self._divergence_streak >= AecConstants.DIVERGENCE_PATIENCE_BLOCKS:
                np.copyto(self._w_shadow, self._weights)
                self._bg_err_smooth = self._err_energy_erle
                self._divergence_resets += 1
                self._divergence_streak = 0
                self._promote_streak = 0
                err_bg = err_fg
                e_err_bg = e_err_fg
        else:
            self._divergence_streak = 0

        if divergence_guard and self._fg_diverged(e_ref, e_err_fg, e_mic):
            self._weights *= np.float32(AecConstants.FG_DIV_DECAY)

        # Adapt strictly on shadow filter using Valin (2007) continuous per-bin error-normalized
        # NLMS
        inst_pow = np.sum(np.real(x_ordered * np.conj(x_ordered)), axis=0).astype(
            np.float32, copy=False
        )
        self._sxx = (
            AecConstants.SXX_DECAY * self._sxx
            + (DspConstants.UNITY - AecConstants.SXX_DECAY) * inst_pow
        )

        mu_cap = (
            min(
                AecConstants.MAX_STEP_SIZE,
                max(
                    AecConstants.VALIN_MU_MIN_CAP,
                    float(step_size) * AecConstants.VALIN_MU_STEP_MULT,
                ),
            )
            if float(step_size) > DspConstants.ZERO
            else DspConstants.ZERO
        )
        if alpha_dtd <= DspConstants.ZERO and dtd is None:
            mu_cap = DspConstants.ZERO
        if (
            mu_cap > DspConstants.ZERO
            and has_ref
            and e_ref > AecConstants.DTD_MIN_REF_ENERGY
            and e_mic > AecConstants.ENERGY_ACTIVE_FLOOR
        ):
            self._err_padded[:blk] = DspConstants.ZERO
            self._err_padded[blk:] = err_bg
            err_spec = FftEngine.s_Rfft(self._err_padded, n=n_fft).astype(np.complex64, copy=False)
            inst_see = np.real(err_spec * np.conj(err_spec)).astype(np.float32, copy=False)
            inst_syy = np.real(echo_bg_spec * np.conj(echo_bg_spec)).astype(np.float32, copy=False)
            s_v = AecConstants.VALIN_SPEC_SMOOTH
            self._see = OnePoleSmoother.s_Blend(self._see, inst_see, s_v)
            self._syy = OnePoleSmoother.s_Blend(self._syy, inst_syy, s_v)

            yy_tot = float(np.sum(self._syy))
            ee_tot = float(np.sum(self._see))
            if yy_tot > AecConstants.VALIN_YY_MIN_SUM:
                inst_eta = min(
                    AecConstants.VALIN_ETA_MAX,
                    max(
                        AecConstants.VALIN_ETA_MIN,
                        ee_tot / (yy_tot + DspPrimitiveConstants.EPSILON),
                    ),
                )
                a_eta = (
                    AecConstants.VALIN_ETA_UP_SMOOTH
                    if inst_eta > self._leak_est
                    else AecConstants.VALIN_ETA_DOWN_SMOOTH
                )
                self._leak_est = OnePoleSmoother.s_Blend(self._leak_est, inst_eta, a_eta)

            g_cold = (
                max(
                    AecConstants.VALIN_COLD_GAIN_MIN,
                    min(AecConstants.VALIN_COLD_GAIN_MAX, dtd.get_path_gain_estimate()),
                )
                if dtd is not None
                else AecConstants.VALIN_COLD_GAIN_MIN
            )
            echo_pow_proxy = np.maximum(
                self._syy,
                (inst_pow / float(p_count)) * (AecConstants.VALIN_COLD_PROXY_HALF * g_cold),
            )
            res_echo_est = self._leak_est * echo_pow_proxy + AecConstants.VALIN_COLD_FLOOR_SCALE * (
                self._sxx / float(p_count)
            )
            mu_k = np.minimum(
                mu_cap,
                AecConstants.VALIN_STEP_SCALE
                * res_echo_est
                / (np.maximum(inst_see, self._see) + AecConstants.VALIN_SEE_EPS),
            ).astype(np.float32, copy=False)

            reg_floor = max(
                AecConstants.NLMS_REG_DELTA,
                AecConstants.NLMS_REG_FRACTION * float(np.mean(self._sxx)),
            )
            norm_step = (mu_k / (self._sxx + reg_floor)).astype(np.float32, copy=False)
            weighted_err = err_spec * norm_step
            self._w_shadow *= np.float32(DspConstants.UNITY - AecConstants.NLMS_LEAK)
            self._w_shadow += np.conj(x_ordered) * weighted_err[np.newaxis, :]

            # Batched time-domain gradient constraint keeps all shadow partitions strictly linear
            w_time = FftEngine.s_Irfft(self._w_shadow, n=n_fft, axis=1)
            w_time[:, blk:] = DspConstants.ZERO
            self._w_shadow = FftEngine.s_Rfft(w_time, n=n_fft, axis=1).astype(
                np.complex64, copy=False
            )

        # Promote shadow weights to foreground only when consistently reducing error below raw mic
        if (
            e_ref > AecConstants.DTD_MIN_REF_ENERGY
            and e_mic > AecConstants.ENERGY_ACTIVE_FLOOR
            and e_err_bg < e_mic
            and self._bg_err_smooth < AecConstants.SHADOW_PROMOTE_MIC_RATIO * self._mic_energy_erle
            and self._bg_err_smooth
            <= AecConstants.SHADOW_PROMOTE_RATIO * self._err_energy_erle
            + AecConstants.PROMOTE_ENERGY_EPS
        ):
            self._promote_streak += 1
            if self._promote_streak >= AecConstants.SHADOW_PROMOTE_STREAK:
                np.copyto(self._weights, self._w_shadow)
                self._err_energy_erle = self._bg_err_smooth
                echo_fg = echo_bg
                err_fg = err_bg
                e_err_fg = e_err_bg
                self._promote_streak = 0
        else:
            self._promote_streak = 0

        # Non-amplifying orthogonal projection guard: guarantee output energy <= input energy per
        # frame
        if e_err_fg > e_mic:
            echo_pow = float(np.dot(echo_fg, echo_fg))
            if echo_pow > DspPrimitiveConstants.EPSILON:
                beta = float(np.dot(mic_128[:blk], echo_fg)) / echo_pow
                beta = max(DspConstants.ZERO, min(DspConstants.UNITY, beta))
            else:
                beta = DspConstants.ZERO
            if beta <= DspConstants.ZERO:
                np.copyto(err_out[:blk], mic_128[:blk], casting="unsafe")
                echo_out[:blk] = DspConstants.ZERO
                e_err_fg = e_mic
            else:
                scaled_echo = (echo_fg * np.float32(beta)).astype(np.float32, copy=False)
                np.subtract(mic_128[:blk], scaled_echo, out=err_out[:blk])
                np.copyto(echo_out[:blk], scaled_echo, casting="unsafe")
                e_err_fg = float(np.mean(np.square(err_out[:blk], dtype=np.float32)))
        else:
            np.copyto(err_out[:blk], err_fg, casting="unsafe")
            np.copyto(echo_out[:blk], echo_fg, casting="unsafe")

        if e_ref > AecConstants.DTD_MIN_REF_ENERGY and e_mic > AecConstants.ENERGY_ACTIVE_FLOOR:
            ratio = self._mic_energy_erle / max(
                self._err_energy_erle, DspPrimitiveConstants.EPSILON
            )
            erle = DspUnitConverter.s_PowerRatioToDb(ratio, DspConstants.UNITY)
            self._erle_db = min(AecConstants.MAX_ERLE_DB, erle)
        else:
            self._erle_db *= AecConstants.ERLE_IDLE_DECAY
        return self._erle_db

    def _fg_diverged(self, e_ref: float, e_err_fg: float, e_mic: float) -> bool:
        """Return True if foreground filter itself begins injecting energy above raw mic."""
        return (
            e_ref > AecConstants.DTD_MIN_REF_ENERGY
            and e_mic > AecConstants.ENERGY_ACTIVE_FLOOR
            and (
                e_err_fg > AecConstants.FG_DIV_RATIO * e_mic + AecConstants.DIV_ENERGY_EPS
                or self._err_energy_erle
                > AecConstants.FG_DIV_RATIO * self._mic_energy_erle + AecConstants.DIV_ENERGY_EPS
            )
        )

    def process_block(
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
        """Run PBFDAF across arbitrary multiples/sub-multiples of 128 samples cleanly."""
        n = int(mic_blk.shape[0])
        blk = AecConstants.PBFDAF_BLOCK_SIZE
        if n == blk:
            return self._process_128_frame(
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
        last_erle = self._erle_db
        while offset + blk <= n:
            last_erle = self._process_128_frame(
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
