"""Passthrough node that records command overlap, gating, and injected failures."""

import threading

import numpy as np

from src.dsp_nodes.passthrough import PassthroughAudioNode
from tests.support.engine_command_test_constants import EngineCommandTestConstants


class ProbeNode(PassthroughAudioNode):
    """Passthrough node that records overlap with commands and can be told to fail."""

    def __init__(self) -> None:
        """Initialize probe node synchronization events and failure counters."""
        try:
            super().__init__(
                node_id=EngineCommandTestConstants.PROBE_ID,
                name=EngineCommandTestConstants.PROBE_NAME,
            )
            self.m_inside: bool = False
            self.m_fail_remaining: int = 0
            self.m_processed: int = 0
            self.m_gate: threading.Event | None = None
            self.m_entered: threading.Event = threading.Event()
        except Exception:
            raise
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Signal entry, optionally block on gate, inject error, or forward audio."""
        self.m_inside = True
        try:
            if self.m_gate is not None:
                self.m_entered.set()
                self.m_gate.wait(EngineCommandTestConstants.GATE_WAIT_S)
            if self.m_fail_remaining > 0:
                self.m_fail_remaining -= 1
                raise RuntimeError(EngineCommandTestConstants.ERROR_MESSAGE)
            self.m_processed += 1
            return super().m_process_core(audio_buffer)
        except Exception:
            raise
        finally:
            self.m_inside = False
