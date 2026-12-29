"""Attempts, names and messages of an app restart."""


class AppRestartConstants:
    """What the restart service and the supervisor that asks for it say and try."""

    LAUNCH_ATTEMPTS: int = 3
    MSG_BUSY: str = "The app is already restarting"
    MSG_CANNOT_LAUNCH: str = (
        "The app did not restart because it cannot start itself again. Please restart it yourself"
    )
    MSG_NOT_SAVED: str = "The app did not restart because the settings could not be saved"
    MSG_NOT_LAUNCHED: str = "The app closed but could not start again. Please start it yourself"
    MSG_NOT_STOPPED: str = "The app did not stop cleanly before the restart"
    MSG_CLOSED_INSTEAD: str = "The app was closed during the restart, so it stays closed"
    MSG_WAITS_FOR_RECORDING: str = "The app restarts when the recording has ended"
    MSG_WAITS_FOR_DOWNLOAD: str = "The app restarts when the model download has ended"
    MSG_WAITS_FOR_CHECK: str = (
        "The app waits with the restart, because it cannot tell whether a recording runs. If this "
        "message stays, please restart it yourself"
    )
    MSG_CHOICE_UNREADABLE: str = (
        "The app does not restart now, because it cannot read the saved settings. If this "
        "message stays, please restart it yourself"
    )
    # The supervisor that asks for a restart after a model change.
    SUPERVISOR_THREAD_NAME: str = "denoise-supervisor"
    SUPERVISOR_WAIT_STEP_S: float = 0.1  # Ctrl+C is noticed between two steps
    REASON: str = "denoise model changed"
    MSG_NOT_SAVING: str = "The app does not restart here, because settings are not being saved"
