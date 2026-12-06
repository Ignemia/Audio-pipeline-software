"""Scripting sandbox package metadata descriptor."""

from src import AppMetadata, PackageInfoBase, PackageStatus


class ScriptingPackageInfo(PackageInfoBase):
    """Identity descriptor for the user DSP scripting sandbox package."""

    PACKAGE_NAME: str = "src.scripting"

    def m_get_package_name(self) -> str:
        """Return the fully qualified package name."""
        try:
            return self.PACKAGE_NAME
        except Exception:
            return "src.scripting"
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
