"""AEC stationary psd tracker."""

import numpy as np

from src.dsp_math import (
    DspConstants,
    DspPrimitiveConstants,
    OnePoleSmoother,
    SubWindowMinimum,
)
from src.dsp_nodes.aec.constants import AecConstants


class StationaryPsdTracker:
    """Cohen & Berdugo (2002) MCRA stationary noise PSD tracker extracting transient reverb excess.
    """

    def __init__(self, bins: int = DspPrimitiveConstants.DEFAULT_STFT_SIZE // 2 + 1) -> None:
        self._bins: int = max(3, bins)
        self._min_tracker: SubWindowMinimum = SubWindowMinimum(self._bins)
        self._mcra_p: np.ndarray = np.zeros(self._bins, dtype=np.float32)
        self._noise_psd: np.ndarray = np.zeros(self._bins, dtype=np.float32)
        self._primed: bool = False
        self.configure(self._bins)

    def configure(self, bins: int) -> bool:
        """Resize MCRA spectral buffers cleanly for bin count."""
        b = max(3, bins)
        if b != self._bins:
            self._bins = b
            self._min_tracker.m_configure(b)
            self._mcra_p = np.zeros(b, dtype=np.float32)
            self._noise_psd = np.zeros(b, dtype=np.float32)
        return self.reset()

    def get_stationary_psd(self) -> np.ndarray:
        """Return current tracked stationary noise PSD vector."""
        return self._noise_psd

    def reset(self) -> bool:
        """Clear MCRA minimum statistics and stationary noise PSD estimate."""
        self._min_tracker.m_reset()
        self._mcra_p.fill(DspConstants.ZERO)
        self._noise_psd.fill(DspConstants.ZERO)
        self._primed = False
        return True

    def update_and_extract_transient(
        self,
        psd_smooth: np.ndarray,
        transient_out: np.ndarray,
    ) -> float:
        """Update MCRA stationary noise floor and write Habets transient excess into transient_out.
        """
        b = self._bins
        psd_v = psd_smooth[:b]
        if not self._primed:
            np.copyto(self._noise_psd, psd_v, casting="unsafe")
            self._min_tracker.m_prime(psd_v)
            self._primed = True
        else:
            self._min_tracker.m_update(psd_v, AecConstants.MCRA_SUBWIN_HOPS)

            sr_ratio = psd_v / (self._min_tracker.m_get_minimum() + DspPrimitiveConstants.EPSILON)
            indicator = (sr_ratio > AecConstants.MCRA_DELTA).astype(np.float32, copy=False)
            ap = AecConstants.MCRA_ALPHA_P
            self._mcra_p = OnePoleSmoother.s_Blend(self._mcra_p, indicator, ap)
            alpha_d = (
                AecConstants.MCRA_ALPHA_D
                + (DspConstants.UNITY - AecConstants.MCRA_ALPHA_D) * self._mcra_p
            )
            self._noise_psd = OnePoleSmoother.s_Blend(self._noise_psd, psd_v, alpha_d)

        np.subtract(
            psd_v,
            np.float32(AecConstants.MCRA_EXCESS_GAMMA) * self._noise_psd,
            out=transient_out[:b],
        )
        np.maximum(transient_out[:b], DspConstants.ZERO, out=transient_out[:b])
        return float(np.sum(transient_out[:b]))
