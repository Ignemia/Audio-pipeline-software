"""Cohen & Berdugo (2002) MCRA stationary noise PSD tracker."""

import numpy as np

from src.dsp_math import DspConstants, DspPrimitiveConstants, OnePoleSmoother, SubWindowMinimum
from src.dsp_nodes.aec.aec_constants import AecConstants


class StationaryPsdTracker:
    """MCRA stationary noise PSD tracker extracting transient reverb excess."""

    def __init__(self) -> None:
        """Initialize MCRA sub-window minimum tracker and PSD state buffers."""
        try:
            bins = AecConstants.POST_BINS
            self.__m_min_tracker: SubWindowMinimum = SubWindowMinimum(bins)
            self.__m_mcra_p: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_noise_psd: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_work: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_indicator: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_alpha: np.ndarray = np.zeros(bins, dtype=np.float32)
            self.__m_primed: bool = False
            if not self.m_reset():
                raise RuntimeError("Failed resetting StationaryPsdTracker")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing StationaryPsdTracker: {exc}") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear MCRA minimum statistics and stationary noise PSD estimate."""
        try:
            self.__m_min_tracker.m_reset()
            self.__m_mcra_p.fill(DspConstants.ZERO)
            self.__m_noise_psd.fill(DspConstants.ZERO)
            self.__m_primed = False
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_follow_noise(self, psd: np.ndarray) -> bool:
        """Follow the noise floor, slowly in bins that hold speech."""
        try:
            work = self.__m_work
            self.__m_min_tracker.m_update(psd, AecConstants.MCRA_SUBWIN_HOPS)
            minimum = self.__m_min_tracker.m_get_minimum()
            np.add(minimum, DspPrimitiveConstants.EPSILON, out=work)
            np.divide(psd, work, out=work)
            np.greater(work, AecConstants.MCRA_DELTA, out=self.__m_indicator)
            OnePoleSmoother.s_BlendInto(
                self.__m_mcra_p, self.__m_indicator, AecConstants.MCRA_ALPHA_P, work
            )
            speech_share = DspConstants.UNITY - AecConstants.MCRA_ALPHA_D
            np.multiply(self.__m_mcra_p, speech_share, out=self.__m_alpha)
            np.add(self.__m_alpha, AecConstants.MCRA_ALPHA_D, out=self.__m_alpha)
            return OnePoleSmoother.s_BlendInto(self.__m_noise_psd, psd, self.__m_alpha, work)
        except Exception as exc:
            raise RuntimeError(f"Noise floor update failed: {exc}") from exc
        finally:
            pass

    def m_update_and_extract_transient(
        self,
        psd_smooth: np.ndarray,
        transient_out: np.ndarray,
    ) -> bool:
        """Update MCRA stationary noise floor and write transient excess into transient_out."""
        try:
            bin_count = AecConstants.POST_BINS
            psd_v = psd_smooth[:bin_count]
            if not self.__m_primed:
                np.copyto(self.__m_noise_psd, psd_v, casting="unsafe")
                self.__m_min_tracker.m_prime(psd_v)
                self.__m_primed = True
            else:
                self.__m_follow_noise(psd_v)

            excess = np.multiply(
                self.__m_noise_psd, np.float32(AecConstants.MCRA_EXCESS_GAMMA), out=self.__m_work
            )
            np.subtract(psd_v, excess, out=transient_out[:bin_count])
            np.maximum(transient_out[:bin_count], DspConstants.ZERO, out=transient_out[:bin_count])
            return True
        except Exception as exc:
            raise RuntimeError(f"StationaryPsdTracker update failed: {exc}") from exc
        finally:
            pass

