"""ResonantAudio visualizer, RTA spectrum, and telemetry collection package."""

from src import AppMetadata, PackageInfoBase, PackageStatus


class VisualizerPackageInfo(PackageInfoBase):
    """Identity descriptor for the visualizer and telemetry package."""

    PACKAGE_NAME: str = "src.visualizer"

    def get_package_name(self) -> str:
        """Return the fully qualified package name."""
        return self.PACKAGE_NAME

    def get_version(self) -> str:
        """Return the package version."""
        return AppMetadata.VERSION

    def get_status(self) -> PackageStatus:
        """Return the package lifecycle status."""
        return PackageStatus.READY


__all__ = ["VisualizerPackageInfo"]
