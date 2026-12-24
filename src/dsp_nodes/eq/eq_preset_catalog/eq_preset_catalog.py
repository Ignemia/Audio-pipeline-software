"""The built-in equalizer presets: the only place their curves are written down."""

from typing import ClassVar

from src.dsp_math import CurveType
from src.dsp_nodes.eq.eq_constants import EqConstants
from src.dsp_nodes.eq.eq_param_keys import EqParamKeys
from src.dsp_nodes.eq.eq_voice_preset import EqVoicePreset, VoicePitch


class EqPresetCatalog:
    """Fifteen-band curves of every built-in preset, in the order they are listed.

    CUT removes a band. The research behind the values is in
    docs/dsp_research/eq_voice_presets.md.
    """

    FREQUENCIES: ClassVar[tuple[float, ...]] = (
        25.0, 40.0, 63.0, 100.0, 160.0, 250.0, 400.0, 630.0,
        1000.0, 1600.0, 2500.0, 4000.0, 6300.0, 10000.0, 16000.0,
    )  # fmt: skip
    CUT: float = EqConstants.REMOVE_GAIN_DB
    EXTREME_NOTE: str = (
        "For very high or very deep voices. Keeps them natural; does not change your pitch."
    )
    PRESETS: ClassVar[tuple[EqVoicePreset, ...]] = (
        EqVoicePreset(
            "flat",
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
            return next((p for p in EqPresetCatalog.PRESETS if p.m_id == preset_id), None)
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def s_References() -> tuple[str, ...]:
        """Return the reference of every curve: "flat", "radio:low", "radio:general" and so on."""
        try:
            return tuple(
                reference
                for preset in EqPresetCatalog.PRESETS
                for reference in preset.m_list_references()
            )
        except Exception:
            return ()
        finally:
            pass

    @staticmethod
    def s_GetPreset(reference: object) -> dict[str, object] | None:
        """Return the parameters of "id" or "id:pitch", or None; output gain is not part of them.

        Without a pitch the general curve is used; a preset without one needs the pitch.
        """
        try:
            if not isinstance(reference, str):
                return None
            preset_id, separator, pitch_text = reference.partition(EqVoicePreset.PITCH_SEPARATOR)
            preset = EqPresetCatalog.s_Find(preset_id)
            pitch = VoicePitch.s_TryFromStr(pitch_text) if separator else None
            if preset is None or (separator and pitch is None):
                return None
            gains = preset.m_get_gains(pitch)
            if gains is None:
                return None
            count = len(EqPresetCatalog.FREQUENCIES)
            return {
                EqParamKeys.BAND_COUNT: count,
                EqParamKeys.FREQUENCIES: list(EqPresetCatalog.FREQUENCIES),
                EqParamKeys.GAINS: [float(gain) for gain in gains],
                EqParamKeys.SLOPES: [0.0] * count,
                EqParamKeys.SLOPE_MANUAL: [0] * count,
                EqParamKeys.CURVE_TYPE: CurveType.PCHIP.value,
            }
        except Exception:
            return None
        finally:
            pass
