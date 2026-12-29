"""Enumerations shared by the inference library."""

from enum import IntEnum, StrEnum


class InferenceDevice(StrEnum):
    """Where a model runs. DIRECTML is any graphics card under Windows."""

    CPU = "cpu"
    DIRECTML = "directml"
    NPU = "npu"
    APPLE_GPU = "apple_gpu"


class InferenceDeviceKey(StrEnum):
    """Saved name of a device. Graphics cards have a key of their own behind KEY_CARD_PREFIX."""

    AUTO = "auto"
    CPU = "cpu"
    ANY_CARD = "gpu"
    NPU = "npu"
    APPLE = "apple"


class ModelAssetId(StrEnum):
    """Model files the app knows, by the id used in the API and in settings."""

    DPDFNET_8 = "dpdfnet8"
    DPDFNET_2 = "dpdfnet2"
    FASTENHANCER_S = "fastenhancer_s"
    FASTENHANCER_M = "fastenhancer_m"
    SILERO = "silero"


class GpuVendor(StrEnum):
    """Graphics adapter vendor, from the PCI vendor id."""

    NVIDIA = "nvidia"
    AMD = "amd"
    INTEL = "intel"
    OTHER = "other"


class HopChannelStatus(IntEnum):
    """State of the child process, as published in the shared header."""

    STARTING = 0
    READY = 1
    FAILED = 2
    STOP = 3


class HopChannelWord(IntEnum):
    """Position of each 64-bit word in the shared header."""

    STATUS = 0
    REQUEST = 1
    REPLY = 2
    DELAY = 3
    RESET = 4
    CHILD_PID = 5
    RESET_DONE = 6


class GpuSchedulingLevel(IntEnum):
    """Windows GPU scheduling class of a process; Realtime is never used."""

    UNKNOWN = -1
    NORMAL = 2
    HIGH = 4


class InworldChildExit(IntEnum):
    """Exit code of the Inworld process."""

    OK = 0
    USAGE = 1
    NOT_READY = 2
    FAILED = 3
