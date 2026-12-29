"""Speakers the test can unplug, block or make the Windows default."""

from src.audio import ILoopbackStream, ILoopbackStreamFactory, LoopbackDeviceInfo
from src.dsp_core import ServiceResult
from tests.support.scripted_loopback_stream import ScriptedLoopbackStream


class ScriptedLoopbackFactory(ILoopbackStreamFactory):
    """Two real speakers and a virtual cable; every open makes a new stream."""

    HEADSET: str = "{headset}"
    SPEAKERS: str = "{speakers}"
    CABLE: str = "{cable}"
    NAMES: dict[str, str] = {
        HEADSET: "Headset",
        SPEAKERS: "Desk Speakers",
        CABLE: "CABLE Input (VB-Audio Virtual Cable)",
    }

    def __init__(self, period_frames: int = 480, is_event_driven: bool = False) -> None:
        """Start with the headset as the default speaker and everything working."""
        try:
            self.m_is_plugged_in: bool = True
            self.m_can_start: bool = True
            self.m_sample_rate: int = 48000
            self.m_default_id: str = ScriptedLoopbackFactory.HEADSET
            self.m_streams: list[ScriptedLoopbackStream] = []
            self.m_default_asks: int = 0  # how often somebody asked for the default speaker
            self.__m_period_frames: int = period_frames
            self.__m_is_event_driven: bool = is_event_driven
        except Exception:
            raise
        finally:
            pass

    def m_list_render_devices(self) -> ServiceResult[list[LoopbackDeviceInfo]]:
        """List the speakers and mark the default one."""
        try:
            self.m_default_asks += 1
            return ServiceResult.s_Ok(
                [
                    LoopbackDeviceInfo(
                        speaker_id, name, m_is_default=speaker_id == self.m_default_id
                    )
                    for speaker_id, name in ScriptedLoopbackFactory.NAMES.items()
                ]
            )
        except Exception:
            raise
        finally:
            pass

    def m_get_default_endpoint_id(self) -> str:
        """Return the current default speaker."""
        try:
            self.m_default_asks += 1
            return self.m_default_id
        except Exception:
            raise
        finally:
            pass

    def m_open_loopback(self, endpoint_id: str) -> ServiceResult[ILoopbackStream]:
        """Open a new stream, or fail while the speaker is unplugged."""
        try:
            _ = endpoint_id
            if not self.m_is_plugged_in:
                return ServiceResult.s_Err("speaker is unplugged")
            stream = ScriptedLoopbackStream(
                self.__m_period_frames,
                self.m_can_start,
                self.m_sample_rate,
                self.__m_is_event_driven,
            )
            self.m_streams.append(stream)
            return ServiceResult.s_Ok(stream)
        except Exception:
            raise
        finally:
            pass
