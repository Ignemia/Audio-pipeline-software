"""Accepted parameter values of one noise gate, and what follows from them."""

from dataclasses import dataclass

from src.dsp_core import NodeConfigMode
from src.dsp_math import DspUnitConverter
from src.dsp_nodes.gate.enums import GateDetectMode
from src.dsp_nodes.gate.gate_constants import GateConstants


@dataclass(frozen=True)
class GateSettings:
    """One consistent set of gate values; a change makes a new set."""

    m_thresh_db: float = GateConstants.DEFAULT_THRESH_DB
    m_close_thresh_db: float = GateConstants.DEFAULT_CLOSE_THRESH_DB
    m_attack_ms: float = GateConstants.DEFAULT_ATTACK_MS
    m_hold_ms: float = GateConstants.DEFAULT_HOLD_MS
    m_release_ms: float = GateConstants.DEFAULT_RELEASE_MS
    m_floor_db: float = GateConstants.DEFAULT_FLOOR_DB
    m_detect_mode: GateDetectMode = GateConstants.DEFAULT_DETECT_MODE
    m_sidechain_enabled: bool = GateConstants.DEFAULT_SIDECHAIN_ENABLED
    m_sidechain_hpf_hz: float = GateConstants.DEFAULT_SIDECHAIN_HPF_HZ
    m_sidechain_lpf_hz: float = GateConstants.DEFAULT_SIDECHAIN_LPF_HZ
    m_rms_window_ms: float = GateConstants.DEFAULT_RMS_WINDOW_MS
    m_auto_floor_margin: bool = GateConstants.DEFAULT_AUTO_FLOOR_MARGIN
    m_lookahead_ms: float = GateConstants.DEFAULT_LOOKAHEAD_MS

    def m_active_detect_mode(self, config_mode: NodeConfigMode) -> GateDetectMode:
        """Return RMS in Basic mode, the chosen detector in Advanced mode."""
        try:
            return (
                GateDetectMode.RMS if config_mode == NodeConfigMode.BASIC else self.m_detect_mode
            )
        except Exception:
            return GateDetectMode.RMS
        finally:
            pass

    def m_get_effective_close_thresh_db(self) -> float:
        """Return the close threshold, at most the open threshold."""
        try:
            return min(self.m_thresh_db, self.m_close_thresh_db)
        except Exception:
            return self.m_close_thresh_db
        finally:
            pass

    def m_get_effective_hold_ms(self) -> float:
        """Return hold + lookahead so the delayed tail is not released early."""
        try:
            return self.m_hold_ms + self.m_lookahead_ms
        except Exception:
            return self.m_hold_ms
        finally:
            pass

    def m_get_lookahead_samples(self, sample_rate: int) -> int:
        """Return the lookahead in samples (0 disables the delay line)."""
        try:
            return DspUnitConverter.s_MsToSamples(self.m_lookahead_ms, sample_rate)
        except Exception:
            return 0
        finally:
            pass
