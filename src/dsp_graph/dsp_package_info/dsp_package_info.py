"""Identity descriptor for the DSP and graph pipeline package."""

from src import AppMetadata, PackageInfoBase, PackageStatus


class DspPackageInfo(PackageInfoBase):
    """Identity descriptor for the DSP and graph pipeline package."""

    PACKAGE_NAME: str = "src.dsp_graph"

    def m_get_package_name(self) -> str:
        """Return the fully qualified package name."""
        try:
            return self.PACKAGE_NAME
        except Exception:
            return ""
        finally:
            pass

    def m_get_version(self) -> str:
        """Return the package version."""
        try:
            return AppMetadata.VERSION
        except Exception:
            return ""
        finally:
            pass

    def m_get_status(self) -> PackageStatus:
        """Return the package lifecycle status."""
        try:
            return PackageStatus.READY
        except Exception:
            return PackageStatus.DEPRECATED
        finally:
            pass
