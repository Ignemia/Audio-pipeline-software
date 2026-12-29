"""Default audio settings, their limits and shared signal levels and ids."""


class DspBaseConstants:
    """Default audio settings, their limits and the signal levels and ids all layers share."""

    DEFAULT_SAMPLE_RATE: int = 48000
    MIN_SAMPLE_RATE: int = 8000
    MAX_SAMPLE_RATE: int = 192000
    DEFAULT_BUFFER_SIZE: int = 128
    MAX_BLOCK_SAMPLES: int = 8192  # largest block Settings offers; work buffers start here
    TAP_RAW_ID: str = "raw"
    DEFAULT_SPEAKER_ID: str = "default"  # loopback id: follow the Windows default speaker
    LATE_PERCENTILE: float = 99.0  # "p99": the slowest one percent of compute times
    BYTES_PER_MB: int = 1024 * 1024
    SILENCE_DBFS: float = -120.0
    REFERENCE_SIGNAL_PEAK: float = 1e-4  # a far-end block with a higher peak carries a signal
