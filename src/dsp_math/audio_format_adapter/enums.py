"""Enumerations of AudioFormatAdapter."""

from enum import Enum


class InputSampleType(Enum):
    """Supported hardware PCM input sample formats."""

    FLOAT32 = "float32"
    INT16 = "int16"
    INT24 = "int24"
