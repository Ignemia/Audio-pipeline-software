"""Contract of one platform's Inworld installer."""

from abc import ABC, abstractmethod

from src.dsp_core import ServiceResult


class IRuntimeInstaller(ABC):
    """The three actions of `run.ps1 install-inworld` and its companions."""

    @abstractmethod
    def m_install(self) -> ServiceResult[bool]:
        """Fetch and set up the runtime."""

    @abstractmethod
    def m_verify(self) -> ServiceResult[bool]:
        """Check what is installed."""

    @abstractmethod
    def m_remove(self) -> ServiceResult[bool]:
        """Delete what was installed."""
