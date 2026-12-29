"""Concrete shared-mode WASAPI loopback capture stream with event wakeups and QPC timing."""

import ctypes
import sys

from src.audio.i_loopback_stream import ILoopbackStream
from src.audio.loopback_packet import LoopbackPacket
from src.audio.wasapi_audio_client import WasapiAudioClient
from src.audio.wasapi_com_vtable_caller import WasapiComVtableCaller
from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.audio.wasapi_loopback_stream.utils import (
    Audio_Drain_Capture_Packets,
    Audio_Init_Event_Or_Polling_Client,
    Audio_Query_Period_Frames,
)
from src.audio.wasapi_mix_format import WasapiMixFormat
from src.audio.wasapi_render_endpoint import WasapiRenderEndpoint
from src.audio.wasapi_silent_render_keeper import WasapiSilentRenderKeeper
from src.dsp_core import DspBaseConstants, ServiceResult
from src.win32 import ComTaskMemory, NamedEvent, WindowsComApartmentScope


class WasapiLoopbackStream(ILoopbackStream):
    """Shared-mode WASAPI loopback capture stream with event wakeups and silent keeper."""

    def __init__(self, endpoint_id: str = WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID) -> None:
        """Bind stream instance to render endpoint ID without opening hardware yet."""
        try:
            self.__m_endpoint_id: str = endpoint_id
            self.__m_format: WasapiMixFormat | None = None
            self.__m_period_frames: int = 0
            self.__m_audio_client: ctypes.c_void_p | None = None
            self.__m_capture_client: ctypes.c_void_p | None = None
            self.__m_wake_up: NamedEvent | None = None
            self.__m_event_driven: bool = False
            self.__m_silent_keeper: WasapiSilentRenderKeeper | None = None
            self.__m_started: bool = False
        except Exception as exc:
            raise RuntimeError(f"Failed initializing WasapiLoopbackStream: {exc}") from exc
        finally:
            pass

    def __m_close_event_handle(self) -> bool:
        """Close owned Win32 event handle safely if allocated."""
        try:
            if self.__m_wake_up is not None:
                self.__m_wake_up.m_close()
            self.__m_wake_up = None
            self.__m_event_driven = False
            return True
        except Exception:
            self.__m_wake_up = None
            self.__m_event_driven = False
            return False
        finally:
            pass

    def m_open(self) -> ServiceResult[bool]:
        """Open the speaker for shared-mode loopback; the error names the call that failed."""
        try:
            if sys.platform != "win32":
                return ServiceResult.s_Err(
                    WasapiLoopbackConstants.MSG_LOOPBACK_NON_WIN, data=False
                )
            with WindowsComApartmentScope():
                found = WasapiRenderEndpoint.s_Open(self.__m_endpoint_id)
                endpoint = found.m_get_data()
                if found.m_is_err() or endpoint is None:
                    return ServiceResult.s_Err(found.m_get_message(), data=False)
                try:
                    opened = self.__m_open_clients(endpoint)
                finally:
                    endpoint.m_release()
                if opened.m_is_err():
                    self.m_close()
                return opened
        except Exception as exc:
            self.m_close()
            return ServiceResult.s_Err(f"WASAPI loopback open error: {exc}", data=False)
        finally:
            pass

    def __m_open_clients(self, endpoint: WasapiRenderEndpoint) -> ServiceResult[bool]:
        """Read format and period, then set up the audio client and its capture client."""
        format_pointer: ctypes.c_void_p | None = None
        client: ctypes.c_void_p | None = None
        try:
            client = endpoint.m_activate_client()
            if client is None:
                return ServiceResult.s_Err(
                    WasapiLoopbackConstants.MSG_ACTIVATE_CLIENT_FAIL, data=False
                )
            format_pointer = WasapiAudioClient.s_GetMixFormat(client)
            if format_pointer is None:
                return ServiceResult.s_Err(
                    WasapiLoopbackConstants.MSG_READ_MIX_FMT_FAIL, data=False
                )
            self.__m_format = WasapiMixFormat.s_Read(format_pointer)
            if not self.__m_format.m_is_supported():
                return ServiceResult.s_Err(
                    WasapiLoopbackConstants.MSG_FORMAT_UNKNOWN.format(
                        bits=self.__m_format.m_bits_per_sample,
                        kind="float" if self.__m_format.m_is_float else "PCM",
                    ),
                    data=False,
                )
            self.__m_period_frames = Audio_Query_Period_Frames(
                client, self.__m_format.m_sample_rate
            )
            first_client, client = client, None  # released by the set-up when it fails
            prepared = Audio_Init_Event_Or_Polling_Client(endpoint, first_client, format_pointer)
            handles = prepared.m_get_data()
            if prepared.m_is_err() or handles is None:
                return ServiceResult.s_Err(prepared.m_get_message(), data=False)
            self.__m_audio_client = handles.m_client
            self.__m_wake_up = handles.m_event
            self.__m_event_driven = handles.m_event is not None
            self.__m_capture_client = WasapiAudioClient.s_GetService(
                handles.m_client, WasapiLoopbackConstants.IID_IAUDIO_CAPTURE_CLIENT
            )
            if self.__m_capture_client is None:
                return ServiceResult.s_Err(
                    WasapiLoopbackConstants.MSG_GET_CAPTURE_SVC_FAIL, data=False
                )
            return ServiceResult.s_Ok(True, WasapiLoopbackConstants.MSG_LOOPBACK_OPENED)
        except Exception as exc:
            return ServiceResult.s_Err(f"WASAPI loopback open error: {exc}", data=False)
        finally:
            ComTaskMemory.s_Free(format_pointer)
            WasapiComVtableCaller.s_ReleaseCom(client)

    def m_start(self) -> bool:
        """Start IAudioClient capture and companion silent render keeper."""
        try:
            if self.__m_audio_client is None or self.__m_started:
                return False
            with WindowsComApartmentScope():
                self.__m_started = WasapiAudioClient.s_Start(self.__m_audio_client) >= 0
            if self.__m_started:
                keeper = WasapiSilentRenderKeeper(endpoint_id=self.__m_endpoint_id)
                keeper_res = keeper.m_start()
                if keeper_res.m_is_ok():
                    self.__m_silent_keeper = keeper
                else:
                    keeper.m_stop()
                    self.__m_silent_keeper = None
            return self.__m_started
        except Exception:
            self.__m_started = False
            return False
        finally:
            pass

    def m_stop(self) -> bool:
        """Stop IAudioClient capture and silent render keeper."""
        try:
            if self.__m_silent_keeper is not None:
                self.__m_silent_keeper.m_stop()
                self.__m_silent_keeper = None
            if self.__m_audio_client is None or not self.__m_started:
                return False
            with WindowsComApartmentScope():
                WasapiAudioClient.s_Stop(self.__m_audio_client)
                self.__m_started = False
                return True
        except Exception:
            self.__m_started = False
            return False
        finally:
            pass

    def m_close(self) -> bool:
        """Stop and release all Core Audio COM handles, silent keeper, and OS event handle."""
        try:
            self.m_stop()
            with WindowsComApartmentScope():
                WasapiComVtableCaller.s_ReleaseCom(self.__m_capture_client)
                WasapiComVtableCaller.s_ReleaseCom(self.__m_audio_client)
            self.__m_capture_client = None
            self.__m_audio_client = None
            self.__m_close_event_handle()
            return True
        except Exception:
            self.__m_capture_client = None
            self.__m_audio_client = None
            return False
        finally:
            pass

    def m_get_native_sample_rate(self) -> int:
        """Return native playback endpoint mix sample rate."""
        try:
            if self.__m_format is None:
                return DspBaseConstants.DEFAULT_SAMPLE_RATE
            return self.__m_format.m_sample_rate
        except Exception:
            return DspBaseConstants.DEFAULT_SAMPLE_RATE
        finally:
            pass

    def m_get_device_period_frames(self) -> int:
        """Return queried hardware mix period in source frames."""
        try:
            return self.__m_period_frames
        except Exception:
            return 0
        finally:
            pass

    def m_is_event_driven(self) -> bool:
        """Return True when WAIT_OBJECT_0 event signaling is active."""
        try:
            return self.__m_event_driven
        except Exception:
            return False
        finally:
            pass

    def m_is_silent_keeper_active(self) -> bool:
        """Return True while companion silent render keeper is feeding zero buffers."""
        try:
            return self.__m_silent_keeper is not None and self.__m_silent_keeper.m_is_active()
        except Exception:
            return False
        finally:
            pass

    def m_keep_speakers_awake(self) -> bool:
        """Write silence to the speakers so that their clock, and the capture, keep running."""
        try:
            keeper = self.__m_silent_keeper
            return keeper is not None and keeper.m_pump_silence()
        except Exception:
            return False
        finally:
            pass

    def m_wait_for_packet(
        self, timeout_ms: int = WasapiLoopbackConstants.EVENT_WAIT_TIMEOUT_MS
    ) -> bool:
        """Wait for the next event-driven packet signal."""
        try:
            if not self.__m_event_driven or self.__m_wake_up is None:
                return False
            return self.__m_wake_up.m_wait(max(1, timeout_ms)) == NamedEvent.WAIT_SIGNALLED
        except Exception:
            return False
        finally:
            pass

    def m_read_packet(self, max_frames: int) -> LoopbackPacket:
        """Pull queued WASAPI loopback packets up to max_frames with QPC metadata."""
        try:
            mix_format = self.__m_format
            if self.__m_capture_client is None or mix_format is None or not self.__m_started:
                return LoopbackPacket.s_Empty(is_error=True)
            with WindowsComApartmentScope():
                return Audio_Drain_Capture_Packets(
                    self.__m_capture_client, max_frames, mix_format
                )
        except Exception:
            return LoopbackPacket.s_Empty(is_error=True)
        finally:
            pass
