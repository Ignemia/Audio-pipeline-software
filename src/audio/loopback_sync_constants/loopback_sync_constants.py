"""Buffer sizes and clock control limits of the loopback reference."""

from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants


class LoopbackSyncConstants:
    """Buffer sizes and clock control limits between the speaker capture and the DSP worker."""

    QPC_REANCHOR_DRIFT_S: float = 0.050
    SRC_SCRATCH_INIT_CAPACITY: int = 2048
    RING_CAPACITY: int = 65536
    # A stall as long as Windows keeps the sound for is caught up; the margin is the level queued
    # before it and the packets that arrive meanwhile.
    BACKLOG_MARGIN_S: float = 0.025
    BACKLOG_KEPT_S: float = (
        WasapiLoopbackConstants.BUFFER_DURATION_HNS / WasapiLoopbackConstants.HNS_PER_SEC
        + BACKLOG_MARGIN_S
    )
    MIN_BLOCK_SIZE: int = 32
