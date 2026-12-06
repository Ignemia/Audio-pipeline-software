"""2nd-order Butterworth sidechain high-pass filter for CompressorNode."""

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math import BiquadDesigner, BiquadSosCascade, DspConstants, FilterKind
from src.dsp_nodes.compressor.compressor_constants import CompressorConstants


class CompressorSidechainFilter:
    """Detector-only 2nd-order Butterworth HPF blocking sub-100 Hz rumble and plosives."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        hpf_hz: float = CompressorConstants.DEFAULT_SIDECHAIN_HPF_HZ,
    ) -> None:
        """Initialize sidechain high-pass SOS cascade."""
        try:
            self.m_sample_rate: int = sample_rate
            self.__m_hpf_hz: float = hpf_hz
            self.__m_active: bool = False
            self.__m_cascade: BiquadSosCascade = BiquadSosCascade()
            if not self.m_configure(sample_rate=sample_rate, hpf_hz=hpf_hz):
                raise RuntimeError("Failed configuring CompressorSidechainFilter")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing CompressorSidechainFilter: {exc}") from exc
        finally:
            pass

    def m_configure(self, sample_rate: int, hpf_hz: float) -> bool:
        """Design 2nd-order Butterworth HPF SOS or bypass when hpf_hz < 5 Hz."""
        try:
            if sample_rate <= 0:
                return False
            self.m_sample_rate = sample_rate
            self.__m_hpf_hz = max(
                CompressorConstants.MIN_SIDECHAIN_HPF_HZ,
                min(CompressorConstants.MAX_SIDECHAIN_HPF_HZ, float(hpf_hz)),
            )
            if self.__m_hpf_hz < CompressorConstants.SC_HPF_MIN_ACTIVE_HZ:
                self.__m_active = False
                self.__m_cascade.m_reset()
                return True
            nyquist = DspConstants.HALF * float(sample_rate)
            clamped_hz = min(self.__m_hpf_hz, nyquist * CompressorConstants.NYQUIST_GUARD_RATIO)
            wn = clamped_hz / nyquist
            sos = BiquadDesigner.s_ButterSos(
                FilterKind.HIGHPASS, CompressorConstants.SC_HPF_ORDER, wn
            )
            self.__m_cascade.m_set_sos(sos)
            self.__m_active = True
            return True
        except Exception:
            return False
        finally:
            pass

    def m_process_into(self, src: np.ndarray, dst: np.ndarray, count: int) -> int:
        """Filter src[:count] into dst[:count] (or copy cleanly when bypassed)."""
        try:
            if count <= 0:
                return 0
            if not self.__m_active:
                np.copyto(dst[:count], src[:count], casting="unsafe")
                return count
            return self.__m_cascade.m_process_into(src[:count], dst[:count])
        except Exception as exc:
            raise RuntimeError(f"CompressorSidechainFilter processing failed: {exc}") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear persistent DF2T filter states."""
        try:
            return self.__m_cascade.m_reset()
        except Exception:
            return False
        finally:
            pass

