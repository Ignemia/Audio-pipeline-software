"""2nd-order Butterworth sidechain high-pass filter for CompressorNode."""

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math import BiquadDesigner, DspConstants, FilterKind, SwitchableSosFilter
from src.dsp_nodes.compressor.compressor_constants import CompressorConstants


class CompressorSidechainFilter(SwitchableSosFilter):
    """Detector-only 2nd-order Butterworth HPF against rumble and plosives (settable, 0-250 Hz)."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        hpf_hz: float = CompressorConstants.DEFAULT_SIDECHAIN_HPF_HZ,
    ) -> None:
        """Initialize sidechain high-pass SOS cascade."""
        try:
            super().__init__()
            self.__m_designed_corner: float | None = None  # relative to half the sample rate
            if not self.m_configure(sample_rate=sample_rate, hpf_hz=hpf_hz):
                raise RuntimeError("Failed configuring CompressorSidechainFilter")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing CompressorSidechainFilter: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_NormalizedCorner(sample_rate: int, hpf_hz: float) -> float | None:
        """Return the corner relative to half the sample rate, None when it is switched off."""
        try:
            corner_hz = max(
                CompressorConstants.MIN_SIDECHAIN_HPF_HZ,
                min(CompressorConstants.MAX_SIDECHAIN_HPF_HZ, float(hpf_hz)),
            )
            if corner_hz < CompressorConstants.SC_HPF_MIN_ACTIVE_HZ:
                return None
            return corner_hz / (DspConstants.HALF * float(sample_rate))
        except Exception as exc:
            raise RuntimeError(f"Compressor side-chain corner is unknown: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_Design(normalized_corner: float) -> np.ndarray:
        """Return the section of the filter; BiquadDesigner keeps it for the next call."""
        try:
            return BiquadDesigner.s_ButterSos(
                FilterKind.HIGHPASS, CompressorConstants.SC_HPF_ORDER, normalized_corner
            )
        except Exception as exc:
            raise RuntimeError(f"Compressor side-chain design failed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Prepare(sample_rate: int, hpf_hz: float) -> bool:
        """Off the DSP thread: design what m_configure will ask for with the same values."""
        try:
            if sample_rate <= 0:
                return False
            corner = CompressorSidechainFilter.c_NormalizedCorner(sample_rate, hpf_hz)
            return corner is None or CompressorSidechainFilter.c_Design(corner).shape[0] > 0
        except Exception:
            return False
        finally:
            pass

    def m_configure(self, sample_rate: int, hpf_hz: float) -> bool:
        """Take over the corner or bypass below 5 Hz; design only when the corner moved."""
        try:
            if sample_rate <= 0:
                return False
            normalized_corner = self.c_NormalizedCorner(sample_rate, hpf_hz)
            if normalized_corner is None:
                return self.m_set_active(False)
            if normalized_corner != self.__m_designed_corner:
                if not self.m_set_sections(self.c_Design(normalized_corner)):
                    return False
                self.__m_designed_corner = normalized_corner
            return self.m_set_active(True)
        except Exception:
            return False
        finally:
            pass
