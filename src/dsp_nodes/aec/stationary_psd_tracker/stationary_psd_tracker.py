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
                self.__m_min_tracker.m_update(psd_v, AecConstants.MCRA_SUBWIN_HOPS)
                power_ratio = psd_v / (
                    self.__m_min_tracker.m_get_minimum() + DspPrimitiveConstants.EPSILON
                )
                indicator = (power_ratio > AecConstants.MCRA_DELTA).astype(np.float32, copy=False)
                self.__m_mcra_p = OnePoleSmoother.s_Blend(
                    self.__m_mcra_p, indicator, AecConstants.MCRA_ALPHA_P
                )
                alpha_d = (
                    AecConstants.MCRA_ALPHA_D
                    + (DspConstants.UNITY - AecConstants.MCRA_ALPHA_D) * self.__m_mcra_p
                )
                self.__m_noise_psd = OnePoleSmoother.s_Blend(self.__m_noise_psd, psd_v, alpha_d)

            np.subtract(
                psd_v,
                np.float32(AecConstants.MCRA_EXCESS_GAMMA) * self.__m_noise_psd,
                out=transient_out[:bin_count],
            )
            np.maximum(transient_out[:bin_count], DspConstants.ZERO, out=transient_out[:bin_count])
            return True
        except Exception as exc:
            raise RuntimeError(f"StationaryPsdTracker update failed: {exc}") from exc
        finally:
            pass

