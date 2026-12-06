"""Preset macro bundles exposed inside the Echo Cancellation popup."""

from typing import ClassVar

from src.dsp_nodes.aec.aec_param_keys import AecParamKeys
from src.dsp_nodes.aec.enums import AecDelayMode


class AecPresetCatalog:
    """Preset macro bundles exposed inside the Echo Cancellation popup."""

    PRESETS: ClassVar[dict[str, dict[str, object]]] = {
        "desk_speakers": {
            AecParamKeys.CANCEL_SPEAKER_LOOP: True,
            AecParamKeys.AEC_STRENGTH: 75,
            AecParamKeys.TAIL_MS: 128.0,
            AecParamKeys.DELAY_MODE: AecDelayMode.AUTO.value,
            AecParamKeys.DEREVERB_ENABLED: False,
            AecParamKeys.DEREVERB_STRENGTH: 40,
        },
        "living_room": {
            AecParamKeys.CANCEL_SPEAKER_LOOP: True,
            AecParamKeys.AEC_STRENGTH: 88,
            AecParamKeys.TAIL_MS: 200.0,
            AecParamKeys.DELAY_MODE: AecDelayMode.AUTO.value,
            AecParamKeys.DEREVERB_ENABLED: True,
            AecParamKeys.DEREVERB_STRENGTH: 65,
            AecParamKeys.ROOM_RT60_MS: 650.0,
        },
        "headphone_leak": {
            AecParamKeys.CANCEL_SPEAKER_LOOP: True,
            AecParamKeys.AEC_STRENGTH: 55,
            AecParamKeys.TAIL_MS: 64.0,
            AecParamKeys.DELAY_MODE: AecDelayMode.AUTO.value,
            AecParamKeys.DEREVERB_ENABLED: False,
            AecParamKeys.RES_DEPTH_DB: 12.0,
        },
        "dereverb_only": {
            AecParamKeys.CANCEL_SPEAKER_LOOP: False,
            AecParamKeys.AEC_STRENGTH: 0,
            AecParamKeys.DEREVERB_ENABLED: True,
            AecParamKeys.DEREVERB_STRENGTH: 55,
            AecParamKeys.ROOM_RT60_MS: 500.0,
        },
    }

