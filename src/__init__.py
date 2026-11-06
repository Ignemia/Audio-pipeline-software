"""ResonantAudio source package root and application metadata."""

from abc import ABC, abstractmethod
from enum import Enum


class PackageStatus(Enum):
    """Lifecycle status of a package or subsystem."""

    READY = "READY"
    INITIALIZING = "INITIALIZING"
    DEPRECATED = "DEPRECATED"


class PackageInfoBase(ABC):
    """Abstract base contract for subsystem package descriptors."""

    @abstractmethod
    def get_package_name(self) -> str:
        """Return the fully qualified package name."""
        ...

    @abstractmethod
    def get_version(self) -> str:
        """Return the current version string of the package."""
        ...

    @abstractmethod
    def get_status(self) -> PackageStatus:
        """Return the lifecycle status of the package."""
        ...


class AppMetadata(PackageInfoBase):
    """Application-level metadata and compatibility validator."""

    NAME: str = "ResonantAudio"
    VERSION: str = "0.1.0"
    MAJOR: int = 0
    MINOR: int = 1
    PATCH: int = 0
    DESCRIPTION: str = "Real-Time Modular Microphone Audio Processing Pipeline"
    MIN_PYTHON_MAJOR: int = 3
    MIN_PYTHON_MINOR: int = 10

    def get_package_name(self) -> str:
        """Return root source package identifier."""
        return "src"

    def get_name(self) -> str:
        """Return application name."""
        return self.NAME

    def get_version(self) -> str:
        """Return SemVer string."""
        return self.VERSION

    def get_semantic_version(self) -> tuple[int, int, int]:
        """Return SemVer as (major, minor, patch) integer tuple."""
        return (self.MAJOR, self.MINOR, self.PATCH)

    def get_description(self) -> str:
        """Return application description."""
        return self.DESCRIPTION

    def is_python_compatible(self, sys_major: int, sys_minor: int) -> bool:
        """Check whether the provided Python interpreter version meets the minimum requirement."""
        return (sys_major > self.MIN_PYTHON_MAJOR) or (
            sys_major == self.MIN_PYTHON_MAJOR and sys_minor >= self.MIN_PYTHON_MINOR
        )

    def get_status(self) -> PackageStatus:
        """Return application package status."""
        return PackageStatus.READY


__all__ = ["PackageStatus", "PackageInfoBase", "AppMetadata"]
