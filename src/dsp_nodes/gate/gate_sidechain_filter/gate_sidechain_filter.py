"""Vocal-band Butterworth bandpass filter for Noise Gate detection path."""

import numpy as np

from src.dsp_core import DspBaseConstants
from src.dsp_math import (
    BiquadDesigner,
    BiquadSosCascade,
    DspConstants,
    FilterKind,
)
from src.dsp_nodes.gate.gate_constants import GateConstants


class GateSidechainFilter:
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
            self.m_sample_rate: int = sample_rate
            self.m_enabled: bool = enabled
            self.__m_hpf_hz: float = float(hpf_hz)
            self.__m_lpf_hz: float = float(lpf_hz)
            self.__m_cascade: BiquadSosCascade = BiquadSosCascade()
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
            self.m_sample_rate = sr
            self.m_enabled = enabled
            self.__m_hpf_hz = hp
            self.__m_lpf_hz = lp

            sos_hp = BiquadDesigner.s_ButterSos(
                FilterKind.HIGHPASS, GateConstants.SIDECHAIN_HPF_ORDER, hp / nyq
            )
            sos_lp = BiquadDesigner.s_ButterSos(
                FilterKind.LOWPASS, GateConstants.SIDECHAIN_LPF_ORDER, lp / nyq
            )
            combined = np.vstack([sos_hp, sos_lp])
            return self.__m_cascade.m_set_sos(combined)
        except Exception:
            return False
        finally:
            pass

    def m_is_enabled(self) -> bool:
        """Return True when vocal-band sidechain filtering is active."""
        try:
            return self.m_enabled
        except Exception:
            return False
        finally:
            pass

    def m_get_hpf_hz(self) -> float:
        """Return configured sidechain high-pass corner frequency in Hz."""
        try:
            return self.__m_hpf_hz
        except Exception:
            return GateConstants.DEFAULT_SIDECHAIN_HPF_HZ
        finally:
            pass

    def m_get_lpf_hz(self) -> float:
        """Return configured sidechain low-pass corner frequency in Hz."""
        try:
            return self.__m_lpf_hz
        except Exception:
            return GateConstants.DEFAULT_SIDECHAIN_LPF_HZ
        finally:
            pass

    def m_reset(self) -> bool:
        """Zero out internal DF2T biquad delay registers cleanly."""
        try:
            return self.__m_cascade.m_reset()
        except Exception:
            return False
        finally:
            pass

    def m_process_into(self, src: np.ndarray, dst: np.ndarray, count: int) -> int:
        """Filter src[:count] into dst[:count] for detection (or pass raw when disabled)."""
        try:
            if count <= 0:
                return 0
            if not self.m_enabled:
                np.copyto(dst[:count], src[:count], casting="unsafe")
                return count
            return self.__m_cascade.m_process_into(src[:count], dst[:count])
        except Exception as exc:
            raise RuntimeError(f"GateSidechainFilter processing failed: {exc}") from exc
        finally:
            pass

