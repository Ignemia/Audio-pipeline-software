"""Constants for WorkerCommandExecutor and InlineCommandExecutor tests."""


class ExecutorTestConstants:
    """Timings and counts; waits are generous so the tests stay stable on slow CI runners."""

    SHORT_TIMEOUT_S: float = 0.1
    LONG_TIMEOUT_S: float = 3.0
    SLOW_COMMAND_S: float = 0.4
    JOIN_S: float = 3.0
    POLL_S: float = 0.002
    PRODUCERS: int = 4
    PER_PRODUCER: int = 25
    RESULT_OK: str = "done"
    RESULT_THREAD_NAME: str = "ResonantAudioTestDrainThread"
    MSG_BOOM: str = "boom"
