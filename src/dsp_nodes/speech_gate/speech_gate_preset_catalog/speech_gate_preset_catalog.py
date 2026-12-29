"""Speech Gate presets (hypotheses, calibrated later by the 13-002 benchmark)."""

from typing import ClassVar

from src.common import PresetCatalog
from src.dsp_nodes.speech_gate.enums import SpeechGatePresetId
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants
from src.dsp_nodes.speech_gate.speech_gate_param_keys import SpeechGateParamKeys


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
            SpeechGateParamKeys.SENSITIVITY: SpeechGateConstants.DEFAULT_SENSITIVITY,
            SpeechGateParamKeys.ON_THRESH: SpeechGateConstants.DEFAULT_ON_THRESH,
            SpeechGateParamKeys.OFF_THRESH: SpeechGateConstants.DEFAULT_OFF_THRESH,
            SpeechGateParamKeys.HANGOVER_MS: SpeechGateConstants.DEFAULT_HANGOVER_MS,
            SpeechGateParamKeys.MIN_HOLD_MS: SpeechGateConstants.DEFAULT_HOLD_MS,
            SpeechGateParamKeys.LOOKAHEAD_MS: SpeechGateConstants.DEFAULT_LOOKAHEAD_MS,
            SpeechGateParamKeys.RELEASE_MS: SpeechGateConstants.DEFAULT_RELEASE_MS,
        },
        SpeechGatePresetId.NOISY_DESK.value: {
            SpeechGateParamKeys.SENSITIVITY: 25.0,
            SpeechGateParamKeys.ON_THRESH: 0.65,
            SpeechGateParamKeys.OFF_THRESH: 0.45,
            SpeechGateParamKeys.HANGOVER_MS: 350.0,
            SpeechGateParamKeys.MIN_HOLD_MS: 200.0,
            SpeechGateParamKeys.LOOKAHEAD_MS: 120,
            SpeechGateParamKeys.RELEASE_MS: 40.0,
        },
        SpeechGatePresetId.WHISPER_SENSITIVE.value: {
            SpeechGateParamKeys.SENSITIVITY: 75.0,
            SpeechGateParamKeys.ON_THRESH: 0.35,
            SpeechGateParamKeys.OFF_THRESH: 0.22,
            SpeechGateParamKeys.HANGOVER_MS: 450.0,
            SpeechGateParamKeys.MIN_HOLD_MS: 200.0,
            SpeechGateParamKeys.LOOKAHEAD_MS: 200,
            SpeechGateParamKeys.RELEASE_MS: 60.0,
            SpeechGateParamKeys.MIN_LEVEL_DB: SpeechGateConstants.DEFAULT_MIN_LEVEL_DB,
        },
        SpeechGatePresetId.FAST_PTT.value: {
            SpeechGateParamKeys.SENSITIVITY: 50.0,
            SpeechGateParamKeys.ON_THRESH: 0.50,
            SpeechGateParamKeys.OFF_THRESH: 0.35,
            SpeechGateParamKeys.HANGOVER_MS: 150.0,
            SpeechGateParamKeys.MIN_HOLD_MS: 100.0,
            SpeechGateParamKeys.LOOKAHEAD_MS: 60,
            SpeechGateParamKeys.RELEASE_MS: 25.0,
        },
    }

    @staticmethod
    def s_OwnedKeys() -> frozenset[str]:
        """Return the keys whose manual edit switches the preset to custom."""
        try:
            return frozenset(
                {
                    SpeechGateParamKeys.ON_THRESH,
                    SpeechGateParamKeys.OFF_THRESH,
                    SpeechGateParamKeys.HANGOVER_MS,
                    SpeechGateParamKeys.MIN_HOLD_MS,
                    SpeechGateParamKeys.LOOKAHEAD_MS,
                    SpeechGateParamKeys.RELEASE_MS,
                    SpeechGateParamKeys.SENSITIVITY,
                }
            )
        except Exception:
            return frozenset()
        finally:
            pass
