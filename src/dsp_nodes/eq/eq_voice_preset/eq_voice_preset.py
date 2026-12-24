"""One built-in equalizer preset with a curve per voice pitch."""

from collections.abc import Mapping
from dataclasses import dataclass

from src.dsp_nodes.eq.eq_voice_preset.enums import VoicePitch


@dataclass(frozen=True)
class EqVoicePreset:
    """Id, title and note of a built-in preset and its gains for every pitch it offers."""

    PITCH_SEPARATOR = ":"  # between the preset id and the pitch, as in "radio:low"

    m_id: str
    m_title: str
    m_curves: Mapping[VoicePitch, tuple[float, ...]]
    m_note: str = ""

    def m_get_gains(self, pitch: VoicePitch | None) -> tuple[float, ...] | None:
        """Return the gains of a pitch (None asks for the general one), or None without them."""
        try:
            return self.m_curves.get(VoicePitch.GENERAL if pitch is None else pitch)
        except Exception:
            return None
        finally:
            pass

    def m_list_references(self) -> tuple[str, ...]:
        """Return the texts that name each curve: "id" alone, or "id:pitch" for each pitch."""
        try:
            if tuple(self.m_curves) == (VoicePitch.GENERAL,):
                return (self.m_id,)
            return tuple(
                f"{self.m_id}{self.PITCH_SEPARATOR}{pitch.value}" for pitch in self.m_curves
            )
        except Exception:
            return ()
        finally:
            pass
