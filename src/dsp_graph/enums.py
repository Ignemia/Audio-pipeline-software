"""Enumerations for audio graph and audition routing."""

from enum import Enum

from src.dsp_core import TextEnum


class AuditionMode(TextEnum):
    """Four interactive audition states matching canvas node selection."""

    MASTER_OUTPUT = "output"
    MIC_INPUT = "input"  # the Mic Input node with its 5 Hz filter and gain
    SOLO_NODE = "solo"
    MULTI_SUBCHAIN = "multi"


class InputPortRole(Enum):
    """Named input terminal roles supporting single-input and 2-input ANC nodes."""

    MAIN = "main"
    ANC_REF = "anc"

