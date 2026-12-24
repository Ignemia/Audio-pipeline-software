"""Numbers of the live spectrum."""


class SpectrumConstants:
    """Numbers of the live spectrum (DSP_SPECIFICATION section 9)."""

    EQ_NODE_ID: str = "eq"
    RING_CAPACITY: int = 65536
    FALL_DB_PER_S: float = 35.0
    STALE_AFTER_S: float = 0.25
    STALE_AFTER_BLOCKS: float = 2.0
