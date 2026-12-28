"""Immutable descriptor of a Windows playback endpoint eligible for WASAPI loopback."""

from src.audio.loopback_json_keys import LoopbackJsonKeys
from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.dsp_core import DspBaseConstants


class LoopbackDeviceInfo:
    """Descriptor of a Windows playback endpoint eligible for WASAPI loopback capture."""

    def __init__(
        self,
        endpoint_id: str,
        name: str,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        channels: int = WasapiLoopbackConstants.FALLBACK_CHANNELS,
        is_default: bool = False,
    ) -> None:
        """Initialize loopback playback endpoint descriptor."""
        try:
            self.__m_endpoint_id: str = endpoint_id
            self.__m_name: str = name
            self.__m_sample_rate: int = sample_rate
            self.__m_channels: int = channels
            self.__m_is_default: bool = is_default
        except Exception as exc:
            raise RuntimeError(f"Failed initializing LoopbackDeviceInfo: {exc}") from exc
        finally:
            pass

    def m_get_endpoint_id(self) -> str:
        """Return Windows MMDevice endpoint string ID."""
        try:
            return self.__m_endpoint_id
        except Exception:
            return ""
        finally:
            pass

    def m_get_name(self) -> str:
        """Return friendly endpoint name."""
        try:
            return self.__m_name
        except Exception:
            return ""
        finally:
            pass

    def m_get_sample_rate(self) -> int:
        """Return native mix sample rate in Hz."""
        try:
            return self.__m_sample_rate
        except Exception:
            return DspBaseConstants.DEFAULT_SAMPLE_RATE
        finally:
            pass

    def m_is_default(self) -> bool:
        """Return True if this is the OS default render endpoint."""
        try:
            return self.__m_is_default
        except Exception:
            return False
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Serialize descriptor for GET /api/devices playback_outputs array."""
        try:
            return {
                LoopbackJsonKeys.ID: self.__m_endpoint_id,
                LoopbackJsonKeys.NAME: self.__m_name,
                LoopbackJsonKeys.SAMPLE_RATE: self.__m_sample_rate,
                LoopbackJsonKeys.CHANNELS: self.__m_channels,
                LoopbackJsonKeys.IS_DEFAULT: self.__m_is_default,
            }
        except Exception:
            return {}
        finally:
            pass
