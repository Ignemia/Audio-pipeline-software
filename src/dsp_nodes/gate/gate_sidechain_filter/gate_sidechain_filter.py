"""Vocal-band Butterworth bandpass filter for Noise Gate detection path."""

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math import (
    BiquadDesigner,
    DspConstants,
    FilterKind,
    SwitchableSosFilter,
)
from src.dsp_nodes.gate.gate_constants import GateConstants


class GateSidechainFilter(SwitchableSosFilter):
    """Configurable 4th-order HPF + 2nd-order LPF Butterworth bandpass on detection path only."""

    def __init__(
        self,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        enabled: bool = GateConstants.DEFAULT_SIDECHAIN_ENABLED,
        hpf_hz: float = GateConstants.DEFAULT_SIDECHAIN_HPF_HZ,
        lpf_hz: float = GateConstants.DEFAULT_SIDECHAIN_LPF_HZ,
    ) -> None:
        """Initialize sidechain bandpass SOS cascade and design initial filters."""
        try:
            super().__init__()
            if not self.m_configure(
                sample_rate=sample_rate,
                enabled=enabled,
                hpf_hz=hpf_hz,
                lpf_hz=lpf_hz,
            ):
                raise RuntimeError("Failed designing gate sidechain filters")
        except Exception as exc:
            raise RuntimeError(f"Failed initializing GateSidechainFilter: {exc}") from exc
        finally:
            pass

    def m_configure(
        self,
        sample_rate: int,
        enabled: bool,
        hpf_hz: float,
        lpf_hz: float,
    ) -> bool:
        """Design float64 Butterworth SOS cascade for vocal sidechain detection."""
        try:
            sr = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
            nyq = float(sr) * DspConstants.HALF
            hp = max(
                GateConstants.MIN_SIDECHAIN_HPF_HZ,
                min(
                    min(
                        GateConstants.MAX_SIDECHAIN_HPF_HZ,
                        nyq * GateConstants.SIDECHAIN_NYQ_HPF_CAP,
                    ),
                    float(hpf_hz),
                ),
            )
            lp_min = max(
                GateConstants.MIN_SIDECHAIN_LPF_HZ, hp + GateConstants.SIDECHAIN_MIN_BAND_GAP_HZ
            )
            lp = max(
                lp_min,
                min(
                    min(
                        GateConstants.MAX_SIDECHAIN_LPF_HZ,
                        nyq * GateConstants.SIDECHAIN_NYQ_LPF_CAP,
                    ),
                    float(lpf_hz),
                ),
            )
            sos_hp = BiquadDesigner.s_ButterSos(
                FilterKind.HIGHPASS, GateConstants.SIDECHAIN_HPF_ORDER, hp / nyq
            )
            sos_lp = BiquadDesigner.s_ButterSos(
                FilterKind.LOWPASS, GateConstants.SIDECHAIN_LPF_ORDER, lp / nyq
            )
            sections = np.vstack([sos_hp, sos_lp])
            return self.m_set_sections(sections) and self.m_set_active(enabled)
        except Exception:
            return False
        finally:
            pass
