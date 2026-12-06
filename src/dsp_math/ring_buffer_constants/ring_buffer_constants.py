"""Power-of-two capacity limits and sentinel values for SPSC ring buffers."""


class RingBufferConstants:
    """Power-of-two capacity limits and sentinel values for SPSC ring buffers."""

    DEFAULT_CAPACITY: int = 4096
    MIN_CAPACITY: int = 256
    MAX_CAPACITY: int = 65536
    ZERO_FLOAT: float = 0.0
    FILL_RATIO_DECIMALS: int = 4
