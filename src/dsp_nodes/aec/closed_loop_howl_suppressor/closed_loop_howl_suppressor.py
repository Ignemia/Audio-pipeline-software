"""Narrowband howl notch (van Waterschoot & Moonen 2011) with an ungated emergency path."""

import numpy as np

from src.dsp_math import DspConstants, DspPrimitiveConstants
from src.dsp_nodes.aec.aec_constants import AecConstants


class ClosedLoopHowlSuppressor:
    """PNPR + PAPR + IPMP notch, held off in double talk, plus a five-criteria emergency path."""

    def __init__(self) -> None:
        """Pre-allocate cumulative-sum, harmonic PHPR index bounds, and persistence arrays."""
        try:
            bin_count = AecConstants.POST_BINS
            self.__m_streak: np.ndarray = np.zeros(bin_count, dtype=np.int32)
            self.__m_emergency_streak: np.ndarray = np.zeros(bin_count, dtype=np.int32)
            self.__m_prev_psd: np.ndarray = np.zeros(bin_count, dtype=np.float32)
            self.__m_cs_buf: np.ndarray = np.zeros(bin_count + 1, dtype=np.float64)
            idx_k = np.arange(bin_count, dtype=np.intp)
            outer, inner = AecConstants.HOWL_OUTER_RADIUS, AecConstants.HOWL_INNER_RADIUS
            self.__m_outer_start: np.ndarray = np.maximum(0, idx_k - outer)
            self.__m_outer_end: np.ndarray = np.minimum(bin_count, idx_k + outer + 1)
            self.__m_inner_start: np.ndarray = np.maximum(0, idx_k - inner)
            self.__m_inner_end: np.ndarray = np.minimum(bin_count, idx_k + inner + 1)
            outer_width = self.__m_outer_end - self.__m_outer_start
            inner_width = self.__m_inner_end - self.__m_inner_start
            self.__m_nb_cnt: np.ndarray = np.maximum(1, outer_width - inner_width).astype(
                np.float64
            )
            self.__m_has_harmonic: np.ndarray = (idx_k >= 2) & ((2 * idx_k + 1) < bin_count)
            harmonic = np.where(self.__m_has_harmonic, 2 * idx_k, 0).astype(np.intp)
            self.__m_harmonic_bin: np.ndarray = harmonic
            self.__m_harmonic_below: np.ndarray = np.maximum(0, harmonic - 1)
            self.__m_harmonic_above: np.ndarray = np.minimum(bin_count - 1, harmonic + 1)
            self.__m_sums: np.ndarray = np.zeros((3, bin_count), dtype=np.float64)
            self.__m_pnpr: np.ndarray = np.zeros(bin_count, dtype=np.float32)
            self.__m_papr: np.ndarray = np.zeros(bin_count, dtype=np.float32)
            self.__m_work: np.ndarray = np.zeros((2, bin_count), dtype=np.float32)
            self.__m_is_found: np.ndarray = np.zeros(bin_count, dtype=np.bool_)
            self.__m_is_passed: np.ndarray = np.zeros(bin_count, dtype=np.bool_)
            self.__m_is_speech: np.ndarray = np.zeros(bin_count, dtype=np.bool_)
            self.__m_raised: np.ndarray = np.zeros(bin_count, dtype=np.int32)
            self.__m_howl_bins_attenuated: int = 0
        except Exception as exc:
            raise RuntimeError(f"Failed initializing ClosedLoopHowlSuppressor: {exc}") from exc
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

    def __m_measure_peaks(self, psd: np.ndarray) -> bool:
        """Compare every bin with its neighbours (PNPR) and with the whole frame (PAPR)."""
        try:
            sums = self.__m_cs_buf
            sums[0] = DspConstants.ZERO
            outer, inner, start = self.__m_sums
            np.copyto(start, psd)
            np.cumsum(start, out=sums[1:])
            # "clip" writes straight into out; every index is inside the array anyway.
            np.take(sums, self.__m_outer_end, out=outer, mode="clip")
            np.take(sums, self.__m_outer_start, out=start, mode="clip")
            np.subtract(outer, start, out=outer)
            np.take(sums, self.__m_inner_end, out=inner, mode="clip")
            np.take(sums, self.__m_inner_start, out=start, mode="clip")
            np.subtract(inner, start, out=inner)
            np.subtract(outer, inner, out=outer)
            np.divide(outer, self.__m_nb_cnt, out=outer)
            neighbour_mean, _ = self.__m_work
            np.copyto(neighbour_mean, outer, casting="same_kind")
            np.add(neighbour_mean, DspPrimitiveConstants.EPSILON, out=neighbour_mean)
            np.divide(psd, neighbour_mean, out=self.__m_pnpr)
            frame_avg = float(np.mean(psd)) + DspPrimitiveConstants.EPSILON
            np.divide(psd, frame_avg, out=self.__m_papr)
            return True
        except Exception as exc:
            raise RuntimeError(f"Howl peak measurement failed: {exc}") from exc
        finally:
            pass

    def __m_find_peaks(
        self, psd: np.ndarray, lowest_pnpr: float, lowest_papr: float, lowest_power: float
    ) -> np.ndarray:
        """Return the mask of the bins above all three limits; valid until the next call."""
        try:
            found, passed = self.__m_is_found, self.__m_is_passed
            np.greater(self.__m_pnpr, lowest_pnpr, out=found)
            np.greater(self.__m_papr, lowest_papr, out=passed)
            np.logical_and(found, passed, out=found)
            np.greater(psd, lowest_power, out=passed)
            return np.logical_and(found, passed, out=found)
        except Exception as exc:
            raise RuntimeError(f"Howl peak search failed: {exc}") from exc
        finally:
            pass

    def __m_count_streak(
        self, streak: np.ndarray, found: np.ndarray | None, needed_hops: int
    ) -> bool:
        """Count up to a little above needed_hops where a peak was found, else down to 0.

        None: found nowhere. Without the upper limit a long tone would keep its notch armed for
        as long as it lasted, and later speech at that frequency would be cut.
        """
        try:
            np.add(streak, 1, out=self.__m_raised)
            highest = needed_hops + AecConstants.HOWL_STREAK_MARGIN_HOPS
            np.minimum(self.__m_raised, highest, out=self.__m_raised)
            np.subtract(streak, 1, out=streak)
            np.maximum(streak, 0, out=streak)
            if found is not None:
                np.copyto(streak, self.__m_raised, where=found)
            return True
        except Exception as exc:
            raise RuntimeError(f"Howl persistence failed: {exc}") from exc
        finally:
            pass

    def __m_find_emergencies(self, psd: np.ndarray) -> np.ndarray:
        """Return the mask of strong lone tones that also last; speech has harmonics."""
        try:
            passed, speech = self.__m_is_passed, self.__m_is_speech
            peak, work = self.__m_work
            np.take(psd, self.__m_harmonic_bin, out=peak, mode="clip")
            np.take(psd, self.__m_harmonic_above, out=work, mode="clip")
            np.maximum(peak, work, out=peak)
            np.take(psd, self.__m_harmonic_below, out=work, mode="clip")
            np.maximum(work, peak, out=peak)
            np.add(peak, DspPrimitiveConstants.EPSILON, out=peak)
            np.divide(psd, peak, out=work)
            np.less(work, AecConstants.HOWL_EMERGENCY_PHPR_LINEAR, out=speech)
            np.logical_and(self.__m_has_harmonic, speech, out=speech)
            np.less(psd, AecConstants.HOWL_EMERGENCY_CLIP_OVERRIDE_POWER, out=passed)
            np.logical_and(speech, passed, out=speech)
            np.logical_not(speech, out=speech)
            found = self.__m_find_peaks(
                psd,
                AecConstants.HOWL_EMERGENCY_PNPR_LINEAR,
                AecConstants.HOWL_EMERGENCY_PAPR_LINEAR,
                AecConstants.HOWL_EMERGENCY_MIN_BIN_POWER,
            )
            np.logical_and(found, speech, out=found)
            np.multiply(self.__m_prev_psd, AecConstants.HOWL_EMERGENCY_IMS_RATIO, out=work)
            np.greater_equal(psd, work, out=passed)
            return np.logical_and(found, passed, out=found)
        except Exception as exc:
            raise RuntimeError(f"Howl emergency search failed: {exc}") from exc
        finally:
            pass

    def __m_notch(self, gain_floor: float, out_gain: np.ndarray) -> int:
        """Lower the bins whose peak lasted long enough; return how many."""
        try:
            active, passed = self.__m_is_found, self.__m_is_passed
            np.greater_equal(self.__m_streak, AecConstants.HOWL_STREAK_HOPS, out=active)
            np.greater_equal(
                self.__m_emergency_streak, AecConstants.HOWL_EMERGENCY_STREAK_HOPS, out=passed
            )
            np.logical_or(active, passed, out=active)
            count = int(np.count_nonzero(active))
            if count > 0:
                notch, _ = self.__m_work
                np.maximum(self.__m_pnpr, np.float32(DspConstants.UNITY), out=notch)
                np.sqrt(notch, out=notch)
                np.divide(np.float32(DspConstants.UNITY), notch, out=notch)
                np.maximum(notch, np.float32(gain_floor), out=notch)
                np.copyto(out_gain, notch, where=active)
            return count
        except Exception as exc:
            raise RuntimeError(f"Howl notch failed: {exc}") from exc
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
            bin_count = AecConstants.POST_BINS
            normal_hops = AecConstants.HOWL_STREAK_HOPS
            emergency_hops = AecConstants.HOWL_EMERGENCY_STREAK_HOPS
            out_gain[:bin_count].fill(DspConstants.UNITY)
            p_view = psd_raw[:bin_count]
            if not has_ref:
                self.__m_count_streak(self.__m_streak, None, normal_hops)
                self.__m_count_streak(self.__m_emergency_streak, None, emergency_hops)
                np.copyto(self.__m_prev_psd, p_view, casting="unsafe")
                self.__m_howl_bins_attenuated = 0
                return 0

            self.__m_measure_peaks(p_view)
            found = None
            if not dtd_active:
                found = self.__m_find_peaks(
                    p_view,
                    AecConstants.HOWL_PNPR_LINEAR,
                    AecConstants.HOWL_PAPR_LINEAR,
                    AecConstants.HOWL_MIN_BIN_POWER,
                )
            self.__m_count_streak(self.__m_streak, found, normal_hops)
            emergencies = self.__m_find_emergencies(p_view)
            self.__m_count_streak(self.__m_emergency_streak, emergencies, emergency_hops)
            np.copyto(self.__m_prev_psd, p_view, casting="unsafe")
            self.__m_howl_bins_attenuated = self.__m_notch(gain_floor, out_gain[:bin_count])
            return self.__m_howl_bins_attenuated
        except Exception as exc:
            raise RuntimeError(f"ClosedLoopHowlSuppressor gain failed: {exc}") from exc
        finally:
            pass
