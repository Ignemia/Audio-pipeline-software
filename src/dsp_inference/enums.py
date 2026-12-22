"""Enumerations shared by the inference library."""

from enum import StrEnum


class InferenceDevice(StrEnum):
    """Where an ONNX session runs."""

    CPU = "cpu"
    DIRECTML = "directml"


class GpuVendor(StrEnum):
    """Graphics adapter vendor, from the PCI vendor id."""

    NVIDIA = "nvidia"
    AMD = "amd"
    INTEL = "intel"
    OTHER = "other"
