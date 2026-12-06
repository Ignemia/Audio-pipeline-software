"""Passthrough node counting reset invocations for pipeline tests."""

from typing import Any

from src.dsp_nodes.passthrough import PassthroughAudioNode


class ResetSpyNode(PassthroughAudioNode):
    """Passthrough node counting reset calls."""

    def __init__(self, node_id: str, name: str, **kwargs: Any) -> None:
        """Initialize passthrough spy node with reset counter at zero."""
        try:
            super().__init__(node_id=node_id, name=name, **kwargs)
            self.m_reset_calls: int = 0
        except Exception:
            raise
        finally:
            pass

    def m_reset(self) -> bool:
        """Increment reset counter and delegate to parent m_reset."""
        try:
            self.m_reset_calls += 1
            return super().m_reset()
        except Exception:
            return False
        finally:
            pass
