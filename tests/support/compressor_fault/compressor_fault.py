"""Switchable failure injector targeting CompressorNode.m_process_core."""

import numpy as np
import pytest

from src.dsp_nodes.compressor import CompressorNode
from tests.support.dsp_health_api_constants import DspHealthApiConstants


class CompressorFault:
    """Switchable failure injected into CompressorNode.m_process_core."""

    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Install monkeypatch wrapper raising ValueError while ``m_broken`` is True."""
        try:
            self.m_broken: bool = True
            original = CompressorNode.m_process_core
            fault = self

            def wrapper(node: CompressorNode, audio_buffer: np.ndarray) -> np.ndarray:
                """Raise simulated exception while fault toggle is armed."""
                try:
                    if fault.m_broken:
                        raise ValueError(DspHealthApiConstants.BOOM)
                    return original(node, audio_buffer)
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(CompressorNode, "m_process_core", wrapper)
        except Exception:
            raise
        finally:
            pass
