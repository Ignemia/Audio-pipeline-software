"""What became of an update of the global settings that is live."""

from dataclasses import dataclass

from src.config.user_settings_document import UserSettingsDocument
from src.dsp_core import ServiceResult


@dataclass(frozen=True)
class GlobalUpdateOutcome:
    """The message of the engine, and how each step beside the change itself went."""

    m_message: str
    m_outputs: ServiceResult[bool]
    m_speaker_capture: ServiceResult[bool]
    m_saved: ServiceResult[UserSettingsDocument]
