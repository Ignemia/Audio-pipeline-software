"""Enumerations for the offline DSP node CLI runner."""

from enum import Enum, IntEnum


class CliExitCode(IntEnum):
    """Process exit codes returned by NodeCliRunner."""

    OK = 0
    USAGE = 2
    SETTINGS = 3
    AUDIO_IO = 4
    PROCESSING = 5


class BitDepth(Enum):
    """Output WAV encodings."""

    PCM16 = "16"
    PCM24 = "24"
    FLOAT32 = "32f"

