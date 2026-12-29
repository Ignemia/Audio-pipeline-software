"""Immutable descriptor of a Windows playback endpoint eligible for WASAPI loopback."""

from dataclasses import dataclass

from src.audio.loopback_json_keys import LoopbackJsonKeys


@dataclass(frozen=True)
class LoopbackDeviceInfo:
    """Descriptor of a Windows playback endpoint eligible for WASAPI loopback capture.

    A rate or channel count of None is unknown.
    """

    m_endpoint_id: str
    m_name: str
    m_sample_rate: int | None = None
    m_channels: int | None = None
    m_is_default: bool = False

    def m_to_dict(self) -> dict[str, object]:
        """Serialize descriptor for GET /api/devices playback_outputs array."""
        try:
            return {
                LoopbackJsonKeys.ID: self.m_endpoint_id,
                LoopbackJsonKeys.NAME: self.m_name,
                LoopbackJsonKeys.SAMPLE_RATE: self.m_sample_rate,
                LoopbackJsonKeys.CHANNELS: self.m_channels,
                LoopbackJsonKeys.IS_DEFAULT: self.m_is_default,
            }
        except Exception:
            return {}
        finally:
            pass
