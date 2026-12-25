"""Enumerations of the ResonantVAD-CNN training toolchain."""

from enum import Enum


class ManifestRole(Enum):
    """What a clip teaches the detector."""

    SPEECH = "speech"
    SINGING = "singing"
    NOISE = "noise"
    MUSIC = "music"
    EVENT = "event"


class VocalStyle(Enum):
    """How a voice clip was spoken (benchmark grouping; whisper and yell gate acceptance)."""

    UNSPECIFIED = "unspecified"
    NORMAL = "normal"
    WHISPER = "whisper"
    YELL = "yell"


class FormantModelKind(Enum):
    """How a formant network is trained."""

    NEAT = "neat"
    GUIDED = "guided"
    HYBRID = "hybrid"
    GRU = "gru"


class TrainingMethod(Enum):
    """What a step of a training program does."""

    NEAT = "neat"
    HYBRID = "hybrid"
    GRU = "gru"
    JOIN = "join"  # only puts the four networks together
