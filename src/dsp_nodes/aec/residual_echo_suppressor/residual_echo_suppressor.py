"""Residual echo estimate and the gain per bin that removes it."""

import numpy as np

from src.dsp_math import (
    DspConstants,
    DspPrimitiveConstants,
    DspUnitConverter,
    OnePoleSmoother,
)
from src.dsp_nodes.aec.aec_constants import AecConstants


class ResidualEchoSuppressor:
    """Estimates the leftover echo from the echo estimate, or from the speaker sound itself.

    The speaker sound is used while the adaptive filter has not learned the room yet.
    """

    def __init__(self) -> None:
        """Allocate the spectra and start with the default depth."""
        try:
            bins = AecConstants.POST_BINS
            self.__m_psd_echo: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_psd_ref_hold: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_residual: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_sub_erle: np.ndarray = (
                np.ones(bins, dtype=np.float32) * AecConstants.RES_SUB_ERLE_INIT
            )
            self.__m_work: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_erle_now: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_is_echo: np.ndarray = np.zeros(bins, dtype=np.bool_)
            self.__m_is_above: np.ndarray = np.zeros(bins, dtype=np.bool_)
            self.__m_cold_echo_hops: int = 0
            self.__m_low_erle_hops: int = 0
            self.__m_post_reset_hops: int = 0
            self.__m_depth_db: float = AecConstants.DEFAULT_RES_DEPTH_DB
        except Exception as exc:
            raise RuntimeError(f"Failed initializing ResidualEchoSuppressor: {exc}") from exc
        finally:
            pass

    def m_configure(self, depth_db: float) -> bool:
        """Set how far the echo is lowered; 0 dB switches the suppression off."""
        try:
            self.__m_depth_db = float(depth_db)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_is_enabled(self) -> bool:
        """Return True when the depth is above 0 dB."""
        try:
            return self.__m_depth_db > DspConstants.ZERO
        except Exception as exc:
            raise RuntimeError(f"Residual echo depth is missing: {exc}") from exc
        finally:
            pass

    def m_notify_linear_reset(self) -> bool:
        """Lean on the speaker sound for a while: the adaptive filter starts over."""
        try:
            self.__m_post_reset_hops = AecConstants.RES_FALLBACK_POST_RESET_HOPS
            return True
        except Exception:
            return False
        finally:
            pass

    def m_clear_reference_history(self) -> bool:
        """Forget the stored speaker spectrum."""
        try:
            self.__m_psd_ref_hold.fill(DspConstants.ZERO)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Forget every spectrum and all hop counts."""
        try:
            self.__m_psd_echo.fill(DspConstants.ZERO)
            self.__m_residual.fill(DspConstants.ZERO)
            self.__m_sub_erle.fill(AecConstants.RES_SUB_ERLE_INIT)
            self.__m_cold_echo_hops = 0
            self.__m_low_erle_hops = 0
            self.__m_post_reset_hops = 0
            return self.m_clear_reference_history()
        except Exception:
            return False
        finally:
            pass

    def m_track_spectra(
        self, psd_mic: np.ndarray, psd_echo_now: np.ndarray, psd_ref_now: np.ndarray | None
    ) -> bool:
        """Take in the spectra of this hop; psd_ref_now is None while no speaker is used."""
        try:
            OnePoleSmoother.s_BlendInto(
                self.__m_psd_echo, psd_echo_now, AecConstants.RES_POST_PSD_SMOOTH, self.__m_work
            )
            self.__m_psd_ref_hold *= np.float32(AecConstants.RES_FALLBACK_HOLD_DECAY)
            if psd_ref_now is not None:
                np.maximum(psd_ref_now, self.__m_psd_ref_hold, out=self.__m_psd_ref_hold)
            return self.__m_track_sub_erle(psd_mic)
        except Exception as exc:
            raise RuntimeError(f"Residual echo spectra failed: {exc}") from exc
        finally:
            pass

    def __m_track_sub_erle(self, psd_mic: np.ndarray) -> bool:
        """Follow the echo reduction per bin, in the bins that echo dominates."""
        try:
            work, erle_now, is_echo = self.__m_work, self.__m_erle_now, self.__m_is_echo
            np.add(self.__m_psd_echo, psd_mic, out=erle_now)
            np.add(psd_mic, DspPrimitiveConstants.EPSILON, out=work)
            np.divide(erle_now, work, out=erle_now)
            np.clip(erle_now, DspConstants.UNITY, AecConstants.RES_SUB_ERLE_MAX, out=erle_now)
            np.greater(self.__m_psd_echo, AecConstants.RES_ECHO_DOM_MIN_PSD, out=is_echo)
            np.multiply(psd_mic, AecConstants.RES_ECHO_DOM_RATIO, out=work)
            np.greater(self.__m_psd_echo, work, out=self.__m_is_above)
            np.logical_and(is_echo, self.__m_is_above, out=is_echo)
            smoothing = AecConstants.RES_SUB_ERLE_SMOOTH
            np.multiply(erle_now, DspConstants.UNITY - smoothing, out=erle_now)
            np.multiply(self.__m_sub_erle, smoothing, out=work)
            np.add(work, erle_now, out=work)
            np.copyto(self.__m_sub_erle, work, where=is_echo)
            return True
        except Exception as exc:
            raise RuntimeError(f"Echo reduction per bin failed: {exc}") from exc
        finally:
            pass

    def __m_needs_speaker_sound(
        self,
        has_echo_estimate: bool,
        has_speaker: bool,
        aec_active: bool,
        dtd_active: bool,
        linear_erle_db: float,
    ) -> bool:
        """Count the hops without a useful echo estimate; True when there were too many."""
        try:
            is_cold = aec_active and not has_echo_estimate
            self.__m_cold_echo_hops = self.__m_cold_echo_hops + 1 if is_cold else 0
            is_poor = (
                aec_active
                and not dtd_active
                and has_speaker
                and linear_erle_db < AecConstants.RES_FALLBACK_MIN_ERLE_DB
            )
            self.__m_low_erle_hops = self.__m_low_erle_hops + 1 if is_poor else 0
            if has_echo_estimate and linear_erle_db >= AecConstants.DELAY_RESET_BYPASS_ERLE_DB:
                self.__m_post_reset_hops = 0
            is_needed = (
                self.__m_post_reset_hops > 0
                or self.__m_cold_echo_hops >= AecConstants.RES_FALLBACK_COLD_HOPS
                or self.__m_low_erle_hops >= AecConstants.RES_FALLBACK_LOW_ERLE_HOPS
            )
            if self.__m_post_reset_hops > 0:
                self.__m_post_reset_hops -= 1
            return is_needed
        except Exception as exc:
            raise RuntimeError(f"Residual echo source choice failed: {exc}") from exc
        finally:
            pass

    def __m_estimate_residual(self, uses_echo: bool, uses_speaker: bool) -> bool:
        """Write the leftover echo power per bin from the sources in use."""
        try:
            residual = self.__m_residual
            residual.fill(DspConstants.ZERO)
            if uses_echo:
                lowest = np.float32(AecConstants.RES_SUB_ERLE_FLOOR)
                np.maximum(self.__m_sub_erle, lowest, out=self.__m_work)
                np.divide(self.__m_psd_echo, self.__m_work, out=residual)
            if uses_speaker:
                path_gain = np.float32(AecConstants.RES_FALLBACK_PATH_GAIN)
                np.multiply(self.__m_psd_ref_hold, path_gain, out=self.__m_work)
                np.maximum(residual, self.__m_work, out=residual)
            return True
        except Exception as exc:
            raise RuntimeError(f"Residual echo estimate failed: {exc}") from exc
        finally:
            pass

    def m_compute_gain(
        self,
        psd_mic: np.ndarray,
        echo_energy: float,
        ref_energy: float,
        aec_active: bool,
        dtd_active: bool,
        linear_erle_db: float,
        gain_floor: float,
        out_gain: np.ndarray,
    ) -> bool:
        """Write the gain per bin after m_track_spectra; all ones and False without echo."""
        try:
            has_echo_estimate = echo_energy > AecConstants.POST_RES_MIN_ECHO_ENERGY
            has_speaker = ref_energy > AecConstants.POST_RES_MIN_ECHO_ENERGY
            is_needed = self.__m_needs_speaker_sound(
                has_echo_estimate, has_speaker, aec_active, dtd_active, linear_erle_db
            )
            is_on = aec_active and self.m_is_enabled()
            uses_echo = is_on and has_echo_estimate
            uses_speaker = is_on and has_speaker and is_needed
            if not (uses_echo or uses_speaker):
                out_gain.fill(DspConstants.UNITY)
                return False
            self.__m_estimate_residual(uses_echo, uses_speaker)
            over_subtraction = (
                AecConstants.POST_RES_BETA_BASE
                + (self.__m_depth_db / AecConstants.MAX_RES_DEPTH_DB)
                * AecConstants.POST_RES_BETA_SPAN
            )
            lowest = max(gain_floor, DspUnitConverter.s_DbToLinear(-self.__m_depth_db))
            if dtd_active and not uses_echo:  # a guess from the speaker alone must spare speech
                lowest = max(
                    lowest,
                    DspUnitConverter.s_DbToLinear(AecConstants.RES_FALLBACK_DTD_GAIN_FLOOR_DB),
                )
            np.multiply(self.__m_residual, over_subtraction, out=self.__m_work)
            np.subtract(psd_mic, self.__m_work, out=out_gain)
            np.add(psd_mic, DspPrimitiveConstants.EPSILON, out=self.__m_work)
            np.divide(out_gain, self.__m_work, out=out_gain)
            np.clip(out_gain, lowest, DspConstants.UNITY, out=out_gain)
            return True
        except Exception as exc:
            raise RuntimeError(f"Residual echo gain failed: {exc}") from exc
        finally:
            pass
