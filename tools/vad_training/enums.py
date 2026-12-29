"""Enumerations of the ResonantVAD-CNN training toolchain."""

from enum import Enum, IntEnum


class ManifestRole(Enum):
    """What a clip teaches the detector."""

    SPEECH = "speech"
    SINGING = "singing"
    NOISE = "noise"
    MUSIC = "music"


class VocalStyle(Enum):
    """How a voice clip was spoken (benchmark grouping; whisper and yell gate acceptance)."""

    UNSPECIFIED = "unspecified"
    NORMAL = "normal"
    WHISPER = "whisper"
    YELL = "yell"


class CheckpointBasis(IntEnum):
    """What the loss of the kept checkpoint was measured on; a lower member is the stronger one."""

    VALIDATION = 0
    TRAINING_LOSS = 1
    NONE = 2
