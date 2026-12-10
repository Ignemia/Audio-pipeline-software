"""Concrete test AudioNode whose processing always raises (exercises the circuit breaker)."""

import numpy as np

from src.dsp_core import AudioNode


class RaisingNode(AudioNode):
    """Raises RuntimeError('node exploded') from m_process_core on every block."""

    MESSAGE: str = "node exploded"

    def __init__(self, node_id: str = "gate", name: str = "Raising Node") -> None:
        """Initialize the node."""
        try:
            super().__init__(node_id=node_id, name=name)
        except Exception:
            raise
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Always fail."""
        try:
            _ = audio_buffer
            raise RuntimeError(self.MESSAGE)
        except RuntimeError:
            raise
        finally:
            pass
