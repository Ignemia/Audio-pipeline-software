"""ResonantAudio DSP nodes, filters, and DAG execution pipeline package."""

from src import AppMetadata, PackageInfoBase, PackageStatus
from src.dsp.base import (
    AudioNode,
    DspBaseConstants,
    NodeConfigMode,
    NodeTelemetry,
    ServiceResult,
    StatusCode,
    TelemetryKeys,
)


class DspPackageInfo(PackageInfoBase):
    """Identity descriptor for the DSP and graph pipeline package."""

    PACKAGE_NAME: str = "src.dsp"

    def get_package_name(self) -> str:
        """Return the fully qualified package name."""
        return self.PACKAGE_NAME

    def get_version(self) -> str:
        """Return the package version."""
        return AppMetadata.VERSION

    def get_status(self) -> PackageStatus:
        """Return the package lifecycle status."""
        return PackageStatus.READY


__all__ = [
    "DspPackageInfo",
    "AudioNode",
    "ServiceResult",
    "StatusCode",
    "NodeConfigMode",
    "NodeTelemetry",
    "DspBaseConstants",
    "TelemetryKeys",
]
