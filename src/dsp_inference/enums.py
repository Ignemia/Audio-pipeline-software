"""Enumerations shared by the inference library."""

from enum import StrEnum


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
