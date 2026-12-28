"""Payload values and counters for PUT /api/global atomicity tests."""

from src.audio import BufferSizePreset


class GlobalConsistencyConstants:
    """Payload values and counters used by the global-update consistency tests."""

    NEW_MODE: str = "adv"
    NEW_DEVICE_NAME: str = "Consistency Test Mic"
    NEW_BUFFER: BufferSizePreset = BufferSizePreset.BALANCED
    EXPECTED_APPLY_CALLS: int = 1
