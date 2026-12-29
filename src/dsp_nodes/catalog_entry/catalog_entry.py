"""Single workstation node catalog entry binding NodeMeta, class and parameter rules."""

from src.dsp_core import AudioNode, INodeParameterRules, NodeMeta


class CatalogEntry:
    """One catalog row: metadata, the AudioNode class behind it and its parameter rules."""

    def __init__(
        self,
        meta: NodeMeta,
        node_class: type[AudioNode],
        rules: INodeParameterRules | None = None,
    ) -> None:
        """Bind metadata, concrete node class and, when the node has some, parameter rules."""
        try:
            if meta is None:
                raise ValueError("CatalogEntry requires valid NodeMeta")
            self.m_meta: NodeMeta = meta
            self.m_node_class: type[AudioNode] = node_class
            self.m_rules: INodeParameterRules | None = rules
        except Exception as exc:
            raise ValueError(f"Invalid CatalogEntry arguments: {exc}") from exc
        finally:
            pass

