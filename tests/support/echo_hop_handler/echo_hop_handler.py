"""Fake child handler: returns the input doubled, optionally slowly."""

import time

import numpy as np

from src.dsp_inference import IHopHandler


class EchoHopHandler(IHopHandler):
    """A hop whose first sample is negative, and a reset, take delay_s."""

    def __init__(self, delay_s: float = 0.0) -> None:
        """Store the slow path duration."""
        try:
            self.m_delay_s: float = delay_s
        except Exception:
            raise
        finally:
            pass

    def m_handle(self, hop_in: np.ndarray, hop_out: np.ndarray) -> bool:
        """Double the hop."""
        try:
            if hop_in[0] < 0.0:
                time.sleep(self.m_delay_s)
            hop_out[:] = hop_in * 2.0
            return True
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """As slow as a model that prepares a fresh stream."""
        try:
            time.sleep(self.m_delay_s)
            return True
        except Exception:
            return False
        finally:
            pass
