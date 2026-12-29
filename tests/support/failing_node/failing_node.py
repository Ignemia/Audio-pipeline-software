"""Passthrough node that raises while broken is True for fault containment tests."""

import numpy as np

from src.dsp_nodes.passthrough import PassthroughAudioNode
from tests.support.fault_test_constants import FaultTestConstants


class FailingNode(PassthroughAudioNode):
    """Passthrough node that raises while `broken` is set and counts real executions."""

    def __init__(
        self,
        node_id: str = FaultTestConstants.PROBE_ID,
        message: str = FaultTestConstants.ERROR_TEXT,
    ) -> None:
        """Initialize broken probe node with zero execution count."""
        try:
            super().__init__(node_id=node_id, name=FaultTestConstants.PROBE_NAME)
            self.__m_message: str = message
            self.m_broken: bool = True
            self.m_calls: int = 0
        except Exception:
            raise
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Increment call count and raise if m_broken is True."""
        try:
            self.m_calls += 1
            if self.m_broken:
                raise RuntimeError(self.__m_message)
            return super().m_process_core(audio_buffer)
        except Exception:
            raise
        finally:
            pass
