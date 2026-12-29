"""Preset identifier enumerations of the mic input and virtual output nodes."""

from src.dsp_core import TextEnum


class InputPresetId(TextEnum):
    """Mic input preset chips: speaking close to or far from the microphone."""

    CLOSE = "close"
    FAR = "far"


class OutputPresetId(TextEnum):
    """Virtual output preset chips: unchanged level or a small boost under a cap."""

    STANDARD = "standard"
    BOOST = "boost"
