"""Timing and texts of the background saver of calibration results."""


class CalibrationSaverConstants:
    """Timing and texts of the background saver of calibration results."""

    CHECK_INTERVAL_S: float = 0.1
    IDLE_CHECKS: int = 3  # the audio thread ends the measurement just before it has the result
    THREAD_NAME: str = "calibration-saver"
    MSG_NOT_SAVED: str = "The measured room levels are in use but could not be saved"
