"""Enumerations of the built-in voice presets."""

from src.dsp_core import TextEnum


class VoicePitch(TextEnum):
    """Pitch of the speaker's voice; GENERAL is also the single curve of the other presets."""

    LOW = "low"
    GENERAL = "general"
    HIGH = "high"
