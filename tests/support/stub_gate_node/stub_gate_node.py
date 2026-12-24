"""Speech gate stand-in: opens and closes on command, without a detector or a delay."""

import numpy as np

from src.dsp_core import AudioNode, IGateStateSource


class StubGateNode(AudioNode, IGateStateSource):
    """Silences the block while m_open is False."""

    def __init__(self, node_id: str = "stub_gate") -> None:
        """Start open."""
        try:
            super().__init__(node_id=node_id, name="Stub Gate")
            self.m_open: bool = True
        except Exception:
            raise
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Pass or silence the block."""
        try:
            return audio_buffer if self.m_open else np.zeros_like(audio_buffer)
        except Exception:
            raise
        finally:
            pass

    def m_is_output_silent(self) -> bool:
        """Return True while closed and switched on."""
        try:
            return self.m_enabled and not self.m_open
        except Exception:
            raise
        finally:
            pass
