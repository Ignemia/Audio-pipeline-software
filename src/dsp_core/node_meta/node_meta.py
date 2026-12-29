"""Static facts about a node kind."""

from src.dsp_core.enums import NodeImplementationStatus


class NodeMeta:
    """Registry metadata: identity, display name, maturity, and default chain position."""

    def __init__(
        self,
        node_id: str,
        display_name: str,
        implementation_status: NodeImplementationStatus,
        default_order: int | None = None,
    ) -> None:
        """Initialize immutable node metadata fields."""
        try:
            self.m_node_id: str = node_id
            self.m_display_name: str = display_name
            self.m_implementation_status: NodeImplementationStatus = implementation_status
            self.m_default_order: int | None = default_order
        except Exception as exc:
            raise ValueError("Failed to initialize NodeMeta") from exc
        finally:
            pass
