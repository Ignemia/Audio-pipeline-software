"""Timeouts and diagnostic messages for the single-writer node command executors."""


class CommandExecutorConstants:
    """Wait bounds and messages shared by every INodeCommandExecutor implementation."""

    DEFAULT_TIMEOUT_S: float = 0.25
    CLAIMED_GRACE_S: float = 2.0
    MSG_TIMEOUT: str = "Control command timed out waiting for the DSP worker"
    MSG_STILL_RUNNING: str = "Control command is still running on the DSP worker"
    MSG_COMMAND_FAILED: str = "Control command raised an exception"
    MSG_NO_RESULT: str = "Control command finished without producing a result"
    MSG_DETACHED: str = "Control command cancelled: the DSP worker was detached"
