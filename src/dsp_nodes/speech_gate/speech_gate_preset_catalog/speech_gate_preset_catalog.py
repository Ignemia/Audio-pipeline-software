"""Speech Gate presets (hypotheses, calibrated later by the 13-002 benchmark)."""

from typing import ClassVar

from src.common import PresetCatalog
from src.dsp_nodes.speech_gate.enums import SpeechGatePresetId
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants as C
from src.dsp_nodes.speech_gate.speech_gate_param_keys import SpeechGateParamKeys as P


class SpeechGatePresetCatalog(PresetCatalog):
    """Preset-owned keys: thresholds, hangover, hold, lookahead, release, sensitivity.

    The whisper preset also sets the minimum input level back to its default: a raised level
    condition forces the speech probability to 0 below it and keeps whispers out whatever the
    detector says (KD-018). It is not an owned key, so editing it later keeps the preset name.

    SENSITIVITY is the slider place that belongs to ON_THRESH. It stands first: applied as one
    of several values it sets both thresholds, and those of the preset have to win.
    """

    PRESETS: ClassVar[dict[str, dict[str, object]]] = {
        SpeechGatePresetId.CONVERSATION.value: {
            P.SENSITIVITY: C.DEFAULT_SENSITIVITY,
            P.ON_THRESH: C.DEFAULT_ON_THRESH,
            P.OFF_THRESH: C.DEFAULT_OFF_THRESH,
            P.HANGOVER_MS: C.DEFAULT_HANGOVER_MS,
            P.MIN_HOLD_MS: C.DEFAULT_HOLD_MS,
            P.LOOKAHEAD_MS: C.DEFAULT_LOOKAHEAD_MS,
            P.RELEASE_MS: C.DEFAULT_RELEASE_MS,
        },
        SpeechGatePresetId.NOISY_DESK.value: {
            P.SENSITIVITY: 25.0,
            P.ON_THRESH: 0.65,
            P.OFF_THRESH: 0.45,
            P.HANGOVER_MS: 350.0,
            P.MIN_HOLD_MS: 200.0,
            P.LOOKAHEAD_MS: 120,
            P.RELEASE_MS: 40.0,
        },
        SpeechGatePresetId.WHISPER_SENSITIVE.value: {
            P.SENSITIVITY: 75.0,
            P.ON_THRESH: 0.35,
            P.OFF_THRESH: 0.22,
            P.HANGOVER_MS: 450.0,
            P.MIN_HOLD_MS: 200.0,
            P.LOOKAHEAD_MS: 200,
            P.RELEASE_MS: 60.0,
            P.MIN_LEVEL_DB: C.DEFAULT_MIN_LEVEL_DB,
        },
        SpeechGatePresetId.FAST_PTT.value: {
            P.SENSITIVITY: 50.0,
            P.ON_THRESH: 0.50,
            P.OFF_THRESH: 0.35,
            P.HANGOVER_MS: 150.0,
            P.MIN_HOLD_MS: 100.0,
            P.LOOKAHEAD_MS: 60,
            P.RELEASE_MS: 25.0,
        },
    }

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
