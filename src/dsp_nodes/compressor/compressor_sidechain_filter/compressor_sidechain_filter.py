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
            corner_hz = max(
                CompressorConstants.MIN_SIDECHAIN_HPF_HZ,
                min(CompressorConstants.MAX_SIDECHAIN_HPF_HZ, float(hpf_hz)),
            )
            if corner_hz < CompressorConstants.SC_HPF_MIN_ACTIVE_HZ:
                return self.m_switch(False) and self.m_reset()
            nyquist = DspConstants.HALF * float(sample_rate)
            clamped_hz = min(corner_hz, nyquist * CompressorConstants.NYQUIST_GUARD_RATIO)
            wn = clamped_hz / nyquist
            sos = BiquadDesigner.s_ButterSos(
                FilterKind.HIGHPASS, CompressorConstants.SC_HPF_ORDER, wn
            )
            return self.m_switch(True, sos)
        except Exception:
            return False
        finally:
            pass
