"""2nd-order Butterworth sidechain high-pass filter for CompressorNode."""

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

    def m_configure(self, sample_rate: int, hpf_hz: float) -> bool:
        """Take over the corner or bypass below 5 Hz; design only when the corner moved."""
        try:
            if sample_rate <= 0:
                return False
            corner_hz = max(
                CompressorConstants.MIN_SIDECHAIN_HPF_HZ,
                min(CompressorConstants.MAX_SIDECHAIN_HPF_HZ, float(hpf_hz)),
            )
            if corner_hz < CompressorConstants.SC_HPF_MIN_ACTIVE_HZ:
                return self.m_set_active(False)
            nyquist = DspConstants.HALF * float(sample_rate)
            normalized_corner = corner_hz / nyquist
            if normalized_corner != self.__m_designed_corner:
                sos = BiquadDesigner.s_ButterSos(
                    FilterKind.HIGHPASS, CompressorConstants.SC_HPF_ORDER, normalized_corner
                )
                if not self.m_set_sections(sos):
                    return False
                self.__m_designed_corner = normalized_corner
            return self.m_set_active(True)
        except Exception:
            return False
        finally:
            pass
