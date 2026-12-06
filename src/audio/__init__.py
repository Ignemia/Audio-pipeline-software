"""ResonantAudio hardware audio I/O and streaming ring buffer package."""

from src import AppMetadata, PackageInfoBase, PackageStatus


class AudioPackageInfo(PackageInfoBase):
    """Identity descriptor for the audio I/O and buffer transport package."""

    PACKAGE_NAME: str = "src.audio"

    def m_get_package_name(self) -> str:
        """Return the fully qualified package name."""
        return self.PACKAGE_NAME

    def m_get_version(self) -> str:
        """Return the package version."""
        return AppMetadata.VERSION

    def m_get_status(self) -> PackageStatus:
        """Return the package lifecycle status."""
        return PackageStatus.READY


__all__ = ["AudioPackageInfo"]
