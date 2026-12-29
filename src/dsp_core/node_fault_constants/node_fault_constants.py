"""Single home for node fault-containment thresholds and report keys."""


class NodeFaultConstants:
    """Circuit-breaker limit, bounded error text size, and serialized report keys."""

    CONSECUTIVE_FAILURE_LIMIT: int = 8
    MAX_ERROR_TEXT_CHARS: int = 200
    NO_ERROR_TEXT: str = ""
    MSG_FORMATTING_FAILED: str = "Exception: formatting failed"
    NEVER_NS: int = 0
    KEY_NODE_ID: str = "node_id"
    KEY_BYPASSED: str = "bypassed"
    KEY_CONSECUTIVE: str = "consecutive_failures"
    KEY_TOTAL: str = "total_failures"
    KEY_LAST_ERROR: str = "last_error"
    KEY_ACTIVE: str = "active"
