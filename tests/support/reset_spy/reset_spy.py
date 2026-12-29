"""Counts AudioNode.m_reset() calls so rejected batches prove non-destructive."""

from typing import Any

import pytest

from src.dsp_core import NodeIds
from src.dsp_nodes.compressor import CompressorNode
from src.dsp_nodes.limiter import PeakLimiterNode


class ResetSpy:
    """Counts AudioNode.m_reset() calls so a rejected batch can be proven non-destructive."""

    def __init__(self) -> None:
        """Initialize comp and limiter reset counters."""
        try:
            self.m_calls: dict[str, int] = {NodeIds.COMP: 0, NodeIds.LIMITER: 0}
        except Exception:
            raise
        finally:
            pass

    def m_install(self, monkeypatch: pytest.MonkeyPatch) -> bool:
        """Wrap CompressorNode.m_reset and PeakLimiterNode.m_reset with call counters."""
        try:
            owners = ((NodeIds.COMP, CompressorNode), (NodeIds.LIMITER, PeakLimiterNode))
            for node_id, owner in owners:
                monkeypatch.setattr(owner, "m_reset", self.__m_wrapper(owner.m_reset, node_id))
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_wrapper(self, original: Any, node_id: str) -> Any:
        """Build one counting replacement for a node's m_reset method."""
        try:
            spy = self

            def counting_reset(instance: Any) -> bool:
                """Increment node reset count before delegating."""
                try:
                    spy.m_calls[node_id] += 1
                    return bool(original(instance))
                except Exception:
                    raise
                finally:
                    pass

            return counting_reset
        except Exception:
            raise
        finally:
            pass
