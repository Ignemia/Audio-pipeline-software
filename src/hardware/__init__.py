"""ResonantAudio hardware tier profiling and AI policy switcher package."""

from src import AppMetadata, PackageInfoBase, PackageStatus


class HardwarePackageInfo(PackageInfoBase):
    """Identity descriptor for the hardware profiling package."""

    PACKAGE_NAME: str = "src.hardware"

    def get_package_name(self) -> str:
        """Return the fully qualified package name."""
        return self.PACKAGE_NAME

    def get_version(self) -> str:
        """Return the package version."""
        return AppMetadata.VERSION

    def get_status(self) -> PackageStatus:
        """Return the package lifecycle status."""
        return PackageStatus.READY


__all__ = ["HardwarePackageInfo"]
