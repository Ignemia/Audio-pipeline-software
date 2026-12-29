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
    m_is_master_heard: bool = True  # False without audition nodes: the untouched microphone

    def m_get_monitor_delay_samples(self) -> int:
        """Audio thread: return how far the monitor sound is behind the raw input."""
        try:
            heard = self.m_executed_nodes if self.m_is_master_heard else self.m_audition_nodes
            return ChainDelay.s_GetSamples(heard)
        except Exception:
            return 0
        finally:
            pass
