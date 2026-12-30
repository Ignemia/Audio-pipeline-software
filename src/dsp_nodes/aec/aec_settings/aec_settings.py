"""Accepted parameter values of one echo canceller, and what follows from them."""

from dataclasses import dataclass

from src.dsp_core import NodeConfigMode
from src.dsp_math import DspConstants
from src.dsp_nodes.aec.aec_constants import AecConstants
from src.dsp_nodes.aec.enums import AecDelayMode


@dataclass(frozen=True)
class AecSettings:
    """One consistent set of echo and dereverb values; a change makes a new set."""

    m_cancel_speaker_loop: bool = AecConstants.DEFAULT_CANCEL_SPEAKER_LOOP
    m_ref_device: str = AecConstants.DEFAULT_REF_DEVICE
    m_aec_strength: float = AecConstants.DEFAULT_AEC_STRENGTH
    m_tail_ms: float = AecConstants.DEFAULT_TAIL_MS
    m_delay_mode: AecDelayMode = AecConstants.DEFAULT_DELAY_MODE
    m_manual_delay_ms: float = AecConstants.MIN_DELAY_MS
    m_step_size: float = AecConstants.DEFAULT_STEP_SIZE
    m_dtd_sensitivity: float = AecConstants.DEFAULT_DTD_SENS
    m_res_depth_db: float = AecConstants.DEFAULT_RES_DEPTH_DB
    m_gain_floor_db: float = AecConstants.DEFAULT_GAIN_FLOOR_DB
    m_dereverb_enabled: bool = AecConstants.DEFAULT_DEREVERB_ENABLED
    m_dereverb_strength: float = AecConstants.DEFAULT_DEREVERB_STRENGTH
    m_room_rt60_ms: float = AecConstants.DEFAULT_RT60_MS
    m_early_reflect_ms: float = AecConstants.DEFAULT_EARLY_REFLECT_MS
    m_divergence_guard: bool = AecConstants.DEFAULT_DIVERGENCE_GUARD

    def m_is_aec_effective(self, config_mode: NodeConfigMode) -> bool:
        """Return True when speaker cancellation is enabled; in Basic mode 0 % switches it off."""
        try:
            if not self.m_cancel_speaker_loop:
                return False
            return not (
                config_mode == NodeConfigMode.BASIC and self.m_aec_strength <= DspConstants.ZERO
            )
        except Exception:
            return False
        finally:
            pass

    def m_is_dereverb_effective(self) -> bool:
        """Return True when Room Dereverb is enabled with non-zero strength."""
        try:
            return self.m_dereverb_enabled and self.m_dereverb_strength > DspConstants.ZERO
        except Exception:
            return False
        finally:
            pass
