"""One built-in equalizer preset with a curve per voice pitch."""

from collections.abc import Mapping
from dataclasses import dataclass

from src.dsp_nodes.eq.eq_voice_preset.enums import VoicePitch


@dataclass(frozen=True)
class EqVoicePreset:
    """Id, title and note of a built-in preset and its gains for every pitch it offers."""

    m_id: str
    m_title: str
    m_curves: Mapping[VoicePitch, tuple[float, ...]]
    m_note: str = ""
