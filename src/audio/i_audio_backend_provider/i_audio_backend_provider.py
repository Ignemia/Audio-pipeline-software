"""Abstract PortAudio/WASAPI query provider for DIP and hardware-free tests."""

from abc import ABC, abstractmethod

from src.dsp_core import ServiceResult


class IAudioBackendProvider(ABC):
    """Abstract PortAudio/WASAPI query provider for Dependency Inversion."""

    @abstractmethod
    def m_query_host_apis(self) -> list[dict[str, object]]:
        """Return raw host API descriptors."""
        try:
            return []
        except Exception:
            return []
        finally:
            pass

    @abstractmethod
    def m_query_devices(self) -> ServiceResult[list[dict[str, object]]]:
        """Return raw device descriptors; an error when they cannot be read."""
        try:
            return ServiceResult.s_Ok([])
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass

    @abstractmethod
    def m_get_default_indices(self) -> tuple[int, int]:
        """Return (default_input_index, default_output_index)."""
        try:
            return (-1, -1)
        except Exception:
            return (-1, -1)
        finally:
            pass

    @abstractmethod
    def m_check_settings(
        self,
        device_index: int,
        channels: int,
        sample_rate: int,
        is_input: bool,
    ) -> bool:
        """Return True if the device accepts requested channel/rate settings."""
        try:
            _ = (device_index, channels, sample_rate, is_input)
            return False
        except Exception:
            return False
        finally:
            pass

    @abstractmethod
    def m_refresh_backend(self) -> bool:
        """Re-initialize audio backend to detect hot-plugged devices."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass
