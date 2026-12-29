"""Vocal-band Butterworth bandpass filter for Noise Gate detection path."""

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math import (
    BiquadDesigner,
    DspConstants,
    DspUnitConverter,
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
            self.__m_designed_edges: tuple[float, float] | None = None  # of half the sample rate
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

    @staticmethod
    def c_Edges(sample_rate: int, hpf_hz: float, lpf_hz: float) -> tuple[float, float]:
        """Return both corners inside their limits, relative to half the sample rate."""
        try:
            rate_hz = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
            nyq = float(rate_hz) * DspConstants.HALF
            hpf_ceiling = min(
                GateConstants.MAX_SIDECHAIN_HPF_HZ, nyq * GateConstants.SIDECHAIN_NYQ_HPF_CAP
            )
            highpass_edge_hz = DspUnitConverter.s_Clamp(
                float(hpf_hz), GateConstants.MIN_SIDECHAIN_HPF_HZ, hpf_ceiling
            )
            lowpass_min_hz = max(
                GateConstants.MIN_SIDECHAIN_LPF_HZ,
                highpass_edge_hz + GateConstants.SIDECHAIN_MIN_BAND_GAP_HZ,
            )
            lpf_ceiling = min(
                GateConstants.MAX_SIDECHAIN_LPF_HZ, nyq * GateConstants.SIDECHAIN_NYQ_LPF_CAP
            )
            lowpass_edge_hz = DspUnitConverter.s_Clamp(float(lpf_hz), lowpass_min_hz, lpf_ceiling)
            return highpass_edge_hz / nyq, lowpass_edge_hz / nyq
        except Exception as exc:
            raise RuntimeError(f"Gate side-chain corners are unknown: {exc}") from exc
        finally:
            pass

    @staticmethod
    def c_Design(edges: tuple[float, float]) -> np.ndarray:
        """Return the sections of both filters; BiquadDesigner keeps them for the next call."""
        try:
            sos_hp = BiquadDesigner.s_ButterSos(
                FilterKind.HIGHPASS, GateConstants.SIDECHAIN_HPF_ORDER, edges[0]
            )
            sos_lp = BiquadDesigner.s_ButterSos(
                FilterKind.LOWPASS, GateConstants.SIDECHAIN_LPF_ORDER, edges[1]
            )
            return np.vstack([sos_hp, sos_lp])
        except Exception as exc:
            raise RuntimeError(f"Gate side-chain design failed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Prepare(sample_rate: int, hpf_hz: float, lpf_hz: float) -> bool:
        """Off the DSP thread: design what m_configure will ask for with the same values."""
        try:
            edges = GateSidechainFilter.c_Edges(sample_rate, hpf_hz, lpf_hz)
            return GateSidechainFilter.c_Design(edges).shape[0] > 0
        except Exception:
            return False
        finally:
            pass

    def m_configure(
        self,
        sample_rate: int,
        enabled: bool,
        hpf_hz: float,
        lpf_hz: float,
    ) -> bool:
        """Take over the vocal band; design its two filters only when an edge moved."""
        try:
            edges = GateSidechainFilter.c_Edges(sample_rate, hpf_hz, lpf_hz)
            if edges != self.__m_designed_edges:
                if not self.m_set_sections(GateSidechainFilter.c_Design(edges)):
                    return False
                self.__m_designed_edges = edges
            return self.m_set_active(enabled)
        except Exception:
            return False
        finally:
            pass
