"""Canonical parameter keys for SpeechGateNode (plan section 4)."""

from src.dsp_nodes.voice_gate_common.voice_gate_param_keys import VoiceGateParamKeys


class SpeechGateParamKeys:
    """Canonical parameter keys matching the webapp JSON state."""

    PRESET: str = VoiceGateParamKeys.PRESET
    SENSITIVITY: str = VoiceGateParamKeys.SENSITIVITY
    GATE_MODE: str = VoiceGateParamKeys.GATE_MODE
    FAIL_POLICY: str = VoiceGateParamKeys.FAIL_POLICY
    BACKEND: str = "backend"
    ON_THRESH: str = VoiceGateParamKeys.ON_THRESH
    OFF_THRESH: str = VoiceGateParamKeys.OFF_THRESH
    ONSET_MS: str = VoiceGateParamKeys.ONSET_MS
    HANGOVER_MS: str = VoiceGateParamKeys.HANGOVER_MS
    MIN_HOLD_MS: str = VoiceGateParamKeys.MIN_HOLD_MS
    SINGING_OPENS_GATE: str = "singingOpensGate"
    PTT_RELEASE_ALIGN: str = VoiceGateParamKeys.PTT_RELEASE_ALIGN
    LOOKAHEAD_MS: str = VoiceGateParamKeys.LOOKAHEAD_MS
    ATTACK_MS: str = VoiceGateParamKeys.ATTACK_MS
    RELEASE_MS: str = VoiceGateParamKeys.RELEASE_MS
    SMOOTH_MS: str = VoiceGateParamKeys.SMOOTH_MS
    FLOOR_DB: str = VoiceGateParamKeys.FLOOR_DB
    MODEL_PATH: str = "modelPath"
    MIN_LEVEL_DB: str = VoiceGateParamKeys.MIN_LEVEL_DB
