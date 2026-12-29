"""Offline render result carrier."""

from dataclasses import dataclass

from src.dsp_cli.audio_clip import AudioClip


@dataclass(frozen=True, eq=False)
class RenderResult:
    """Output clip plus per-channel final telemetry and warnings from one render."""

    m_clip: AudioClip
    m_telemetry: list[dict[str, object]]
    m_warnings: list[str]
