"""Reference energy constants for DelayLockSupervisor tests."""

from src.dsp_nodes.aec import AecConstants


class DspRefConstants:
    """Reference energy constant helper avoiding inline literals in test."""

    LOW_ENERGY: float = AecConstants.CORR_MIN_REF_ENERGY * 0.1
