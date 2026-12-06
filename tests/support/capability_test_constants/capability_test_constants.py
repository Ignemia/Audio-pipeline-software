"""Shared geometry for capability contract tests."""


class CapabilityTestConstants:
    """Shared geometry for capability tests."""

    RATE: int = 48000
    BLOCK: int = 128
    CAL_MS: float = 600.0
    CAL_NOISE_RMS: float = 0.006
    CAL_SEED: int = 5
    CUSTOM_DEVICE: str = "speakers-xyz"
    HOST_DIRS: tuple = ("src/api", "src/config", "src/audio", "src/visualizer")
    NODE_PACKAGE: str = "src.dsp_nodes"
    NODE_CLASS_SUFFIX: str = "Node"
