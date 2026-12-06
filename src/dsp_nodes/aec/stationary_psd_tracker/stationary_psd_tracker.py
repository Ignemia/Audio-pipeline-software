"""Cohen & Berdugo (2002) MCRA stationary noise PSD tracker."""

import numpy as np

from src.dsp_math import (
    DspConstants,
    DspPrimitiveConstants,
    OnePoleSmoother,
    SubWindowMinimum,
)
from src.dsp_nodes.aec.aec_constants import AecConstants


class StationaryPsdTracker:
    """MCRA stationary noise PSD tracker extracting transient reverb excess."""

    def __init__(self, bins: int = DspPrimitiveConstants.DEFAULT_STFT_SIZE // 2 + 1) -> None:
        """Initialize MCRA sub-window minimum tracker and PSD state buffers."""
        try:
            self.__m_bins: int = max(3, bins)
            self.__m_min_tracker: SubWindowMinimum = SubWindowMinimum(self.__m_bins)
            self.__m_mcra_p: np.ndarray = np.zeros(self.__m_bins, dtype=np.float32)
            self.__m_noise_psd: np.ndarray = np.zeros(self.__m_bins, dtype=np.float32)
            self.__m_primed: bool = False
            if not self.m_configure(self.__m_bins):
                raise RuntimeError("Failed configuring StationaryPsdTracker")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing StationaryPsdTracker: {exc}") from exc
        finally:
            pass

    def m_configure(self, bins: int) -> bool:
        """Resize MCRA spectral buffers cleanly for bin count."""
        try:
            b = max(3, bins)
            if b != self.__m_bins:
                self.__m_bins = b
                self.__m_min_tracker.m_configure(b)
                self.__m_mcra_p = np.zeros(b, dtype=np.float32)
                self.__m_noise_psd = np.zeros(b, dtype=np.float32)
            return self.m_reset()
        except Exception:
            return False
        finally:
            pass

    def m_get_stationary_psd(self) -> np.ndarray:
        """Return current tracked stationary noise PSD vector."""
        try:
            return self.__m_noise_psd
        except Exception:
            return np.zeros(self.__m_bins, dtype=np.float32)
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
    ) -> float:
        """Update MCRA stationary noise floor and write transient excess into transient_out."""
        try:
            b = self.__m_bins
            psd_v = psd_smooth[:b]
            if not self.__m_primed:
                np.copyto(self.__m_noise_psd, psd_v, casting="unsafe")
                self.__m_min_tracker.m_prime(psd_v)
                self.__m_primed = True
            else:
                self.__m_min_tracker.m_update(psd_v, AecConstants.MCRA_SUBWIN_HOPS)
                sr_ratio = psd_v / (
                    self.__m_min_tracker.m_get_minimum() + DspPrimitiveConstants.EPSILON
                )
                indicator = (sr_ratio > AecConstants.MCRA_DELTA).astype(np.float32, copy=False)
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
                out=transient_out[:b],
            )
            np.maximum(transient_out[:b], DspConstants.ZERO, out=transient_out[:b])
            return float(np.sum(transient_out[:b]))
        except Exception as exc:
            raise RuntimeError(f"StationaryPsdTracker update failed: {exc}") from exc
        finally:
            pass

