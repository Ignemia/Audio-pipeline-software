"""Messages for registry operations."""


class NodeRegistryConstants:
    """Authoritative status and error messages for NodeRegistry."""

    MSG_REGISTERED: str = "Node registered"
    MSG_DUPLICATE: str = "Node id already registered"
    MSG_UNKNOWN: str = "Unknown node id"
    MSG_CREATE_FAILED: str = "Node factory failed"
