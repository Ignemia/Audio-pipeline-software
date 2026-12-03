"""Generic factory wrapping a node class."""

from src.dsp_core import AudioNode, INodeFactory, NodeMeta


class ClassNodeFactory(INodeFactory):
    """Builds nodes of one class, passing id, display name, status, and sample rate from metadata.
    """

    def __init__(self, node_class: type[AudioNode]) -> None:
        self._node_class: type[AudioNode] = node_class

    def create(self, meta: NodeMeta, sample_rate: int) -> AudioNode:
        """Instantiate the wrapped class from metadata."""
        return self._node_class(
            node_id=meta.node_id,
            name=meta.display_name,
            sample_rate=sample_rate,
            implementation_status=meta.implementation_status,
        )
