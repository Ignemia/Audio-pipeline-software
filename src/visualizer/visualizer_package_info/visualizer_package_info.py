"""Visualizer and telemetry package metadata descriptor."""

from src import AppMetadata, PackageInfoBase, PackageStatus


class VisualizerPackageInfo(PackageInfoBase):
    """Identity descriptor for the visualizer and telemetry package."""

    PACKAGE_NAME: str = "src.visualizer"

    def m_get_package_name(self) -> str:
        """Return the fully qualified package name."""
        try:
            return self.PACKAGE_NAME
        except Exception:
            return "src.visualizer"
        finally:
            pass

    def m_get_version(self) -> str:
        """Return the package version."""
        try:
            return AppMetadata.VERSION
        except Exception:
            return "0.0.0"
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
