"""Shared geometry and package names for CLI integration tests."""

from pathlib import Path


class CliTestConstants:
    """Shared test geometry and package names."""

    RATE: int = 48000
    SAMPLES: int = 24000
    NODE_PACKAGES: tuple = (
        "aec",
        "compressor",
        "gate",
        "highpass",
        "limiter",
        "mic_input",
        "virtual_output",
    )
    ROOT: Path = Path(__file__).resolve().parents[3]
    SUBPROCESS_TIMEOUT_S: int = 120
    ECHO_LEAD_DB: float = 3.0
