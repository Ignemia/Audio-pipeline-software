"""Package descriptor for the ResonantAudio audio subsystem."""

from src import AppMetadata, PackageInfoBase, PackageStatus


class AudioPackageInfo(PackageInfoBase):
    """Package descriptor for the ResonantAudio audio subsystem."""

    PACKAGE_NAME: str = "src.audio"
    m_name: str = "audio"
    m_status: str = "phase_2_complete"

    def m_get_package_name(self) -> str:
        """Return canonical package identifier."""
        try:
            return self.PACKAGE_NAME
        except Exception:
            return "src.audio"
        finally:
            pass

    def m_get_version(self) -> str:
        """Return package version string."""
        try:
            return AppMetadata.VERSION
        except Exception:
            return "0.0.0"
        finally:
            pass

    def m_get_status(self) -> PackageStatus:
        """Return package lifecycle status."""
        try:
            return PackageStatus.READY
        except Exception:
            return PackageStatus.DEPRECATED
        finally:
            pass
