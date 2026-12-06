"""AEC spectral post filter."""

import math

import numpy as np

from src.dsp_core import (
    DspBaseConstants,
)
from src.dsp_math import (
    DspConstants,
    DspPrimitiveConstants,
    DspUnitConverter,
    OnePoleSmoother,
    StftFrameProcessor,
)
from src.dsp_nodes.aec.closed_loop_howl_suppressor import ClosedLoopHowlSuppressor
from src.dsp_nodes.aec.constants import AecConstants
from src.dsp_nodes.aec.stationary_psd_tracker import StationaryPsdTracker


class SpectralPostFilterService:
    """Combines WebRTC subtractive Wiener RES, MCRA Habets Dereverb & Howl Guard in one 512/128
    STFT.
    """

    def __init__(self, sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE) -> None:
        self.m_sample_rate: int = sample_rate
        self._err_stft: StftFrameProcessor = StftFrameProcessor(
            fft_size=DspPrimitiveConstants.DEFAULT_STFT_SIZE,
            hop_size=DspPrimitiveConstants.DEFAULT_STFT_HOP,
        )
        self._echo_stft: StftFrameProcessor = StftFrameProcessor(
            fft_size=DspPrimitiveConstants.DEFAULT_STFT_SIZE,
            hop_size=DspPrimitiveConstants.DEFAULT_STFT_HOP,
        )
        self._ref_stft: StftFrameProcessor = StftFrameProcessor(
            fft_size=DspPrimitiveConstants.DEFAULT_STFT_SIZE,
            hop_size=DspPrimitiveConstants.DEFAULT_STFT_HOP,
        )
        bins = DspPrimitiveConstants.DEFAULT_STFT_SIZE // 2 + 1
        self._bins: int = bins
        self._psd_ring: np.ndarray = np.zeros(
            (AecConstants.POST_PSD_RING_FRAMES, bins), dtype=np.float32
        )
        self._ring_head: int = 0
        self._reverb_psd: np.ndarray = np.zeros(bins, dtype=np.float32)
        self._psd_err_smooth: np.ndarray = np.zeros(bins, dtype=np.float32)
        self._psd_echo_smooth: np.ndarray = np.zeros(bins, dtype=np.float32)
        self._psd_ref_hold: np.ndarray = np.zeros(bins, dtype=np.float32)
        self._r_linear_buf: np.ndarray = np.zeros(bins, dtype=np.float32)
        self._r_eff_buf: np.ndarray = np.zeros(bins, dtype=np.float32)
        self._psd_transient: np.ndarray = np.zeros(bins, dtype=np.float32)
        self._psd_tmp: np.ndarray = np.zeros(bins, dtype=np.float32)
        self._sub_erle: np.ndarray = (
            np.ones(bins, dtype=np.float32) * AecConstants.RES_SUB_ERLE_INIT
        )
        self._g_total: np.ndarray = np.ones(bins, dtype=np.float32)
        self._g_term: np.ndarray = np.ones(bins, dtype=np.float32)
        self._g_howl: np.ndarray = np.ones(bins, dtype=np.float32)
        self._gain_smooth: np.ndarray = np.ones(bins, dtype=np.float32)
        self._stat_tracker: StationaryPsdTracker = StationaryPsdTracker(bins=bins)
        self._howl_guard: ClosedLoopHowlSuppressor = ClosedLoopHowlSuppressor(bins=bins)

        self._cold_echo_hops: int = 0
        self._low_erle_hops: int = 0
        self._post_reset_hold_hops: int = 0

        self._res_depth_db: float = AecConstants.DEFAULT_RES_DEPTH_DB
        self._gain_floor_db: float = AecConstants.DEFAULT_GAIN_FLOOR_DB
        self._dereverb_enabled: bool = False
        self._dereverb_strength: float = AecConstants.DEFAULT_DEREVERB_STRENGTH
        self._room_rt60_ms: float = AecConstants.DEFAULT_RT60_MS
        self._early_reflect_ms: float = AecConstants.DEFAULT_EARLY_REFLECT_MS
        self._dereverb_reduction_db: float = DspConstants.ZERO

    def configure_sample_rate(self, sample_rate: int) -> bool:
        """Update sample rate used for RT60 and early-reflection frame delay math."""
        self.m_sample_rate = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
        self.reset()
        return True

    def configure_post_params(
        self,
        res_depth_db: float,
        gain_floor_db: float,
        dereverb_enabled: bool,
        dereverb_strength: float,
        room_rt60_ms: float,
        early_reflect_ms: float,
    ) -> bool:
        """Update RES and Room Dereverberation spectral parameters cleanly."""
        self._res_depth_db = float(res_depth_db)
        self._gain_floor_db = float(gain_floor_db)
        self._dereverb_enabled = dereverb_enabled
        self._dereverb_strength = float(dereverb_strength)
        self._room_rt60_ms = float(room_rt60_ms)
        self._early_reflect_ms = float(early_reflect_ms)
        return True

    def get_dereverb_reduction_db(self) -> float:
        """Return smoothed Room Dereverb late-tail attenuation in positive dB."""
        return self._dereverb_reduction_db

    def get_howl_bins_attenuated(self) -> int:
        """Return count of narrowband howling bins notched on latest hop."""
        return self._howl_guard.get_howl_bins_attenuated()

    def notify_linear_reset(self) -> bool:
        """Arm post-reset non-linear render-envelope RES hold after PBFDAF resets."""
        self._post_reset_hold_hops = AecConstants.RES_FALLBACK_POST_RESET_HOPS
        return True

    def reset(self) -> bool:
        """Clear STFT analysis/synthesis histories, PSD smoothers, MCRA, howl & reverb estimators.
        """
        self._err_stft.m_reset()
        self._echo_stft.m_reset()
        self._ref_stft.m_reset()
        self._psd_ring.fill(DspConstants.ZERO)
        self._ring_head = 0
        self._reverb_psd.fill(DspConstants.ZERO)
        self._psd_err_smooth.fill(DspConstants.ZERO)
        self._psd_echo_smooth.fill(DspConstants.ZERO)
        self._psd_ref_hold.fill(DspConstants.ZERO)
        self._r_linear_buf.fill(DspConstants.ZERO)
        self._r_eff_buf.fill(DspConstants.ZERO)
        self._psd_transient.fill(DspConstants.ZERO)
        self._psd_tmp.fill(DspConstants.ZERO)
        self._sub_erle.fill(AecConstants.RES_SUB_ERLE_INIT)
        self._g_total.fill(DspConstants.UNITY)
        self._g_term.fill(DspConstants.UNITY)
        self._g_howl.fill(DspConstants.UNITY)
        self._gain_smooth.fill(DspConstants.UNITY)
        self._stat_tracker.reset()
        self._howl_guard.reset()
        self._cold_echo_hops = 0
        self._low_erle_hops = 0
        self._post_reset_hold_hops = 0
        self._dereverb_reduction_db = DspConstants.ZERO
        return True

    def _smooth_spectrum_3bin(self, src_psd: np.ndarray, dst_psd: np.ndarray) -> bool:
        """Apply light [0.2, 0.6, 0.2] inter-bin smoothing to prevent musical-noise tone spikes."""
        np.copyto(dst_psd, src_psd, casting="unsafe")
        if self._bins >= 3:
            side_w = AecConstants.POST_SPEC_SIDE_WEIGHT
            ctr_w = AecConstants.POST_SPEC_CENTER_WEIGHT
            dst_psd[1:-1] = side_w * src_psd[:-2] + ctr_w * src_psd[1:-1] + side_w * src_psd[2:]
        return True

    def _process_128_hop(
        self,
        err_hop: np.ndarray,
        echo_hop: np.ndarray,
        aec_active: bool,
        out_hop: np.ndarray,
        dtd_active: bool = False,
        aligned_ref: np.ndarray | None = None,
        linear_erle_db: float = DspConstants.ZERO,
    ) -> float:
        """Run 512/128 STFT analysis, compute WebRTC subtractive/fallback RES * MCRA Dereverb * Howl
        guard, and OLA.
        """
        hop = DspPrimitiveConstants.DEFAULT_STFT_HOP
        spec_err = self._err_stft.m_analyze_block(err_hop)
        psd_inst = np.real(spec_err * np.conj(spec_err)).astype(np.float32, copy=False)
        self._smooth_spectrum_3bin(psd_inst, self._psd_tmp)
        s_err = AecConstants.RES_POST_PSD_SMOOTH
        self._psd_err_smooth = OnePoleSmoother.s_Blend(self._psd_err_smooth, self._psd_tmp, s_err)

        gain_floor = DspUnitConverter.s_DbToLinear(self._gain_floor_db)
        self._g_total.fill(DspConstants.UNITY)

        spec_echo = self._echo_stft.m_analyze_block(echo_hop)
        psd_echo_inst = np.real(spec_echo * np.conj(spec_echo)).astype(np.float32, copy=False)
        self._smooth_spectrum_3bin(psd_echo_inst, self._psd_tmp)
        self._psd_echo_smooth = OnePoleSmoother.s_Blend(self._psd_echo_smooth, self._psd_tmp, s_err)

        hold_decay = np.float32(AecConstants.RES_FALLBACK_HOLD_DECAY)
        if aligned_ref is not None:
            spec_ref = self._ref_stft.m_analyze_block(aligned_ref[:hop])
            psd_ref = np.real(spec_ref * np.conj(spec_ref)).astype(np.float32, copy=False)
            np.maximum(psd_ref, hold_decay * self._psd_ref_hold, out=self._psd_ref_hold)
            ref_energy = float(np.mean(np.square(aligned_ref[:hop], dtype=np.float32)))
        else:
            self._psd_ref_hold *= hold_decay
            ref_energy = DspConstants.ZERO

        inst_erle_k = np.clip(
            (self._psd_echo_smooth + self._psd_err_smooth)
            / (self._psd_err_smooth + DspPrimitiveConstants.EPSILON),
            DspConstants.UNITY,
            AecConstants.RES_SUB_ERLE_MAX,
        )
        echo_dom = (self._psd_echo_smooth > AecConstants.RES_ECHO_DOM_MIN_PSD) & (
            self._psd_echo_smooth > AecConstants.RES_ECHO_DOM_RATIO * self._psd_err_smooth
        )
        sub_s = AecConstants.RES_SUB_ERLE_SMOOTH
        self._sub_erle = np.where(
            echo_dom,
            OnePoleSmoother.s_Blend(self._sub_erle, inst_erle_k, sub_s),
            self._sub_erle,
        )

        echo_energy = float(np.mean(np.square(echo_hop[:hop], dtype=np.float32)))
        if aec_active and echo_energy <= AecConstants.POST_RES_MIN_ECHO_ENERGY:
            self._cold_echo_hops += 1
        else:
            self._cold_echo_hops = 0

        if (
            aec_active
            and not dtd_active
            and ref_energy > AecConstants.POST_RES_MIN_ECHO_ENERGY
            and linear_erle_db < AecConstants.RES_FALLBACK_MIN_ERLE_DB
        ):
            self._low_erle_hops += 1
        else:
            self._low_erle_hops = 0

        if (
            echo_energy > AecConstants.POST_RES_MIN_ECHO_ENERGY
            and linear_erle_db >= AecConstants.DELAY_RESET_BYPASS_ERLE_DB
        ):
            self._post_reset_hold_hops = 0

        use_linear = (
            aec_active
            and self._res_depth_db > DspConstants.ZERO
            and echo_energy > AecConstants.POST_RES_MIN_ECHO_ENERGY
        )
        use_fallback = (
            aec_active
            and self._res_depth_db > DspConstants.ZERO
            and aligned_ref is not None
            and ref_energy > AecConstants.POST_RES_MIN_ECHO_ENERGY
            and (
                self._post_reset_hold_hops > 0
                or self._cold_echo_hops >= AecConstants.RES_FALLBACK_COLD_HOPS
                or self._low_erle_hops >= AecConstants.RES_FALLBACK_LOW_ERLE_HOPS
            )
        )

        if use_linear or use_fallback:
            beta_res = (
                AecConstants.POST_RES_BETA_BASE
                + (self._res_depth_db / AecConstants.MAX_RES_DEPTH_DB)
                * AecConstants.POST_RES_BETA_SPAN
            )
            res_floor = max(gain_floor, DspUnitConverter.s_DbToLinear(-self._res_depth_db))
            if use_linear:
                np.divide(
                    self._psd_echo_smooth,
                    np.maximum(np.float32(AecConstants.RES_SUB_ERLE_FLOOR), self._sub_erle),
                    out=self._r_linear_buf,
                )
            else:
                self._r_linear_buf.fill(DspConstants.ZERO)

            if use_fallback and use_linear:
                np.maximum(
                    self._r_linear_buf,
                    np.float32(AecConstants.RES_FALLBACK_PATH_GAIN) * self._psd_ref_hold,
                    out=self._r_eff_buf,
                )
                eff_floor = res_floor
            elif use_fallback:
                np.multiply(
                    self._psd_ref_hold,
                    np.float32(AecConstants.RES_FALLBACK_PATH_GAIN),
                    out=self._r_eff_buf,
                )
                eff_floor = (
                    max(
                        res_floor,
                        DspUnitConverter.s_DbToLinear(AecConstants.RES_FALLBACK_DTD_GAIN_FLOOR_DB),
                    )
                    if dtd_active
                    else res_floor
                )
            else:
                np.copyto(self._r_eff_buf, self._r_linear_buf, casting="unsafe")
                eff_floor = res_floor

            np.divide(
                self._psd_err_smooth - beta_res * self._r_eff_buf,
                self._psd_err_smooth + DspPrimitiveConstants.EPSILON,
                out=self._g_term,
            )
            np.clip(self._g_term, eff_floor, DspConstants.UNITY, out=self._g_term)
            self._g_total *= self._g_term

        if self._post_reset_hold_hops > 0:
            self._post_reset_hold_hops -= 1

        self._stat_tracker.update_and_extract_transient(self._psd_err_smooth, self._psd_transient)

        if self._dereverb_enabled and self._dereverb_strength > DspConstants.ZERO:
            self._ring_head = (self._ring_head + 1) % AecConstants.POST_PSD_RING_FRAMES
            np.copyto(self._psd_ring[self._ring_head], self._psd_transient, casting="unsafe")

            hop_ms = (
                float(DspPrimitiveConstants.DEFAULT_STFT_HOP) * DspConstants.MS_PER_SEC
            ) / float(self.m_sample_rate)
            d_early = max(
                1,
                min(
                    AecConstants.POST_PSD_RING_FRAMES - 1,
                    round(self._early_reflect_ms / hop_ms),
                ),
            )
            delayed_idx = (self._ring_head - d_early) % AecConstants.POST_PSD_RING_FRAMES
            delayed_psd = self._psd_ring[delayed_idx]

            rt60_sec = self._room_rt60_ms / DspConstants.MS_PER_SEC
            alpha_rt60 = math.exp(
                -AecConstants.RT60_LN1000
                * float(DspPrimitiveConstants.DEFAULT_STFT_HOP)
                / (float(self.m_sample_rate) * rt60_sec)
            )
            self._reverb_psd = (
                alpha_rt60 * self._reverb_psd
                + (DspConstants.UNITY - alpha_rt60) * AecConstants.DEREVERB_OVER_SUB * delayed_psd
            )
            strength_scale = self._dereverb_strength / AecConstants.PERCENT_DIVISOR
            derev_floor = max(
                gain_floor,
                DspConstants.UNITY - AecConstants.DEREVERB_FLOOR_SPAN * strength_scale,
            )
            rev_ratio = self._reverb_psd / (self._psd_err_smooth + DspPrimitiveConstants.EPSILON)
            np.divide(
                DspConstants.UNITY,
                DspConstants.UNITY + strength_scale * rev_ratio,
                out=self._g_term,
            )
            np.clip(self._g_term, derev_floor, DspConstants.UNITY, out=self._g_term)
            self._g_total *= self._g_term

            pre_pow = float(np.sum(self._psd_err_smooth)) + DspPrimitiveConstants.EPSILON
            post_pow = (
                float(np.sum(self._psd_err_smooth * np.square(self._g_term)))
                + DspPrimitiveConstants.EPSILON
            )
            inst_red = max(
                DspConstants.ZERO, DspUnitConverter.s_PowerRatioToDb(pre_pow / post_pow)
            )
            t_s = AecConstants.DEREVERB_TELEM_SMOOTH
            self._dereverb_reduction_db = OnePoleSmoother.s_Blend(
                self._dereverb_reduction_db, inst_red, t_s
            )
        else:
            self._dereverb_reduction_db = DspConstants.ZERO

        self._howl_guard.compute_gain(
            psd_raw=psd_inst,
            has_ref=aec_active,
            dtd_active=dtd_active,
            gain_floor=gain_floor,
            out_gain=self._g_howl,
        )
        self._g_total *= self._g_howl

        np.clip(self._g_total, gain_floor, DspConstants.UNITY, out=self._g_total)
        alpha_gain = np.where(
            self._g_total < self._gain_smooth,
            np.float32(AecConstants.POST_GAIN_ATTACK),
            np.float32(AecConstants.POST_GAIN_RELEASE),
        )
        self._gain_smooth = OnePoleSmoother.s_Blend(self._gain_smooth, self._g_total, alpha_gain)
        filtered_spec = spec_err * self._gain_smooth
        self._err_stft.m_synthesize_block(filtered_spec, out_hop)
        return self._dereverb_reduction_db

    def process_block(
        self,
        err_blk: np.ndarray,
        echo_est: np.ndarray,
        aec_active: bool,
        out_blk: np.ndarray,
        stft_required: bool | None = None,
        dtd_active: bool = False,
        aligned_ref: np.ndarray | None = None,
        linear_erle_db: float = DspConstants.ZERO,
    ) -> float:
        """Apply single-STFT post-filter (or clean passthrough if neither RES nor Dereverb needs
        STFT).
        """
        n = int(err_blk.shape[0])
        res_enabled = (
            stft_required if stft_required is not None else aec_active
        ) and self._res_depth_db > DspConstants.ZERO
        if not self._dereverb_enabled and not res_enabled:
            np.copyto(out_blk[:n], err_blk[:n], casting="unsafe")
            self._dereverb_reduction_db = DspConstants.ZERO
            return DspConstants.ZERO

        hop = DspPrimitiveConstants.DEFAULT_STFT_HOP
        if n == hop:
            return self._process_128_hop(
                err_blk,
                echo_est,
                aec_active,
                out_blk,
                dtd_active=dtd_active,
                aligned_ref=aligned_ref,
                linear_erle_db=linear_erle_db,
            )

        offset = 0
        last_red = self._dereverb_reduction_db
        while offset + hop <= n:
            ref_slice = (
                aligned_ref[offset : offset + hop]
                if aligned_ref is not None and aligned_ref.shape[0] >= offset + hop
                else None
            )
            last_red = self._process_128_hop(
                err_blk[offset : offset + hop],
                echo_est[offset : offset + hop],
                aec_active,
                out_blk[offset : offset + hop],
                dtd_active=dtd_active,
                aligned_ref=ref_slice,
                linear_erle_db=linear_erle_db,
            )
            offset += hop
        if offset < n:
            np.copyto(out_blk[offset:n], err_blk[offset:n], casting="unsafe")
        return last_red
