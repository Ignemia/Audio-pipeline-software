"""Package descriptor for the HTTP Control API subsystem."""

from src import AppMetadata, PackageInfoBase, PackageStatus


class ApiPackageInfo(PackageInfoBase):
    """Package descriptor for the HTTP Control API subsystem."""

    def m_get_package_name(self) -> str:
        """Return dotted package identifier."""
        try:
            return "src.api"
        except Exception:
            return "src.api"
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
        """Return readiness status."""
        try:
            return PackageStatus.READY
        except Exception:
            return PackageStatus.READY
        finally:
            pass
