"""Marker for an update that leaves the saved preset of a node as it is."""

from enum import Enum


class PresetChange(Enum):
    """What an update does to the preset when it names none."""

    KEEP = "keep"
