"""ResonantAudio centralized pipeline state store and presets package."""

from src import AppMetadata, PackageInfoBase, PackageStatus


class ConfigPackageInfo(PackageInfoBase):
    """Identity descriptor for the configuration and state store package."""

    PACKAGE_NAME: str = "src.config"

    def get_package_name(self) -> str:
        """Return the fully qualified package name."""
        return self.PACKAGE_NAME

    def get_version(self) -> str:
        """Return the package version."""
        return AppMetadata.VERSION

    def get_status(self) -> PackageStatus:
        """Return the package lifecycle status."""
        return PackageStatus.READY


__all__ = ["ConfigPackageInfo"]
