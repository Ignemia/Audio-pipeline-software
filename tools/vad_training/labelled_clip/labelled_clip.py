"""One rendered clip: the audio a detector hears and what it should answer."""

import numpy as np

from tools.vad_training.enums import VocalStyle


class LabelledClip:
    """16 kHz audio, its labels per 20 ms frame [T, 2] and how the voice was spoken."""

    __slots__ = ("m_audio", "m_labels", "m_style")

    def __init__(
        self, audio: np.ndarray, labels: np.ndarray, style: VocalStyle = VocalStyle.UNSPECIFIED
    ) -> None:
        """Store the clip."""
        try:
            self.m_audio: np.ndarray = audio
            self.m_labels: np.ndarray = labels
            self.m_style: VocalStyle = style
        except Exception as exc:
            raise ValueError(f"Invalid LabelledClip: {exc}") from exc
        finally:
            pass
