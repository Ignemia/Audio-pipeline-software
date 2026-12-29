"""What the search for the saved microphone found."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SavedMicrophoneMatch:
    """The microphone to open and the sample rate to open it with.

    m_index is None when there is no microphone to open; m_failed says that the search itself
    did not work, so nothing is known about the devices.
    """

    m_index: int | None
    m_sample_rate: int
    m_warning: str | None = None
    m_failed: bool = False
