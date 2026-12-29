"""Enumerations of the AI denoise node."""

from enum import StrEnum

from src.dsp_inference import ModelAssetId


class DenoiseEngineId(StrEnum):
    """Model chosen by the user, and the one model that runs for the whole session."""

    AUTO = "auto"
    INWORLD = "inworld"
    DPDFNET_8 = ModelAssetId.DPDFNET_8.value
    DPDFNET_2 = ModelAssetId.DPDFNET_2.value
    FASTENHANCER_S = ModelAssetId.FASTENHANCER_S.value
    FASTENHANCER_M = ModelAssetId.FASTENHANCER_M.value


class DenoiseFailPolicy(StrEnum):
    """What plays when no engine can keep up."""

    DRY = "dry"
    MUTE = "mute"


class DenoisePresetId(StrEnum):
    """Suppression strength presets."""

    NATURAL = "natural"
    BALANCED = "balanced"
    STRONG = "strong"
    MAXIMUM = "maximum"
    CUSTOM = "custom"


class DenoiseGpuPriority(StrEnum):
    """Whether denoise goes ahead of games on the graphics card."""

    AUTO = "auto"
    ON = "on"
    OFF = "off"


class DenoiseLoadState(StrEnum):
    """Where the loader of the session's engine stands."""

    WAITING = "waiting"
    LOADING = "loading"
    LOADED = "loaded"
    NO_MODEL = "no_model"
    FAILED = "failed"


class DenoiseHealth(StrEnum):
    """State the panel reports."""

    NOT_BUILT = "not_built"
    OFF = "off"
    WARMING_UP = "warming_up"
    RUNNING = "running"
    DRY = "dry"
    MISSING_MODEL = "missing_model"
    FAULT = "fault"
