"""The microphone a global settings update asks for."""

from dataclasses import dataclass

from src.audio import BufferSizePreset


@dataclass(frozen=True)
class ResolvedInputDevice:
    """Index and sample rate to open; None where the device is not known."""

    m_device_index: int | None
    m_sample_rate: int
    m_name: str | None = None
    m_host_api: str | None = None
    m_recommended_buffer: BufferSizePreset | None = None
