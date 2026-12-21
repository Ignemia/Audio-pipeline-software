"""Voice gate presets (hypotheses, calibrated later by the 13-002 benchmark)."""

from typing import ClassVar

from src.dsp_nodes.voice_gate_common.enums import VoiceGatePresetId
from src.dsp_nodes.voice_gate_common.voice_gate_constants import VoiceGateConstants as C
from src.dsp_nodes.voice_gate_common.voice_gate_param_keys import VoiceGateParamKeys as P


class VoiceGatePresetCatalog:
    """Preset-owned keys: thresholds, hangover, hold, lookahead, release (plan section 4).

    The whisper preset also sets the minimum input level back to its default: a raised level
    condition forces the speech probability to 0 below it and keeps whispers out whatever the
    detector says (KD-018). It is not an owned key, so editing it later keeps the preset name.
    """

    PRESETS: ClassVar[dict[str, dict[str, object]]] = {
        VoiceGatePresetId.CONVERSATION.value: {
            P.ON_THRESH: 0.50,
            P.OFF_THRESH: 0.35,
            P.HANGOVER_MS: 300.0,
            P.MIN_HOLD_MS: 150.0,
            P.LOOKAHEAD_MS: 120,
            P.RELEASE_MS: 40.0,
        },
        VoiceGatePresetId.NOISY_DESK.value: {
            P.ON_THRESH: 0.65,
            P.OFF_THRESH: 0.45,
            P.HANGOVER_MS: 350.0,
            P.MIN_HOLD_MS: 200.0,
            P.LOOKAHEAD_MS: 120,
            P.RELEASE_MS: 40.0,
        },
        VoiceGatePresetId.WHISPER_SENSITIVE.value: {
            P.ON_THRESH: 0.35,
            P.OFF_THRESH: 0.22,
            P.HANGOVER_MS: 450.0,
            P.MIN_HOLD_MS: 200.0,
            P.LOOKAHEAD_MS: 200,
            P.RELEASE_MS: 60.0,
            P.MIN_LEVEL_DB: C.DEFAULT_MIN_LEVEL_DB,
        },
        VoiceGatePresetId.FAST_PTT.value: {
            P.ON_THRESH: 0.50,
            P.OFF_THRESH: 0.35,
            P.HANGOVER_MS: 150.0,
            P.MIN_HOLD_MS: 100.0,
            P.LOOKAHEAD_MS: 60,
            P.RELEASE_MS: 25.0,
        },
    }

    @staticmethod
    def s_Get(preset: str) -> dict[str, object] | None:
        """Return a copy of the preset's key/value map, or None for custom/unknown."""
        try:
            found = VoiceGatePresetCatalog.PRESETS.get(preset)
            return None if found is None else dict(found)
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def s_OwnedKeys() -> frozenset[str]:
        """Return the keys whose manual edit switches the preset to custom."""
        try:
            return frozenset(
                {
                    P.ON_THRESH,
                    P.OFF_THRESH,
                    P.HANGOVER_MS,
                    P.MIN_HOLD_MS,
                    P.LOOKAHEAD_MS,
                    P.RELEASE_MS,
                    P.SENSITIVITY,
                }
            )
        except Exception:
            return frozenset()
        finally:
            pass
