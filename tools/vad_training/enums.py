"""Enumerations of the ResonantVAD-CNN training toolchain."""

from enum import Enum


class ManifestRole(Enum):
    """What a clip teaches the detector."""

    SPEECH = "speech"
    SINGING = "singing"
    NOISE = "noise"
    MUSIC = "music"
