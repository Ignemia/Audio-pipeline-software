"""Test node that remembers what it was told about the gate before it."""

import numpy as np

from src.dsp_core import AudioNode, IUpstreamGateAware


class GateAwareProbeNode(AudioNode, IUpstreamGateAware):
    """Passes audio on and keeps the last gate report."""

    def __init__(self, node_id: str) -> None:
        """Start as if a silent gate had been reported before."""
        try:
            super().__init__(node_id=node_id, name="Gate Aware Probe")
            self.m_report: tuple[bool, bool, int] = (True, True, 0)
        except Exception:
            raise
        finally:
            pass

    def m_set_upstream_gate(self, is_present: bool, is_silent: bool, delay_samples: int) -> bool:
        """Keep the report."""
        try:
            self.m_report = (is_present, is_silent, delay_samples)
            return True
        except Exception:
            raise
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Return the input."""
        try:
            return audio_buffer
        except Exception:
            raise
        finally:
            pass
