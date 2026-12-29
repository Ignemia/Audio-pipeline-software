"""Master and monitor audio produced for one block."""

from dataclasses import dataclass

import numpy as np

from src.dsp_core import AudioNode
from src.dsp_graph.chain_delay import ChainDelay


@dataclass(frozen=True, eq=False)
class PipelineBlockOutput:
    """Immutable dual-target DSP output produced for every processed audio block.

    The buffers are the pipeline's work buffers: copy what is needed after the next block.
    """

    m_master_buffer: np.ndarray
    m_monitor_buffer: np.ndarray
    m_audition_label: str
    m_executed_nodes: tuple[AudioNode, ...]
    m_audition_nodes: tuple[AudioNode, ...] = ()

    def m_get_monitor_delay_samples(self) -> int:
        """Audio thread: return how far the monitor sound is behind the raw input."""
        try:
            return ChainDelay.s_GetSamples(self.m_audition_nodes or self.m_executed_nodes)
        except Exception:
            return 0
        finally:
            pass
