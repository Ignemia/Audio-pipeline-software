"""The built-in equalizer presets: the only place their curves are written down."""

from typing import ClassVar

from src.dsp_nodes.eq.eq_constants import EqConstants
from src.dsp_nodes.eq.eq_voice_preset import EqVoicePreset, VoicePitch


class EqPresetCatalog:
    """Fifteen-band curves of every built-in preset, in the order they are listed.

    CUT removes a band. The research behind the values is in
    docs/dsp_research/eq_voice_presets.md.
    """

    FLAT_ID: str = "flat"
    FREQUENCIES: ClassVar[tuple[float, ...]] = EqConstants.PRESET_FREQUENCIES
    CUT: float = EqConstants.REMOVE_GAIN_DB
    EXTREME_NOTE: str = (
        "For very high or very deep voices. Keeps them natural; does not change your pitch."
    )
    PRESETS: ClassVar[tuple[EqVoicePreset, ...]] = (
        EqVoicePreset(
            FLAT_ID,
            "Flat",
            {VoicePitch.GENERAL: (0.0,) * len(FREQUENCIES)},
        ),
        EqVoicePreset(
            "radio",
            "Radio Host",
            {
                VoicePitch.LOW: (
                    CUT, -12, -3, 1.5, 0.5, -2.5, -3, -1.5, 0, 1, 2.5, 3, 2, 1, 0,
                ),
                VoicePitch.GENERAL: (
                    CUT, -12, -4, 2, 2.5, -1, -2.5, -1.5, 0, 0.5, 1.5, 2.5, 1.5, 1, 0,
                ),
                VoicePitch.HIGH: (
                    CUT, CUT, -12, -5, 1, 2.5, -1, -2, -1, 0, 1, 1.5, 0, 0.5, 0,
                ),
            },
        ),
        EqVoicePreset(
            "clarity",
            "Voice Clarity",
            {
                VoicePitch.LOW: (
                    CUT, -12, -5, -2, -2.5, -3.5, -3, -1, 0.5, 2, 3, 3, 1.5, 0.5, 0,
                ),
                VoicePitch.GENERAL: (
                    CUT, -12, -6, -2, -1, -2, -2.5, -1, 0.5, 1.5, 2.5, 3, 1, 0.5, 0,
                ),
                VoicePitch.HIGH: (
                    CUT, CUT, -12, -6, -1, -1, -2.5, -2, 0, 1, 2, 1.5, -1, 0.5, 0,
                ),
            },
        ),
        EqVoicePreset(
            "asmr",
            "ASMR",
            {
                VoicePitch.LOW: (
                    CUT, -12, -6, -3, -1.5, -1.5, -2, -1, 0, 1, 1.5, 2, 1.5, 1, 1,
                ),
                VoicePitch.GENERAL: (
                    CUT, -12, -6, -2.5, 0, 0, -1.5, -1, 0, 0.5, 1, 1.5, 1, 1, 1,
                ),
                VoicePitch.HIGH: (
                    CUT, CUT, -10, -4, 1, 1.5, 0, -1, 0, 0.5, 1, 1, -1, 1, 1,
                ),
            },
        ),
        EqVoicePreset(
            "balanced",
            "Balanced",
            {
                VoicePitch.GENERAL: (
                    CUT, -12, -5, -1, 0, -1, -1.5, -0.5, 0, 0.5, 1, 1, 0.5, 0.5, 0,
                )
            },
        ),
        EqVoicePreset(
            "boost",
            "General Boost",
            {VoicePitch.GENERAL: (CUT, -12, -3, 2, 3, 2, 2, 2, 3, 3.5, 4, 4, 3, 2, 1)},
        ),
        EqVoicePreset(
            "dynamic",
            "Dynamic Voice",
            {VoicePitch.GENERAL: (CUT, -12, -2, 2.5, 3, 0, -3, -2, 0, 1.5, 3, 4, 2.5, 1, -1)},
        ),
        EqVoicePreset(
            "less_nasal",
            "Less Nasal",
            {
                VoicePitch.GENERAL: (
                    CUT, -12, -5, 0, 1, 0.5, 0, -2, -4, -3.5, -1, 0.5, 0.5, 0, 0,
                )
            },
        ),
        EqVoicePreset(
            "extreme",
            "For Extreme Voices",
            {
                VoicePitch.LOW: (
                    CUT, -12, -6, -4, -3.5, -3, -2, -0.5, 0.5, 1.5, 2.5, 3, 2, 1, 0,
                ),
                VoicePitch.HIGH: (
                    CUT, CUT, CUT, -8, 1, 3, 2, 0, -0.5, -1.5, -2.5, -3, -3, -1.5, -0.5,
                ),
            },
            EXTREME_NOTE,
        ),
        EqVoicePreset(
            "walkie",
            "Walkie Talkie",
            {
                VoicePitch.GENERAL: (
                    CUT, CUT, CUT, CUT, CUT, -6, 0, 1, 3, 4, 3, CUT, CUT, CUT, CUT,
                )
            },
        ),
    )  # fmt: skip

    @staticmethod
    def s_List() -> tuple[EqVoicePreset, ...]:
        """Return the built-in presets in display order."""
        try:
            return EqPresetCatalog.PRESETS
        except Exception:
            return ()
        finally:
            pass

    @staticmethod
    def s_Find(preset_id: object) -> EqVoicePreset | None:
        """Return the preset with this id, or None."""
        try:
            return next(
                (preset for preset in EqPresetCatalog.PRESETS if preset.m_id == preset_id), None
            )
        except Exception:
            return None
        finally:
            pass
