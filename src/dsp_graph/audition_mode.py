"""Audition mode."""

from enum import Enum




class AuditionMode(Enum):
    """Four interactive audition states matching canvas node selection."""

    MASTER_OUTPUT = "output"
    RAW_INPUT = "input"
    SOLO_NODE = "solo"
    MULTI_SUBCHAIN = "multi"
