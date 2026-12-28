"""Application-level metadata and compatibility validator."""

from src.package_info_base import PackageInfoBase
from src.version_constants import VersionConstants


class AppMetadata(PackageInfoBase):
    """Application-level metadata and compatibility validator."""

    PACKAGE_NAME: str = "src"
    NAME: str = "Simply Voice"
    VERSION: str = VersionConstants.VERSION
    MAJOR: int = 0
    MINOR: int = 1
    PATCH: int = 0
    DESCRIPTION: str = "Real-Time Modular Microphone Audio Processing Pipeline"
    MIN_PYTHON_MAJOR: int = 3
    MIN_PYTHON_MINOR: int = 12

    def m_get_name(self) -> str:
        """Return application name."""
        try:
            return self.NAME
        except Exception:
            return ""
        finally:
            pass

    def m_get_semantic_version(self) -> tuple[int, int, int]:
        """Return SemVer as (major, minor, patch) integer tuple."""
        try:
            return (self.MAJOR, self.MINOR, self.PATCH)
        except Exception:
            return (0, 0, 0)
        finally:
            pass

    def m_get_description(self) -> str:
        """Return application description."""
        try:
            return self.DESCRIPTION
        except Exception:
            return ""
        finally:
            pass

    def m_is_python_compatible(self, sys_major: int, sys_minor: int) -> bool:
        """Check whether provided Python interpreter version meets minimum requirement."""
        try:
            return (sys_major > self.MIN_PYTHON_MAJOR) or (
                sys_major == self.MIN_PYTHON_MAJOR and sys_minor >= self.MIN_PYTHON_MINOR
            )
        except Exception:
            return False
        finally:
            pass
