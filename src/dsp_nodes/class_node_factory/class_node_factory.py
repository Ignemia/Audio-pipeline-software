"""INodeFactory implementation instantiating AudioNode subclasses dynamically."""

from src.dsp_core import AudioNode, INodeFactory, NodeMeta


class ClassNodeFactory(INodeFactory):
    """Instantiates an AudioNode subclass from its NodeMeta constructor contract."""

    def __init__(self, node_class: type[AudioNode]) -> None:
        """Bind concrete AudioNode subclass to instantiate on demand."""
        try:
            if not isinstance(node_class, type):
                raise TypeError("node_class must be an AudioNode subclass")
            self.__m_node_class: type[AudioNode] = node_class
        except Exception as exc:
            raise TypeError(f"Invalid ClassNodeFactory node_class: {exc}") from exc
        finally:
            pass

    def m_create(self, meta: NodeMeta, sample_rate: int) -> AudioNode:
        """Construct concrete AudioNode bound to metadata and sample rate."""
        try:
            if meta is None:
                raise ValueError("NodeMeta is required to instantiate a node")
            return self.__m_node_class(
                node_id=meta.m_node_id,
                name=meta.m_display_name,
                sample_rate=sample_rate,
                implementation_status=meta.m_implementation_status,
            )
        except Exception as exc:
            node_id = getattr(meta, "m_node_id", "<unknown>")
            raise RuntimeError(f"Failed creating node {node_id}: {exc}") from exc
        finally:
            pass

