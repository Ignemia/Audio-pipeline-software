"""A node that only delays, and says so."""

import numpy as np

from src.dsp_core import AudioNode, ILatencyReportingNode


class StubDelayNode(AudioNode, ILatencyReportingNode):
    """Output = input, delay samples later."""

    def __init__(self, delay: int, node_id: str = "stub_delay") -> None:
        """Start with silence in the line."""
        try:
            super().__init__(node_id=node_id, name="Stub Delay")
            self.m_line: np.ndarray = np.zeros(delay, np.float32)
        except Exception:
            raise
        finally:
            pass

    def m_get_latency_samples(self) -> int:
        """Return the delay."""
        try:
            return int(self.m_line.shape[0])
        except Exception:
            raise
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Shift the block through the line."""
        try:
            joined = np.concatenate((self.m_line, audio_buffer))
            self.m_line = joined[audio_buffer.shape[0] :]
            return joined[: audio_buffer.shape[0]]
        except Exception:
            raise
        finally:
            pass
