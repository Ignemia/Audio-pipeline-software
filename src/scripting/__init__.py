"""ResonantAudio custom Python DSP scripting sandbox package."""

from src import AppMetadata, PackageInfoBase, PackageStatus


class ScriptingPackageInfo(PackageInfoBase):
    """Identity descriptor for the user DSP scripting sandbox package."""

    PACKAGE_NAME: str = "src.scripting"

    def get_package_name(self) -> str:
        """Return the fully qualified package name."""
        return self.PACKAGE_NAME

    def get_version(self) -> str:
        """Return the package version."""
        return AppMetadata.VERSION

    def get_status(self) -> PackageStatus:
        """Return the package lifecycle status."""
        return PackageStatus.READY


__all__ = ["ScriptingPackageInfo"]
