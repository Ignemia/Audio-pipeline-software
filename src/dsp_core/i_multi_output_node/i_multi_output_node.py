"""Capability: nodes with extra audio outputs besides their main one."""

from abc import ABC, abstractmethod

import numpy as np

from src.dsp_core.enums import OutputPortRole


class IMultiOutputNode(ABC):
    """A node offering optional output ports; m_process still returns the main output."""

    @abstractmethod
    def m_get_extra_output_ports(self) -> tuple[OutputPortRole, ...]:
        """Return the optional ports this node offers (never MAIN)."""
        ...

    @abstractmethod
    def m_set_active_ports(self, ports: frozenset[OutputPortRole]) -> bool:
        """Tell the node which optional ports have a cable; the others need not be computed."""
        ...

    @abstractmethod
    def m_get_port_buffer(self, port: OutputPortRole, count: int) -> np.ndarray:
        """Return the port's count samples of the block m_process handled last."""
        ...
