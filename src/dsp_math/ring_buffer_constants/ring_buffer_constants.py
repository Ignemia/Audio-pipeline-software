"""Power-of-two capacity limits and sentinel values for SPSC ring buffers."""


class RingBufferConstants:
    """Values the SPSC ring buffer is sized and checked with."""

    DEFAULT_CAPACITY: int = 4096
    MIN_CAPACITY: int = 256
    MAX_CAPACITY: int = 65536
    BLOCK_MULTIPLIER: int = 4  # a ring between two threads holds at least this many blocks
    FILL_RATIO_DECIMALS: int = 4
