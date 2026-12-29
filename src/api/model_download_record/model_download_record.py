"""What is known about the download of one model."""

from dataclasses import dataclass

from src.api.model_download_record.enums import ModelDownloadState


@dataclass(frozen=True)
class ModelDownloadRecord:
    """State, error and loaded flag of one model, always replaced together."""

    m_state: ModelDownloadState = ModelDownloadState.IDLE
    m_error: str = ""
    m_is_loaded: bool = False
