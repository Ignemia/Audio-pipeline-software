"""What the microphone in use is called now."""

from dataclasses import dataclass


@dataclass(frozen=True)
class PresentMicrophone:
    """Its names in the input node and in the settings, and its saved sound system."""

    m_names: tuple[str, ...] = ()
    m_host_api: str = ""
