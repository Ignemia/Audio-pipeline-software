"""Installer and packaging metadata descriptor."""

from src import AppMetadata, PackageInfoBase, PackageStatus


class InstallerPackageInfo(PackageInfoBase):
    """Identity descriptor for the installer and packaging package."""

    PACKAGE_NAME: str = "installer"

    def m_get_package_name(self) -> str:
        """Return the fully qualified package name."""
        try:
            return self.PACKAGE_NAME
        except Exception:
            return "installer"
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
        """Return the package lifecycle status: nothing is packaged yet (M21)."""
        try:
            return PackageStatus.INITIALIZING
        except Exception:
            return PackageStatus.DEPRECATED
        finally:
            pass
