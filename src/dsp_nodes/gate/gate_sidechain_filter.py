"""GATE gate sidechain filter."""

import numpy as np

from src.dsp_core import (
    DspBaseConstants,
)
from src.dsp_math import (
    BiquadDesigner,
    BiquadSosCascade,
    DspConstants,
    FilterKind,
)
from src.dsp_nodes.gate.constants import GateConstants


class GateSidechainFilter:
    """Configurable 4th-order HPF + 2nd-order LPF Butterworth bandpass on detection path only."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        enabled: bool = GateConstants.DEFAULT_SIDECHAIN_ENABLED,
        hpf_hz: float = GateConstants.DEFAULT_SIDECHAIN_HPF_HZ,
        lpf_hz: float = GateConstants.DEFAULT_SIDECHAIN_LPF_HZ,
    ) -> None:
        self.m_sample_rate: int = sample_rate
        self.m_enabled: bool = enabled
        self._hpf_hz: float = float(hpf_hz)
        self._lpf_hz: float = float(lpf_hz)
        self._cascade: BiquadSosCascade = BiquadSosCascade()
        self.configure(
            sample_rate=sample_rate,
            enabled=enabled,
            hpf_hz=hpf_hz,
            lpf_hz=lpf_hz,
        )

    def configure(
        self,
        sample_rate: int,
        enabled: bool,
        hpf_hz: float,
        lpf_hz: float,
    ) -> bool:
        """Design float64 Butterworth SOS cascade for vocal sidechain detection."""
        sr = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
        nyq = float(sr) * DspConstants.HALF
        hp = max(
            GateConstants.MIN_SIDECHAIN_HPF_HZ,
            min(
                min(GateConstants.MAX_SIDECHAIN_HPF_HZ, nyq * GateConstants.SIDECHAIN_NYQ_HPF_CAP),
                float(hpf_hz),
            ),
        )
        lp_min = max(
            GateConstants.MIN_SIDECHAIN_LPF_HZ, hp + GateConstants.SIDECHAIN_MIN_BAND_GAP_HZ
        )
        lp = max(
            lp_min,
            min(
                min(GateConstants.MAX_SIDECHAIN_LPF_HZ, nyq * GateConstants.SIDECHAIN_NYQ_LPF_CAP),
                float(lpf_hz),
            ),
        )
        self.m_sample_rate = sr
        self.m_enabled = enabled
        self._hpf_hz = hp
        self._lpf_hz = lp

        sos_hp = BiquadDesigner.s_ButterSos(
            FilterKind.HIGHPASS, GateConstants.SIDECHAIN_HPF_ORDER, hp / nyq
        )
        sos_lp = BiquadDesigner.s_ButterSos(
            FilterKind.LOWPASS, GateConstants.SIDECHAIN_LPF_ORDER, lp / nyq
        )
        combined = np.vstack([sos_hp, sos_lp])
        return self._cascade.m_set_sos(combined)

    def is_enabled(self) -> bool:
        """Return True when vocal-band sidechain filtering is active."""
        return self.m_enabled

    def get_hpf_hz(self) -> float:
        """Return configured sidechain high-pass corner frequency in Hz."""
        return self._hpf_hz

    def get_lpf_hz(self) -> float:
        """Return configured sidechain low-pass corner frequency in Hz."""
        return self._lpf_hz

    def reset(self) -> bool:
        """Zero out internal DF2T biquad delay registers cleanly."""
        return self._cascade.m_reset()

    def process_into(self, src: np.ndarray, dst: np.ndarray, count: int) -> int:
        """Filter src[:count] into dst[:count] for detection (or pass raw when disabled)."""
        if count <= 0:
            return 0
        if not self.m_enabled:
            np.copyto(dst[:count], src[:count], casting="unsafe")
            return count
        return self._cascade.m_process_into(src[:count], dst[:count])
