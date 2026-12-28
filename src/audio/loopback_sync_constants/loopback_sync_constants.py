"""Buffer sizes and clock control limits of the loopback reference."""


class LoopbackSyncConstants:
    """Buffer sizes and clock control limits between the speaker capture and the DSP worker."""

    QPC_REANCHOR_DRIFT_S: float = 0.050
    SRC_SCRATCH_INIT_CAPACITY: int = 2048
    RING_CAPACITY: int = 65536
    MIN_BLOCK_SIZE: int = 32
    TARGET_FILL_BLOCKS: int = 2
    MAX_FILL_BLOCKS: int = 4
