"""Test node that delays its input by a settable, reported number of samples."""

import numpy as np

from src.dsp_core import AudioNode, ILatencyReportingNode
from src.dsp_math import CircularDelayLine


class DelayProbeNode(AudioNode, ILatencyReportingNode):
    """Pure delay of m_delay samples."""

    MAX_DELAY: int = 4800

    def __init__(self, node_id: str, delay: int) -> None:
        """Build the delay line."""
        try:
            super().__init__(node_id=node_id, name="Delay Probe")
            self.m_delay: int = delay
            self.m_line: CircularDelayLine = CircularDelayLine(self.MAX_DELAY)
        except Exception:
            raise
        finally:
            pass

    def m_get_latency_samples(self) -> int:
        """Return the current delay."""
        try:
            return self.m_delay
        except Exception:
            raise
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Return the delayed input."""
        try:
            delayed = np.zeros_like(audio_buffer)
            self.m_line.m_write_and_read(audio_buffer, delayed, self.m_delay)
            return delayed
        except Exception:
            raise
        finally:
            pass
