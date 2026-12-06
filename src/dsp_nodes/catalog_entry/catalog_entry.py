"""Single workstation node catalog entry binding NodeMeta and class."""

from src.dsp_core import AudioNode, NodeMeta


class CatalogEntry:
    """One catalog row: metadata plus the AudioNode class implementing it."""

    def __init__(self, meta: NodeMeta, node_class: type[AudioNode]) -> None:
        """Initialize catalog row metadata and concrete node class."""
        try:
            if meta is None:
                raise ValueError("CatalogEntry requires valid NodeMeta")
            self.m_meta: NodeMeta = meta
            self.m_node_class: type[AudioNode] = node_class
        except Exception as exc:
            raise ValueError(f"Invalid CatalogEntry arguments: {exc}") from exc
        finally:
            pass

