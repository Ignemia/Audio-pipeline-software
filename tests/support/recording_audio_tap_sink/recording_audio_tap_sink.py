"""IAudioTapSink test double that records which taps were offered and what they carried."""

import numpy as np

from src.dsp_core import IAudioTapSink


class RecordingAudioTapSink(IAudioTapSink):
    """Armed on demand; stores (tap_id, copy of block) for every offer."""

    def __init__(self, armed: bool = True) -> None:
        """Create the sink with the given armed state."""
        try:
            self.m_armed: bool = armed
            self.m_offers: list[tuple[str, np.ndarray]] = []
        except Exception:
            raise
        finally:
            pass

    def m_is_armed(self) -> bool:
        """Return the armed flag."""
        try:
            return self.m_armed
        except Exception:
            return False
        finally:
            pass

    def m_offer(self, tap_id: str, block: np.ndarray) -> bool:
        """Record a copy of the offered block."""
        try:
            self.m_offers.append((tap_id, block.copy()))
            return True
        except Exception:
            return False
        finally:
            pass
