"""Master and monitor audio produced for one block."""

from dataclasses import dataclass

import numpy as np

from src.dsp_core import AudioNode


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
