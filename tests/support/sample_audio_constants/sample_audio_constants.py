"""Sample location and geometry constants for test fixtures."""

from pathlib import Path


class SampleAudioConstants:
    """Sample location and geometry."""

    PATH: Path = Path(__file__).resolve().parents[2] / "samples" / "speaker_1_clean_48k.wav"
    RATE: int = 48000
    BLOCK: int = 128
    INT16_DIVISOR: float = 32768.0
    ECHO_DELAY_SAMPLES: int = 2400
    ECHO_GAIN: float = 0.5
    DC_OFFSET: float = 0.05
