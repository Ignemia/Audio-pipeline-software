"""Default audio settings and conversion factors."""

from typing import ClassVar

from src.dsp_core.node_ids import NodeIds


class DspBaseConstants:
    """Centralized repository of default DSP audio settings and conversion factors."""

    DEFAULT_SAMPLE_RATE: int = 48000
    MIN_SAMPLE_RATE: int = 8000
    MAX_SAMPLE_RATE: int = 192000
    DEFAULT_BUFFER_SIZE: int = 128
    MAX_BLOCK_SAMPLES: int = 8192  # largest block Settings offers; work buffers start here
    TAP_RAW_ID: str = "raw"
    # Settings that no longer exist, by node; older settings files still hold them.
    REMOVED_PARAMS: ClassVar[dict[str, frozenset[str]]] = {
        NodeIds.SPEECH_GATE: frozenset({"singingOpensGate"}),
    }
    INPUT_NODE_NAME: str = "Mic Input"  # title of the input node and of its preview
    DEFAULT_SPEAKER_ID: str = "default"  # loopback id: follow the Windows default speaker
    LATE_PERCENTILE: float = 99.0  # "p99": the slowest one percent of compute times
    NS_PER_US: int = 1_000  # time units: int, so integer division of clock readings stays exact
    NS_PER_MS: int = 1_000_000
    NS_PER_SEC: int = 1_000_000_000
    US_PER_MS: int = 1_000
    US_PER_SEC: int = 1_000_000
    MS_PER_SEC: int = 1_000
    SILENCE_DBFS: float = -120.0
    REFERENCE_SIGNAL_PEAK: float = 1e-4  # a far-end block with a higher peak carries a signal
    PROBABILITY_DECIMALS: int = 4  # speech probability
    TELEMETRY_DECIMALS: int = 2  # node card values: levels in dB, ratios
    TELEMETRY_OFFSET_DECIMALS: int = 6  # DC offset estimate, in full-scale units
