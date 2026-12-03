"""Single home for node fault-containment thresholds and report keys."""


class NodeFaultConstants:
    """Circuit-breaker limit, bounded error text size, and serialized report keys.

    CONSECUTIVE_FAILURE_LIMIT follows the simple consecutive-failure breaker (Fowler, "Circuit
    Breaker"; Nygard, "Release It!"): a few misses in a row is a persistent fault, not a glitch.
    Eight blocks is about 21 ms at 128 samples / 48 kHz, short enough to stop repeated
    exception handling quickly but longer than any transient race.
    """

    CONSECUTIVE_FAILURE_LIMIT: int = 8
    MAX_ERROR_TEXT_CHARS: int = 200
    NO_ERROR_TEXT: str = ""
    NEVER_NS: int = 0
    KEY_NODE_ID: str = "node_id"
    KEY_BYPASSED: str = "bypassed"
    KEY_CONSECUTIVE: str = "consecutive_failures"
    KEY_TOTAL: str = "total_failures"
    KEY_LAST_ERROR: str = "last_error"
