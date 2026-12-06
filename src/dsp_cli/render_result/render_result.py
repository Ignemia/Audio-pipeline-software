"""Offline render result carrier."""

from src.dsp_cli.audio_clip import AudioClip


class RenderResult:
    """Output clip plus per-channel final telemetry and warnings from one render."""

    def __init__(
        self,
        clip: AudioClip,
        telemetry: list[dict[str, object]],
        warnings: list[str],
    ) -> None:
        """Initialize render result container."""
        try:
            self.m_clip: AudioClip = clip
            self.m_telemetry: list[dict[str, object]] = telemetry
            self.m_warnings: list[str] = warnings
        except Exception as exc:
            raise ValueError("Failed to initialize RenderResult") from exc
        finally:
            pass

