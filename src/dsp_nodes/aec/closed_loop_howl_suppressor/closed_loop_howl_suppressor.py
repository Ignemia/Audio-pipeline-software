"""Narrowband howl notch (van Waterschoot & Moonen 2011) with an ungated emergency path."""

import numpy as np

from src.dsp_math import (
    DspConstants,
    DspPrimitiveConstants,
)
from src.dsp_nodes.aec.aec_constants import AecConstants


class ClosedLoopHowlSuppressor:
    """PNPR + PAPR + IPMP notch, held off in double talk, plus a five-criteria emergency path."""

    def __init__(self, bins: int = DspPrimitiveConstants.DEFAULT_STFT_SIZE // 2 + 1) -> None:
        """Initialize cumulative-sum buffers and harmonic exclusion masks."""
        try:
            self.__m_bins: int = max(3, bins)
            self.__m_streak: np.ndarray = np.zeros(self.__m_bins, dtype=np.int32)
            self.__m_emergency_streak: np.ndarray = np.zeros(self.__m_bins, dtype=np.int32)
            self.__m_prev_psd: np.ndarray = np.zeros(self.__m_bins, dtype=np.float32)
            self.__m_cs_buf: np.ndarray = np.zeros(self.__m_bins + 1, dtype=np.float64)
            self.__m_lo: np.ndarray = np.zeros(self.__m_bins, dtype=np.int32)
            self.__m_hi: np.ndarray = np.zeros(self.__m_bins, dtype=np.int32)
            self.__m_in_lo: np.ndarray = np.zeros(self.__m_bins, dtype=np.int32)
            self.__m_in_hi: np.ndarray = np.zeros(self.__m_bins, dtype=np.int32)
            self.__m_nb_cnt: np.ndarray = np.ones(self.__m_bins, dtype=np.float32)
            self.__m_h2_valid: np.ndarray = np.zeros(self.__m_bins, dtype=bool)
            self.__m_h2_k: np.ndarray = np.zeros(self.__m_bins, dtype=np.int32)
            self.__m_h2_m1: np.ndarray = np.zeros(self.__m_bins, dtype=np.int32)
            self.__m_h2_p1: np.ndarray = np.zeros(self.__m_bins, dtype=np.int32)
            self.__m_howl_bins_attenuated: int = 0
            if not self.m_configure(self.__m_bins):
                raise RuntimeError("Failed configuring ClosedLoopHowlSuppressor")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing ClosedLoopHowlSuppressor: {exc}") from exc
        finally:
            pass

    def m_configure(self, bins: int) -> bool:
        """Pre-allocate cumulative-sum, harmonic PHPR index bounds, and persistence arrays."""
        try:
            b = max(3, bins)
            self.__m_bins = b
            self.__m_streak = np.zeros(b, dtype=np.int32)
            self.__m_emergency_streak = np.zeros(b, dtype=np.int32)
            self.__m_prev_psd = np.zeros(b, dtype=np.float32)
            self.__m_cs_buf = np.zeros(b + 1, dtype=np.float64)
            idx_k = np.arange(b, dtype=np.int32)
            self.__m_lo = np.maximum(0, idx_k - AecConstants.HOWL_OUTER_RADIUS)
            self.__m_hi = np.minimum(b, idx_k + AecConstants.HOWL_OUTER_RADIUS + 1)
            self.__m_in_lo = np.maximum(0, idx_k - AecConstants.HOWL_INNER_RADIUS)
            self.__m_in_hi = np.minimum(b, idx_k + AecConstants.HOWL_INNER_RADIUS + 1)
            self.__m_nb_cnt = np.maximum(
                1,
                (self.__m_hi - self.__m_lo) - (self.__m_in_hi - self.__m_in_lo),
            ).astype(np.float32)
            self.__m_h2_valid = (idx_k >= 2) & ((2 * idx_k + 1) < b)
            self.__m_h2_k = np.where(self.__m_h2_valid, 2 * idx_k, 0).astype(np.int32)
            self.__m_h2_m1 = np.maximum(0, self.__m_h2_k - 1).astype(np.int32)
            self.__m_h2_p1 = np.minimum(b - 1, self.__m_h2_k + 1).astype(np.int32)
            self.__m_howl_bins_attenuated = 0
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_howl_bins_attenuated(self) -> int:
        """Return count of spectral bins actively notched on the latest hop."""
        try:
            return self.__m_howl_bins_attenuated
        except Exception:
            return 0
        finally:
            pass

    def m_reset(self) -> bool:
        """Reset standard and emergency feedback persistence counters and previous PSD."""
        try:
            self.__m_streak.fill(0)
            self.__m_emergency_streak.fill(0)
            self.__m_prev_psd.fill(DspConstants.ZERO)
            self.__m_cs_buf.fill(DspConstants.ZERO)
            self.__m_howl_bins_attenuated = 0
            return True
        except Exception:
            return False
        finally:
            pass

    def m_compute_gain(
        self,
        psd_raw: np.ndarray,
        has_ref: bool,
        dtd_active: bool,
        gain_floor: float,
        out_gain: np.ndarray,
    ) -> int:
        """Compute per-bin howl notch gain via standard and DTD-independent 5-criteria path."""
        try:
            b = self.__m_bins
            out_gain[:b].fill(DspConstants.UNITY)
            p_view = psd_raw[:b]
            if not has_ref:
                self.__m_streak = np.maximum(0, self.__m_streak - 1)
                self.__m_emergency_streak = np.maximum(0, self.__m_emergency_streak - 1)
                np.copyto(self.__m_prev_psd, p_view, casting="unsafe")
                self.__m_howl_bins_attenuated = 0
                return 0

            frame_avg = float(np.mean(p_view)) + DspPrimitiveConstants.EPSILON
            self.__m_cs_buf[0] = DspConstants.ZERO
            np.cumsum(p_view, dtype=np.float64, out=self.__m_cs_buf[1:])

            nb_sum = (self.__m_cs_buf[self.__m_hi] - self.__m_cs_buf[self.__m_lo]) - (
                self.__m_cs_buf[self.__m_in_hi] - self.__m_cs_buf[self.__m_in_lo]
            )
            nb_mean = (nb_sum / self.__m_nb_cnt).astype(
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
                self.__m_streak = np.where(
                    is_howl, self.__m_streak + 1, np.maximum(0, self.__m_streak - 1)
                )
            else:
                self.__m_streak = np.maximum(0, self.__m_streak - 1)

            h2_peak = (
                np.maximum(
                    p_view[self.__m_h2_m1],
                    np.maximum(p_view[self.__m_h2_k], p_view[self.__m_h2_p1]),
                )
                + DspPrimitiveConstants.EPSILON
            )
            phpr = p_view / h2_peak
            is_harmonic_speech = (
                self.__m_h2_valid
                & (phpr < AecConstants.HOWL_EMERGENCY_PHPR_LINEAR)
                & (p_view < AecConstants.HOWL_EMERGENCY_CLIP_OVERRIDE_POWER)
            )
            ims_ok = p_view >= (AecConstants.HOWL_EMERGENCY_IMS_RATIO * self.__m_prev_psd)
            is_emergency = (
                (pnpr > AecConstants.HOWL_EMERGENCY_PNPR_LINEAR)
                & (papr > AecConstants.HOWL_EMERGENCY_PAPR_LINEAR)
                & (p_view > AecConstants.HOWL_EMERGENCY_MIN_BIN_POWER)
                & (~is_harmonic_speech)
                & ims_ok
            )
            self.__m_emergency_streak = np.where(
                is_emergency,
                self.__m_emergency_streak + 1,
                np.maximum(0, self.__m_emergency_streak - 1),
            )
            np.copyto(self.__m_prev_psd, p_view, casting="unsafe")

            active = (self.__m_streak >= AecConstants.HOWL_STREAK_HOPS) | (
                self.__m_emergency_streak >= AecConstants.HOWL_EMERGENCY_STREAK_HOPS
            )
            count = int(np.count_nonzero(active))
            self.__m_howl_bins_attenuated = count
            if count > 0:
                notch = np.maximum(
                    np.float32(gain_floor),
                    np.float32(DspConstants.UNITY)
                    / np.sqrt(np.maximum(np.float32(DspConstants.UNITY), pnpr)),
                )
                np.copyto(out_gain[:b], notch, where=active)
            return count
        except Exception as exc:
            raise RuntimeError(f"ClosedLoopHowlSuppressor gain failed: {exc}") from exc
        finally:
            pass

