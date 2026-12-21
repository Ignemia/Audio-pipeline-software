"""Domain tables for global fields, node control keys, and every node parameter."""

from typing import ClassVar

from src.audio import BufferSizePreset
from src.config.enums import HardwareTier, OverarchingPresetId, UsageProfile
from src.config.import_field_domain import ImportFieldDomain
from src.config.output_routing_settings import OutputRoutingSettings
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.dsp_core import DspBaseConstants, NodeConfigMode, NodeIds
from src.dsp_math import CurveType
from src.dsp_nodes.aec import AecConstants, AecDelayMode, AecParamKeys
from src.dsp_nodes.compressor import CompressorConstants, CompressorDetectMode, CompressorParamKeys
from src.dsp_nodes.denoise import (
    DenoiseConstants,
    DenoiseFailPolicy,
    DenoiseGpuPriority,
    DenoiseParameterConfig,
    DenoiseParamKeys,
    DenoisePresetId,
)
from src.dsp_nodes.eq import EqConstants, EqParamKeys
from src.dsp_nodes.gate import GateConstants, GateDetectMode, GateParamKeys
from src.dsp_nodes.highpass import HpfConstants, HpfParamKeys, HpfSlopeOrder
from src.dsp_nodes.io_common import IoNodeConstants, IoNodeParamKeys
from src.dsp_nodes.limiter import LimiterConstants, LimiterParamKeys, LimiterReactionMode
from src.dsp_nodes.speech_gate import (
    FailPolicy,
    GateOutputMode,
    SpeechGateConstants,
    SpeechGateParamKeys,
    SpeechGatePresetId,
    VadBackendId,
)
from src.dsp_output_controls import LevelStageConstants


class SettingsValueDomainConstants:
    """Domain tables for global fields, node control keys, and every node parameter."""

    NODE_POSITION_DOMAIN: ClassVar[ImportFieldDomain] = ImportFieldDomain.s_FloatRange(
        minimum=SettingsSchemaConstants.MIN_NODE_POS_COORD,
        maximum=SettingsSchemaConstants.MAX_NODE_POS_COORD,
    )
    CONFIG_MODE_MEMBERS: ClassVar[tuple[object, ...]] = (
        NodeConfigMode.BASIC.value,
        NodeConfigMode.ADVANCED.value,
    )
    GATE_DB_DOMAIN: ClassVar[ImportFieldDomain] = ImportFieldDomain.s_FloatRange(
        GateConstants.MIN_THRESH_DB, GateConstants.MAX_THRESH_DB
    )
    PERCENT_DOMAIN: ClassVar[ImportFieldDomain] = ImportFieldDomain.s_FloatRange(
        AecConstants.MIN_AEC_STRENGTH, AecConstants.MAX_AEC_STRENGTH
    )
    IO_GAIN_DOMAIN: ClassVar[ImportFieldDomain] = ImportFieldDomain.s_FloatRange(
        IoNodeConstants.MIN_GAIN_DB, IoNodeConstants.MAX_GAIN_DB
    )
    IO_SMOOTH_DOMAIN: ClassVar[ImportFieldDomain] = ImportFieldDomain.s_FloatRange(
        IoNodeConstants.MIN_SMOOTH_MS, IoNodeConstants.MAX_SMOOTH_MS
    )
    GLOBAL_FIELDS: ClassVar[dict[str, ImportFieldDomain]] = {
        SettingsJsonKeys.APP_MODE: ImportFieldDomain.s_Enumerated(CONFIG_MODE_MEMBERS),
        SettingsJsonKeys.ACTIVE_OVERARCHING: ImportFieldDomain.s_OfEnum(OverarchingPresetId),
        SettingsJsonKeys.HARDWARE_TIER: ImportFieldDomain.s_OfEnum(HardwareTier),
        SettingsJsonKeys.GAME_WARNING: ImportFieldDomain.s_Boolean(),
        SettingsJsonKeys.USAGE_PROFILE: ImportFieldDomain.s_OfEnum(UsageProfile),
        SettingsJsonKeys.INPUT_DEVICE_NAME: ImportFieldDomain.s_Text(),
        SettingsJsonKeys.INPUT_DEVICE_HOST_API: ImportFieldDomain.s_Text(),
        SettingsJsonKeys.INPUT_DEVICE_INDEX: ImportFieldDomain.s_IntRange(allows_none=True),
        SettingsJsonKeys.MONITOR_DEVICE_NAME: ImportFieldDomain.s_Text(),
        SettingsJsonKeys.BUFFER_SIZE: ImportFieldDomain.s_OfEnum(BufferSizePreset),
        SettingsJsonKeys.SAMPLE_RATE: ImportFieldDomain.s_IntRange(
            minimum=DspBaseConstants.MIN_SAMPLE_RATE,
            maximum=DspBaseConstants.MAX_SAMPLE_RATE,
        ),
        SettingsJsonKeys.MASTER_OUTPUT_DEVICE: ImportFieldDomain.s_Text(),
        SettingsJsonKeys.MONITOR_OUTPUT_TARGET: ImportFieldDomain.s_Enumerated(
            OutputRoutingSettings.MONITOR_TARGETS
        ),
        SettingsJsonKeys.USER_VIRTUAL_OUTPUTS: ImportFieldDomain.s_TextList(),
        SettingsJsonKeys.MIC_ALIAS: ImportFieldDomain.s_Text(),
        SettingsJsonKeys.PHONES_ALIAS: ImportFieldDomain.s_Text(),
        SettingsJsonKeys.BUFFER_ALIAS: ImportFieldDomain.s_OfEnum(BufferSizePreset),
    }
    NODE_CONTROL_FIELDS: ClassVar[dict[str, ImportFieldDomain]] = {
        SettingsJsonKeys.ENABLED: ImportFieldDomain.s_Boolean(),
        SettingsJsonKeys.BYPASSED: ImportFieldDomain.s_Boolean(),
        SettingsJsonKeys.MODE: ImportFieldDomain.s_Enumerated(CONFIG_MODE_MEMBERS),
        SettingsJsonKeys.ACTIVE_PRESET: ImportFieldDomain.s_Text(allows_none=True),
    }
    GATE_FIELDS: ClassVar[dict[str, ImportFieldDomain]] = {
        GateParamKeys.THRESH: GATE_DB_DOMAIN,
        GateParamKeys.CLOSE_THRESH: GATE_DB_DOMAIN,
        GateParamKeys.ATTACK: ImportFieldDomain.s_FloatRange(
            GateConstants.MIN_ATTACK_MS, GateConstants.MAX_ATTACK_MS
        ),
        GateParamKeys.HOLD: ImportFieldDomain.s_FloatRange(
            GateConstants.MIN_HOLD_MS, GateConstants.MAX_HOLD_MS
        ),
        GateParamKeys.RELEASE: ImportFieldDomain.s_FloatRange(
            GateConstants.MIN_RELEASE_MS, GateConstants.MAX_RELEASE_MS
        ),
        GateParamKeys.FLOOR: ImportFieldDomain.s_FloatRange(
            GateConstants.MIN_FLOOR_DB, GateConstants.MAX_FLOOR_DB
        ),
        GateParamKeys.DETECT_MODE: ImportFieldDomain.s_OfEnum(GateDetectMode),
        GateParamKeys.RMS_WINDOW_MS: ImportFieldDomain.s_FloatRange(
            GateConstants.MIN_RMS_WINDOW_MS, GateConstants.MAX_RMS_WINDOW_MS
        ),
        GateParamKeys.SIDECHAIN_ENABLED: ImportFieldDomain.s_Boolean(),
        GateParamKeys.SIDECHAIN_HPF_HZ: ImportFieldDomain.s_FloatRange(
            GateConstants.MIN_SIDECHAIN_HPF_HZ, GateConstants.MAX_SIDECHAIN_HPF_HZ
        ),
        GateParamKeys.SIDECHAIN_LPF_HZ: ImportFieldDomain.s_FloatRange(
            GateConstants.MIN_SIDECHAIN_LPF_HZ, GateConstants.MAX_SIDECHAIN_LPF_HZ
        ),
        GateParamKeys.AUTO_FLOOR_MARGIN: ImportFieldDomain.s_Boolean(),
        GateParamKeys.LOOKAHEAD_MS: ImportFieldDomain.s_FloatRange(
            GateConstants.MIN_LOOKAHEAD_MS, GateConstants.MAX_LOOKAHEAD_MS
        ),
    }
    SPEECH_GATE_FIELDS: ClassVar[dict[str, ImportFieldDomain]] = {
        SpeechGateParamKeys.PRESET: ImportFieldDomain.s_OfEnum(SpeechGatePresetId),
        SpeechGateParamKeys.SENSITIVITY: ImportFieldDomain.s_FloatRange(
            SpeechGateConstants.MIN_SENSITIVITY, SpeechGateConstants.MAX_SENSITIVITY
        ),
        SpeechGateParamKeys.GATE_MODE: ImportFieldDomain.s_OfEnum(GateOutputMode),
        SpeechGateParamKeys.FAIL_POLICY: ImportFieldDomain.s_OfEnum(FailPolicy),
        SpeechGateParamKeys.BACKEND: ImportFieldDomain.s_OfEnum(VadBackendId),
        SpeechGateParamKeys.ON_THRESH: ImportFieldDomain.s_FloatRange(
            SpeechGateConstants.MIN_ON_THRESH, SpeechGateConstants.MAX_ON_THRESH
        ),
        SpeechGateParamKeys.OFF_THRESH: ImportFieldDomain.s_FloatRange(
            SpeechGateConstants.MIN_OFF_THRESH, SpeechGateConstants.MAX_OFF_THRESH
        ),
        SpeechGateParamKeys.ONSET_MS: ImportFieldDomain.s_FloatRange(
            SpeechGateConstants.MIN_ONSET_MS, SpeechGateConstants.MAX_ONSET_MS
        ),
        SpeechGateParamKeys.HANGOVER_MS: ImportFieldDomain.s_FloatRange(
            SpeechGateConstants.MIN_HANGOVER_MS, SpeechGateConstants.MAX_HANGOVER_MS
        ),
        SpeechGateParamKeys.MIN_HOLD_MS: ImportFieldDomain.s_FloatRange(
            SpeechGateConstants.MIN_HOLD_MS, SpeechGateConstants.MAX_HOLD_MS
        ),
        SpeechGateParamKeys.MIN_LEVEL_DB: ImportFieldDomain.s_FloatRange(
            SpeechGateConstants.MIN_LEVEL_OFF_DB, SpeechGateConstants.MAX_LEVEL_DB
        ),
        SpeechGateParamKeys.SINGING_OPENS_GATE: ImportFieldDomain.s_Boolean(),
        SpeechGateParamKeys.PTT_RELEASE_ALIGN: ImportFieldDomain.s_Boolean(),
        SpeechGateParamKeys.LOOKAHEAD_MS: ImportFieldDomain.s_IntRange(
            SpeechGateConstants.MIN_LOOKAHEAD_MS, SpeechGateConstants.MAX_LOOKAHEAD_MS
        ),
        SpeechGateParamKeys.ATTACK_MS: ImportFieldDomain.s_FloatRange(
            SpeechGateConstants.MIN_ATTACK_MS, SpeechGateConstants.MAX_ATTACK_MS
        ),
        SpeechGateParamKeys.RELEASE_MS: ImportFieldDomain.s_FloatRange(
            SpeechGateConstants.MIN_RELEASE_MS, SpeechGateConstants.MAX_RELEASE_MS
        ),
        SpeechGateParamKeys.SMOOTH_MS: ImportFieldDomain.s_FloatRange(
            SpeechGateConstants.MIN_SMOOTH_MS, SpeechGateConstants.MAX_SMOOTH_MS
        ),
        SpeechGateParamKeys.FLOOR_DB: ImportFieldDomain.s_FloatRange(
            SpeechGateConstants.MIN_FLOOR_DB, SpeechGateConstants.MAX_FLOOR_DB
        ),
        SpeechGateParamKeys.MODEL_PATH: ImportFieldDomain.s_Text(),
    }
    FORMANT_VAD_FIELDS: ClassVar[dict[str, ImportFieldDomain]] = {
        key: domain
        for key, domain in SPEECH_GATE_FIELDS.items()
        if key
        not in (
            SpeechGateParamKeys.BACKEND,
            SpeechGateParamKeys.SINGING_OPENS_GATE,
            SpeechGateParamKeys.MODEL_PATH,
        )
    }
    AEC_FIELDS: ClassVar[dict[str, ImportFieldDomain]] = {
        AecParamKeys.CANCEL_SPEAKER_LOOP: ImportFieldDomain.s_Boolean(),
        AecParamKeys.REF_DEVICE: ImportFieldDomain.s_Text(),
        AecParamKeys.AEC_STRENGTH: PERCENT_DOMAIN,
        AecParamKeys.TAIL_MS: ImportFieldDomain.s_FloatRange(
            AecConstants.MIN_TAIL_MS, AecConstants.MAX_TAIL_MS
        ),
        AecParamKeys.DELAY_MODE: ImportFieldDomain.s_OfEnum(AecDelayMode),
        AecParamKeys.MANUAL_DELAY_MS: ImportFieldDomain.s_FloatRange(
            AecConstants.MIN_DELAY_MS, AecConstants.MAX_DELAY_MS
        ),
        AecParamKeys.STEP_SIZE: ImportFieldDomain.s_FloatRange(
            AecConstants.MIN_STEP_SIZE, AecConstants.MAX_STEP_SIZE
        ),
        AecParamKeys.DTD_SENSITIVITY: ImportFieldDomain.s_FloatRange(
            AecConstants.MIN_DTD_SENS, AecConstants.MAX_DTD_SENS
        ),
        AecParamKeys.RES_DEPTH_DB: ImportFieldDomain.s_FloatRange(
            AecConstants.MIN_RES_DEPTH_DB, AecConstants.MAX_RES_DEPTH_DB
        ),
        AecParamKeys.GAIN_FLOOR_DB: ImportFieldDomain.s_FloatRange(
            AecConstants.MIN_GAIN_FLOOR_DB, AecConstants.MAX_GAIN_FLOOR_DB
        ),
        AecParamKeys.DEREVERB_ENABLED: ImportFieldDomain.s_Boolean(),
        AecParamKeys.DEREVERB_STRENGTH: ImportFieldDomain.s_FloatRange(
            AecConstants.MIN_DEREVERB_STRENGTH, AecConstants.MAX_DEREVERB_STRENGTH
        ),
        AecParamKeys.ROOM_RT60_MS: ImportFieldDomain.s_FloatRange(
            AecConstants.MIN_RT60_MS, AecConstants.MAX_RT60_MS
        ),
        AecParamKeys.EARLY_REFLECT_MS: ImportFieldDomain.s_FloatRange(
            AecConstants.MIN_EARLY_REFLECT_MS, AecConstants.MAX_EARLY_REFLECT_MS
        ),
        AecParamKeys.DIVERGENCE_GUARD: ImportFieldDomain.s_Boolean(),
    }
    COMPRESSOR_FIELDS: ClassVar[dict[str, ImportFieldDomain]] = {
        CompressorParamKeys.THRESH: ImportFieldDomain.s_FloatRange(
            CompressorConstants.MIN_THRESH_DB, CompressorConstants.MAX_THRESH_DB
        ),
        CompressorParamKeys.RATIO: ImportFieldDomain.s_FloatRange(
            CompressorConstants.MIN_RATIO, CompressorConstants.MAX_RATIO
        ),
        CompressorParamKeys.KNEE: ImportFieldDomain.s_FloatRange(
            CompressorConstants.MIN_KNEE_DB, CompressorConstants.MAX_KNEE_DB
        ),
        CompressorParamKeys.ATTACK: ImportFieldDomain.s_FloatRange(
            CompressorConstants.MIN_ATTACK_MS, CompressorConstants.MAX_ATTACK_MS
        ),
        CompressorParamKeys.RELEASE: ImportFieldDomain.s_FloatRange(
            CompressorConstants.MIN_RELEASE_MS, CompressorConstants.MAX_RELEASE_MS
        ),
        CompressorParamKeys.LOOKAHEAD: ImportFieldDomain.s_FloatRange(
            CompressorConstants.MIN_LOOKAHEAD_MS, CompressorConstants.MAX_LOOKAHEAD_MS
        ),
        CompressorParamKeys.MAKEUP: ImportFieldDomain.s_FloatRange(
            CompressorConstants.MIN_MAKEUP_DB, CompressorConstants.MAX_MAKEUP_DB
        ),
        CompressorParamKeys.WHISPER_BOOST: ImportFieldDomain.s_FloatRange(
            CompressorConstants.MIN_WHISPER_BOOST_DB, CompressorConstants.MAX_WHISPER_BOOST_DB
        ),
        CompressorParamKeys.YELL_TAME: ImportFieldDomain.s_FloatRange(
            CompressorConstants.MIN_YELL_TAME_PCT, CompressorConstants.MAX_YELL_TAME_PCT
        ),
        CompressorParamKeys.TARGET_VOL: ImportFieldDomain.s_FloatRange(
            CompressorConstants.MIN_TARGET_VOL_DB, CompressorConstants.MAX_TARGET_VOL_DB
        ),
        CompressorParamKeys.DETECT_MODE: ImportFieldDomain.s_OfEnum(CompressorDetectMode),
        CompressorParamKeys.RMS_WINDOW_MS: ImportFieldDomain.s_FloatRange(
            CompressorConstants.MIN_RMS_WINDOW_MS, CompressorConstants.MAX_RMS_WINDOW_MS
        ),
        CompressorParamKeys.SIDECHAIN_HPF_HZ: ImportFieldDomain.s_FloatRange(
            CompressorConstants.MIN_SIDECHAIN_HPF_HZ, CompressorConstants.MAX_SIDECHAIN_HPF_HZ
        ),
        CompressorParamKeys.AUTO_RELEASE: ImportFieldDomain.s_Boolean(),
    }
    HPF_FIELDS: ClassVar[dict[str, ImportFieldDomain]] = {
        HpfParamKeys.CUTOFF: ImportFieldDomain.s_FloatRange(
            HpfConstants.MIN_CUTOFF_HZ, HpfConstants.MAX_CUTOFF_HZ
        ),
        HpfParamKeys.SLOPE: ImportFieldDomain.s_OfEnum(HpfSlopeOrder),
        HpfParamKeys.Q_FACTOR: ImportFieldDomain.s_FloatRange(
            HpfConstants.MIN_Q_FACTOR, HpfConstants.MAX_Q_FACTOR
        ),
    }
    LIMITER_FIELDS: ClassVar[dict[str, ImportFieldDomain]] = {
        LimiterParamKeys.CEILING: ImportFieldDomain.s_FloatRange(
            LimiterConstants.MIN_CEILING_DB, LimiterConstants.MAX_CEILING_DB
        ),
        LimiterParamKeys.RELEASE: ImportFieldDomain.s_FloatRange(
            LimiterConstants.MIN_RELEASE_MS, LimiterConstants.MAX_RELEASE_MS
        ),
        LimiterParamKeys.LOOKAHEAD: ImportFieldDomain.s_FloatRange(
            LimiterConstants.MIN_LOOKAHEAD_MS, LimiterConstants.MAX_LOOKAHEAD_MS
        ),
        LimiterParamKeys.HOLD_MS: ImportFieldDomain.s_FloatRange(
            LimiterConstants.MIN_HOLD_MS, LimiterConstants.MAX_HOLD_MS
        ),
        LimiterParamKeys.REACTION_MODE: ImportFieldDomain.s_OfEnum(LimiterReactionMode),
        LimiterParamKeys.TRUE_PEAK: ImportFieldDomain.s_Boolean(),
        LimiterParamKeys.AUTO_RELEASE: ImportFieldDomain.s_Boolean(),
    }
    INPUT_FIELDS: ClassVar[dict[str, ImportFieldDomain]] = {
        IoNodeParamKeys.DEV: ImportFieldDomain.s_Text(),
        IoNodeParamKeys.TRIM: IO_GAIN_DOMAIN,
        IoNodeParamKeys.DC_BLOCK: ImportFieldDomain.s_Boolean(),
        IoNodeParamKeys.PHASE_INVERT: ImportFieldDomain.s_Boolean(),
        IoNodeParamKeys.GAIN_SMOOTH_MS: IO_SMOOTH_DOMAIN,
    }
    OUTPUT_FIELDS: ClassVar[dict[str, ImportFieldDomain]] = {
        IoNodeParamKeys.DEV: ImportFieldDomain.s_Text(),
        IoNodeParamKeys.DEST: ImportFieldDomain.s_Text(),
        IoNodeParamKeys.GAIN: IO_GAIN_DOMAIN,
        IoNodeParamKeys.OUTPUT_CAP: ImportFieldDomain.s_FloatRange(
            LevelStageConstants.MIN_CAP_DB, LevelStageConstants.MAX_CAP_DB
        ),
        IoNodeParamKeys.GAIN_SMOOTH_MS: IO_SMOOTH_DOMAIN,
    }
    DENOISE_FIELDS: ClassVar[dict[str, ImportFieldDomain]] = {
        DenoiseParamKeys.MODEL: ImportFieldDomain.s_Enumerated(DenoiseParameterConfig.USER_ENGINES),
        DenoiseParamKeys.LIMIT: ImportFieldDomain.s_FloatRange(
            DenoiseConstants.MIN_LIMIT_DB, DenoiseConstants.MAX_LIMIT_DB
        ),
        DenoiseParamKeys.PRESET: ImportFieldDomain.s_OfEnum(DenoisePresetId),
        DenoiseParamKeys.FAIL_POLICY: ImportFieldDomain.s_OfEnum(DenoiseFailPolicy),
        DenoiseParamKeys.STABILITY_MS: ImportFieldDomain.s_FloatRange(
            DenoiseConstants.MIN_STABILITY_MS, DenoiseConstants.MAX_STABILITY_MS
        ),
        DenoiseParamKeys.DEVICE: ImportFieldDomain.s_Text(),
        DenoiseParamKeys.GPU_PRIORITY: ImportFieldDomain.s_OfEnum(DenoiseGpuPriority),
    }
    EQ_FIELDS: ClassVar[dict[str, ImportFieldDomain]] = {
        EqParamKeys.BAND_COUNT: ImportFieldDomain.s_IntRange(
            EqConstants.MIN_BANDS, EqConstants.MAX_BANDS
        ),
        EqParamKeys.FREQUENCIES: ImportFieldDomain.s_NumberList(),
        EqParamKeys.GAINS: ImportFieldDomain.s_NumberList(),
        EqParamKeys.CURVE_TYPE: ImportFieldDomain.s_OfEnum(CurveType),
        EqParamKeys.SLOPES: ImportFieldDomain.s_NumberList(),
        EqParamKeys.SLOPE_MANUAL: ImportFieldDomain.s_NumberList(),
        EqParamKeys.LOCK_HORIZONTAL: ImportFieldDomain.s_Boolean(),
        EqParamKeys.LOCK_VERTICAL: ImportFieldDomain.s_Boolean(),
        EqParamKeys.OUT_GAIN: ImportFieldDomain.s_FloatRange(
            EqConstants.MIN_GAIN_DB, EqConstants.MAX_GAIN_DB
        ),
    }
    OWNED_NODE_FIELDS: ClassVar[dict[str, dict[str, ImportFieldDomain]]] = {
        NodeIds.INPUT: INPUT_FIELDS,
        NodeIds.DENOISE: DENOISE_FIELDS,
        NodeIds.AEC: AEC_FIELDS,
        NodeIds.GATE: GATE_FIELDS,
        NodeIds.SPEECH_GATE: SPEECH_GATE_FIELDS,
        NodeIds.FORMANT_VAD: FORMANT_VAD_FIELDS,
        NodeIds.HPF: HPF_FIELDS,
        NodeIds.EQ: EQ_FIELDS,
        NodeIds.COMP: COMPRESSOR_FIELDS,
        NodeIds.LIMITER: LIMITER_FIELDS,
        NodeIds.OUTPUT: OUTPUT_FIELDS,
    }
