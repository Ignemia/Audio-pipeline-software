"""Enumeration of the Windows GPU scheduling classes."""

from enum import IntEnum


class GpuSchedulingLevel(IntEnum):
    """Windows GPU scheduling class of a process; Realtime is never used."""

    UNKNOWN = -1
    NORMAL = 2
    HIGH = 4
