"""Enumerations of the AI denoise node."""

from enum import StrEnum


class DenoiseEngineId(StrEnum):
    """Engine chosen by the user, and the one engine that runs for the whole session."""

    AUTO = "auto"
    INWORLD = "inworld"
    DPDFNET_8 = "dpdfnet8"
    DPDFNET_2 = "dpdfnet2"
    DPDFNET_2_CPU = "dpdfnet2_cpu"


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


class DenoiseGpuTier(StrEnum):
    """What the detected graphics adapter can run."""

    HIGH_NVIDIA = "high_nvidia"
    HIGH = "high"
    MEDIUM = "medium"
    ENTRY = "entry"
    NONE = "none"


class DenoiseSleepState(StrEnum):
    """Whether the noise remover works, lets the last words out, or rests."""

    ACTIVE = "active"
    DRAINING = "draining"
    ASLEEP = "asleep"


class DenoiseHealth(StrEnum):
    """State the panel reports."""

    NOT_BUILT = "not_built"
    OFF = "off"
    WARMING_UP = "warming_up"
    RUNNING = "running"
    DRY = "dry"
    MISSING_MODEL = "missing_model"
    FAULT = "fault"
