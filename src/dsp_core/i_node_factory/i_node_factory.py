"""Abstract factory building one node instance from its metadata."""

from abc import ABC, abstractmethod

from src.dsp_core.audio_node import AudioNode
from src.dsp_core.node_meta import NodeMeta


class INodeFactory(ABC):
    """Creates AudioNode instances for one registered node kind."""

    @abstractmethod
    def m_create(self, meta: NodeMeta, sample_rate: int) -> AudioNode:
        """Build a fresh node from metadata at the given sample rate."""
        ...
