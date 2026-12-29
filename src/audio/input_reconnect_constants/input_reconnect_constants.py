"""Timing, thread name and log messages for the microphone reconnect pass (KD-017)."""


class InputReconnectConstants:
    """Timing, thread name and log messages for the microphone reconnect pass."""

    STALL_CONFIRM_CHECKS: int = 2  # passes in a row with no processed block before the mic is lost
    THREAD_NAME: str = "input-reconnect"
    MSG_LOST: str = "Microphone stopped delivering audio; waiting for it to come back"
    MSG_RECONNECTED: str = "Microphone reconnected"
    MSG_STARTED: str = "Microphone found; the audio that could not start before runs now"
    MSG_STOP_FAILED: str = "The microphone stream did not stop cleanly"
    MSG_SCAN_FAILED: str = "The device list could not be read while waiting for the microphone"
    MSG_REOPEN_FAILED: str = "Microphone found again but could not be reopened"
