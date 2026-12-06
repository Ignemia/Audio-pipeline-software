"""Constants for EngineFaultContainment tests."""


class EngineFaultTestConstants:
    """Block counts and parameter used to re-arm the probe."""

    PERSISTENT: int = 10**9
    BLOCKS: int = 40
    MIN_FLOW_BLOCKS: int = 30
    PARAM_KEY: str = "trim"
    PARAM_VALUE: float = 1.0
    MORE_BLOCKS: int = 10
    BOOM: str = "escaped"
