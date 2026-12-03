"""AEC closed loop howl suppressor."""

import numpy as np

from src.dsp_math import (
    DspConstants,
    DspPrimitiveConstants,
)
from src.dsp_nodes.aec.constants import AecConstants


class ClosedLoopHowlSuppressor:
    """DTD-gated van Waterschoot & Moonen (2011) PNPR + PAPR + IPMP narrowband feedback suppressor.
    """

    def __init__(self, bins: int = DspPrimitiveConstants.DEFAULT_STFT_SIZE // 2 + 1) -> None:
        self._bins: int = max(3, bins)
        self._streak: np.ndarray = np.zeros(self._bins, dtype=np.int32)
        self._emergency_streak: np.ndarray = np.zeros(self._bins, dtype=np.int32)
        self._prev_psd: np.ndarray = np.zeros(self._bins, dtype=np.float32)
        self._cs_buf: np.ndarray = np.zeros(self._bins + 1, dtype=np.float64)
        self._lo: np.ndarray = np.zeros(self._bins, dtype=np.int32)
        self._hi: np.ndarray = np.zeros(self._bins, dtype=np.int32)
        self._in_lo: np.ndarray = np.zeros(self._bins, dtype=np.int32)
        self._in_hi: np.ndarray = np.zeros(self._bins, dtype=np.int32)
        self._nb_cnt: np.ndarray = np.ones(self._bins, dtype=np.float32)
        self._h2_valid: np.ndarray = np.zeros(self._bins, dtype=bool)
        self._h2_k: np.ndarray = np.zeros(self._bins, dtype=np.int32)
        self._h2_m1: np.ndarray = np.zeros(self._bins, dtype=np.int32)
        self._h2_p1: np.ndarray = np.zeros(self._bins, dtype=np.int32)
        self._howl_bins_attenuated: int = 0
        self.configure(self._bins)

    def configure(self, bins: int) -> bool:
        """Pre-allocate cumulative-sum, harmonic PHPR index bounds, and persistence arrays."""
        b = max(3, bins)
        self._bins = b
        self._streak = np.zeros(b, dtype=np.int32)
        self._emergency_streak = np.zeros(b, dtype=np.int32)
        self._prev_psd = np.zeros(b, dtype=np.float32)
        self._cs_buf = np.zeros(b + 1, dtype=np.float64)
        idx_k = np.arange(b, dtype=np.int32)
        self._lo = np.maximum(0, idx_k - AecConstants.HOWL_OUTER_RADIUS)
        self._hi = np.minimum(b, idx_k + AecConstants.HOWL_OUTER_RADIUS + 1)
        self._in_lo = np.maximum(0, idx_k - AecConstants.HOWL_INNER_RADIUS)
        self._in_hi = np.minimum(b, idx_k + AecConstants.HOWL_INNER_RADIUS + 1)
        self._nb_cnt = np.maximum(
            1,
            (self._hi - self._lo) - (self._in_hi - self._in_lo),
        ).astype(np.float32)
        self._h2_valid = (idx_k >= 2) & ((2 * idx_k + 1) < b)
        self._h2_k = np.where(self._h2_valid, 2 * idx_k, 0).astype(np.int32)
        self._h2_m1 = np.maximum(0, self._h2_k - 1).astype(np.int32)
        self._h2_p1 = np.minimum(b - 1, self._h2_k + 1).astype(np.int32)
        self._howl_bins_attenuated = 0
        return True

    def get_howl_bins_attenuated(self) -> int:
        """Return count of spectral bins actively notched on the latest hop."""
        return self._howl_bins_attenuated

    def reset(self) -> bool:
        """Reset standard and emergency feedback persistence counters and previous PSD."""
        self._streak.fill(0)
        self._emergency_streak.fill(0)
        self._prev_psd.fill(DspConstants.ZERO)
        self._cs_buf.fill(DspConstants.ZERO)
        self._howl_bins_attenuated = 0
        return True

    def compute_gain(
        self,
        psd_raw: np.ndarray,
        has_ref: bool,
        dtd_active: bool,
        gain_floor: float,
        out_gain: np.ndarray,
    ) -> int:
        """Compute per-bin howl notch gain via standard non-DTD detector and DTD-independent
        5-criteria
        override.
        """
        b = self._bins
        out_gain[:b].fill(DspConstants.UNITY)
        p_view = psd_raw[:b]
        if not has_ref:
            self._streak = np.maximum(0, self._streak - 1)
            self._emergency_streak = np.maximum(0, self._emergency_streak - 1)
            np.copyto(self._prev_psd, p_view, casting="unsafe")
            self._howl_bins_attenuated = 0
            return 0

        frame_avg = float(np.mean(p_view)) + DspPrimitiveConstants.EPSILON
        self._cs_buf[0] = DspConstants.ZERO
        np.cumsum(p_view, dtype=np.float64, out=self._cs_buf[1:])

        nb_sum = (self._cs_buf[self._hi] - self._cs_buf[self._lo]) - (
            self._cs_buf[self._in_hi] - self._cs_buf[self._in_lo]
        )
        nb_mean = (nb_sum / self._nb_cnt).astype(
            np.float32, copy=False
        ) + DspPrimitiveConstants.EPSILON
        pnpr = p_view / nb_mean
        papr = p_view / frame_avg

        if not dtd_active:
            is_howl = (
                (pnpr > AecConstants.HOWL_PNPR_LINEAR)
                & (papr > AecConstants.HOWL_PAPR_LINEAR)
                & (p_view > AecConstants.HOWL_MIN_BIN_POWER)
            )
            self._streak = np.where(is_howl, self._streak + 1, np.maximum(0, self._streak - 1))
        else:
            self._streak = np.maximum(0, self._streak - 1)

        # DTD-independent 5-criteria emergency path: PNPR + PAPR + PHPR(2f0) + IMS + 18-hop IPMP
        h2_peak = (
            np.maximum(
                p_view[self._h2_m1],
                np.maximum(p_view[self._h2_k], p_view[self._h2_p1]),
            )
            + DspPrimitiveConstants.EPSILON
        )
        phpr = p_view / h2_peak
        is_harmonic_speech = (
            self._h2_valid
            & (phpr < AecConstants.HOWL_EMERGENCY_PHPR_LINEAR)
            & (p_view < AecConstants.HOWL_EMERGENCY_CLIP_OVERRIDE_POWER)
        )
        ims_ok = p_view >= (AecConstants.HOWL_EMERGENCY_IMS_RATIO * self._prev_psd)
        is_emergency = (
            (pnpr > AecConstants.HOWL_EMERGENCY_PNPR_LINEAR)
            & (papr > AecConstants.HOWL_EMERGENCY_PAPR_LINEAR)
            & (p_view > AecConstants.HOWL_EMERGENCY_MIN_BIN_POWER)
            & (~is_harmonic_speech)
            & ims_ok
        )
        self._emergency_streak = np.where(
            is_emergency,
            self._emergency_streak + 1,
            np.maximum(0, self._emergency_streak - 1),
        )
        np.copyto(self._prev_psd, p_view, casting="unsafe")

        active = (self._streak >= AecConstants.HOWL_STREAK_HOPS) | (
            self._emergency_streak >= AecConstants.HOWL_EMERGENCY_STREAK_HOPS
        )
        count = int(np.count_nonzero(active))
        self._howl_bins_attenuated = count
        if count > 0:
            notch = np.maximum(
                np.float32(gain_floor),
                np.float32(DspConstants.UNITY)
                / np.sqrt(np.maximum(np.float32(DspConstants.UNITY), pnpr)),
            )
            np.copyto(out_gain[:b], notch, where=active)
        return count
