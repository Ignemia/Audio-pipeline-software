"""2nd-order Butterworth sidechain high-pass filter for CompressorNode."""

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math import BiquadDesigner, BiquadSosCascade, DspConstants, FilterKind
from src.dsp_nodes.compressor.constants import CompressorConstants


class CompressorSidechainFilter:
    """Detector-only 2nd-order Butterworth HPF blocking sub-100 Hz rumble and plosives."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        hpf_hz: float = CompressorConstants.DEFAULT_SIDECHAIN_HPF_HZ,
    ) -> None:
        self.m_sample_rate: int = sample_rate
        self._hpf_hz: float = hpf_hz
        self._active: bool = False
        self._cascade: BiquadSosCascade = BiquadSosCascade()
        self.configure(sample_rate=sample_rate, hpf_hz=hpf_hz)

    def configure(self, sample_rate: int, hpf_hz: float) -> bool:
        """Design 2nd-order Butterworth HPF SOS or bypass when hpf_hz < 5 Hz."""
        if sample_rate <= 0:
            return False
        self.m_sample_rate = sample_rate
        self._hpf_hz = max(
            CompressorConstants.MIN_SIDECHAIN_HPF_HZ,
            min(CompressorConstants.MAX_SIDECHAIN_HPF_HZ, float(hpf_hz)),
        )
        if self._hpf_hz < CompressorConstants.SC_HPF_MIN_ACTIVE_HZ:
            self._active = False
            self._cascade.m_reset()
            return True
        nyquist = DspConstants.HALF * float(sample_rate)
        clamped_hz = min(self._hpf_hz, nyquist * CompressorConstants.NYQUIST_GUARD_RATIO)
        wn = clamped_hz / nyquist
        sos = BiquadDesigner.s_ButterSos(
            FilterKind.HIGHPASS, CompressorConstants.SC_HPF_ORDER, wn
        )
        self._cascade.m_set_sos(sos)
        self._active = True
        return True

    def process_into(self, src: np.ndarray, dst: np.ndarray, count: int) -> int:
        """Filter src[:count] into dst[:count] (or copy cleanly when bypassed)."""
        if count <= 0:
            return 0
        if not self._active:
            np.copyto(dst[:count], src[:count], casting="unsafe")
            return count
        return self._cascade.m_process_into(src[:count], dst[:count])

    def reset(self) -> bool:
        """Clear persistent DF2T filter states."""
        return self._cascade.m_reset()
