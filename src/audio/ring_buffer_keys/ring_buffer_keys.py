"""Canonical dictionary keys for ring buffer metrics serialization."""


class RingBufferKeys:
    """Canonical dictionary keys for ring buffer metrics serialization."""

    CAPACITY: str = "capacity"
    UNREAD_SAMPLES: str = "unread_samples"
    FILL_RATIO: str = "fill_ratio"
    OVERRUN_COUNT: str = "overrun_count"
    UNDERRUN_COUNT: str = "underrun_count"
