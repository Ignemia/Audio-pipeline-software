"""Values of the background model download."""


class ModelDownloadConstants:
    """Values of the background model download."""

    THREAD_NAME: str = "SimplyVoiceModelDownload"
    STOP_TIMEOUT_S: float = 2.0
    MSG_RUNNING: str = "A model download is already running"
    MSG_STARTED: str = "Model download started"
    MSG_FAILED: str = (
        "The model could not be downloaded. Check the internet connection and the free space "
        "on the disk, then try again"
    )
    MSG_CANCELLING: str = "Model download is being cancelled"
    MSG_NOT_RUNNING: str = "This model is not being downloaded"
    MSG_NO_FETCHER: str = "This model cannot be downloaded here"
    MSG_STATUS: str = "Model status"
