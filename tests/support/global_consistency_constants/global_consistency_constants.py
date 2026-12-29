"""Payload values and counters for PUT /api/global atomicity tests."""

from src.audio import BufferSizePreset


class GlobalConsistencyConstants:
    """Payload values and counters used by the global-update consistency tests."""

    NEW_MODE: str = "adv"
    NEW_DEVICE_NAME: str = "Shure MV7"  # a microphone of the mock backend
    NEW_BUFFER: BufferSizePreset = BufferSizePreset.BALANCED
    EXPECTED_APPLY_CALLS: int = 1
