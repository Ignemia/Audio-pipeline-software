"""Test node emitting NaN samples to exercise non-finite guards."""

import numpy as np

from src.dsp_core import AudioNode, DspBaseConstants, NodeImplementationStatus


class NanNode(AudioNode):
    """Test node that emits NaN to exercise the renderer's non-finite guard."""

    def __init__(
        self,
        node_id: str = "nan",
        name: str = "nan",
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
    ) -> None:
        """Initialize NanNode fixture."""
        try:
            super().__init__(
                node_id=node_id,
                name=name,
                sample_rate=sample_rate,
                implementation_status=implementation_status,
            )
        except Exception:
            raise
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Return array of NaNs matching audio_buffer shape."""
        try:
            return np.full_like(audio_buffer, np.nan)
        except Exception:
            raise
        finally:
            pass
