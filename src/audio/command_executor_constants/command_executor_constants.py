"""Timeouts and diagnostic messages for the single-writer node command executors."""


class CommandExecutorConstants:
    """Wait bounds and messages shared by every INodeCommandExecutor implementation."""

    DEFAULT_TIMEOUT_S: float = 0.25
    CLAIMED_GRACE_S: float = 2.0
    MSG_TIMEOUT: str = "The audio was too busy to take the change. Try again"
    MSG_STILL_RUNNING: str = (
        "The audio is still busy with the change. Wait a moment, then look whether it was made"
    )
    MSG_COMMAND_FAILED: str = "The audio could not take the change"
    MSG_NO_RESULT: str = "The audio did not say whether it took the change"
    MSG_DETACHED: str = "The audio stopped before it took the change. Try again"
