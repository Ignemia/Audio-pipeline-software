"""ResonantAudio bundled installer and packaging package."""

from src import AppMetadata, PackageInfoBase, PackageStatus


class InstallerPackageInfo(PackageInfoBase):
    """Identity descriptor for the installer and packaging package."""

    PACKAGE_NAME: str = "installer"

    def get_package_name(self) -> str:
        """Return the fully qualified package name."""
        return self.PACKAGE_NAME

    def get_version(self) -> str:
        """Return the package version."""
        return AppMetadata.VERSION

    def get_status(self) -> PackageStatus:
        """Return the package lifecycle status."""
        return PackageStatus.READY


__all__ = ["InstallerPackageInfo"]
