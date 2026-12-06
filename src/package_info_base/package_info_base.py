"""Abstract base contract for subsystem package descriptors."""

from abc import ABC, abstractmethod

from src.enums import PackageStatus


class PackageInfoBase(ABC):
    """Abstract base contract for subsystem package descriptors."""

    @abstractmethod
    def m_get_package_name(self) -> str:
        """Return the fully qualified package name."""
        ...

    @abstractmethod
    def m_get_version(self) -> str:
        """Return the current version string of the package."""
        ...

    @abstractmethod
    def m_get_status(self) -> PackageStatus:
        """Return the lifecycle status of the package."""
        ...

