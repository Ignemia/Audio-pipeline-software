"""Pipeline block output."""


import numpy as np

from src.dsp_core import (
    AudioNode,
)


class PipelineBlockOutput:
    """Immutable dual-target DSP output produced for every processed audio block."""

    def __init__(
        self,
        master_buffer: np.ndarray,
        monitor_buffer: np.ndarray,
        audition_label: str,
        executed_nodes: tuple[AudioNode, ...],
        audition_nodes: tuple[AudioNode, ...] = (),
    ) -> None:
        self._master_buffer: np.ndarray = master_buffer
        self._monitor_buffer: np.ndarray = monitor_buffer
        self._audition_label: str = audition_label
        self._executed_nodes: tuple[AudioNode, ...] = executed_nodes
        self._audition_nodes: tuple[AudioNode, ...] = audition_nodes

    def get_master_buffer(self) -> np.ndarray:
        """Return full DAG processed master audio buffer."""
        return self._master_buffer

    def get_monitor_buffer(self) -> np.ndarray:
        """Return auditioned monitor buffer (crossfaded when switching selection)."""
        return self._monitor_buffer

    def get_audition_label(self) -> str:
        """Return display label of active audition target."""
        return self._audition_label

    def get_executed_nodes(self) -> tuple[AudioNode, ...]:
        """Return tuple of nodes executed during the master chain."""
        return self._executed_nodes

    def get_audition_nodes(self) -> tuple[AudioNode, ...]:
        """Return tuple of isolated shadow nodes executed for Solo/Multi audition."""
        return self._audition_nodes
