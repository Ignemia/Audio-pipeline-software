"""What one pass of VadTrainer over a split saw."""


class EpochResult:
    """Mean loss, skipped items, frames labelled as speech and the last reason to skip."""

    __slots__ = ("m_loss", "m_skipped", "m_speech_frames", "m_last_error")

    def __init__(self) -> None:
        """Start before the first batch: no loss yet, nothing counted."""
        try:
            self.m_loss: float = float("nan")
            self.m_skipped: int = 0
            self.m_speech_frames: int = 0
            self.m_last_error: str = ""
        except Exception as exc:
            raise RuntimeError("Failed to initialize EpochResult") from exc
        finally:
            pass
