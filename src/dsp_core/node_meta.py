"""Static facts about a node kind."""

from src.dsp_core.node_implementation_status import NodeImplementationStatus


class NodeMeta:
    """Registry metadata: identity, display name, maturity, default chain position, and parameter
    keys.
    """

    def __init__(
        self,
        node_id: str,
        display_name: str,
        implementation_status: NodeImplementationStatus,
        default_order: int | None = None,
        optional: bool = False,
        param_keys: type | None = None,
    ) -> None:
        self.node_id: str = node_id
        self.display_name: str = display_name
        self.implementation_status: NodeImplementationStatus = implementation_status
        self.default_order: int | None = default_order
        self.optional: bool = optional
        self.param_keys: type | None = param_keys
