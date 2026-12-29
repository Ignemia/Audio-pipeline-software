"""Shared implementation of the subsystem package descriptors."""

from src.enums import PackageStatus
from src.version_constants import VersionConstants


class PackageInfoBase:
    """Base of the package descriptors: a subclass names its package and, if unfinished, says so."""

    PACKAGE_NAME: str = ""
    STATUS: PackageStatus = PackageStatus.READY

    def m_get_package_name(self) -> str:
        """Return the fully qualified package name."""
        try:
            return self.PACKAGE_NAME
        except Exception:
            return ""
        finally:
            pass

    def m_get_version(self) -> str:
        """Return the current version string of the package."""
        try:
            return VersionConstants.VERSION
        except Exception:
            return ""
        finally:
            pass

    def m_get_status(self) -> PackageStatus:
        """Return the lifecycle status of the package."""
        try:
            return self.STATUS
        except Exception:
            return PackageStatus.DEPRECATED
        finally:
            pass
