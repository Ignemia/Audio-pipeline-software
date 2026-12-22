"""Enumerations shared by the inference library."""

from enum import StrEnum


class InferenceDevice(StrEnum):
    """Where a model runs. DIRECTML is any graphics card under Windows."""

    CPU = "cpu"
    DIRECTML = "directml"
    NPU = "npu"
    APPLE_GPU = "apple_gpu"


class GpuVendor(StrEnum):
    """Graphics adapter vendor, from the PCI vendor id."""

    NVIDIA = "nvidia"
    AMD = "amd"
    INTEL = "intel"
    OTHER = "other"
