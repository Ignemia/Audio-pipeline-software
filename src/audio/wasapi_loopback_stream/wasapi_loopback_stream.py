"""Concrete shared-mode WASAPI loopback capture stream with event wakeups and QPC timing."""

import contextlib
import ctypes
import sys
import time

import numpy as np

from src.audio.com_guard_constants import ComGuardConstants
from src.audio.i_loopback_stream import ILoopbackStream
from src.audio.loopback_packet import LoopbackPacket
from src.audio.wasapi_com_vtable_caller import WasapiComVtableCaller
from src.audio.wasapi_guid_struct import WasapiGuidStruct
from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.audio.wasapi_loopback_stream.dsp import Audio_Decode_Loopback_Bytes
from src.audio.wasapi_loopback_stream.utils import (
    Audio_Activate_Audio_Client,
    Audio_Drain_Capture_Packets,
    Audio_Init_Event_Or_Polling_Client,
    Audio_Parse_Wave_Format,
    Audio_Query_Period_Frames,
    Audio_Resolve_Device_Ptr,
)
from src.audio.wasapi_silent_render_keeper import WasapiSilentRenderKeeper
from src.audio.windows_com_apartment_scope import WindowsComApartmentScope
from src.dsp_core import DspBaseConstants, ServiceResult


class WasapiLoopbackStream(ILoopbackStream):
    """Shared-mode WASAPI loopback capture stream with event wakeups and silent keeper."""

    def __init__(self, endpoint_id: str = WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID) -> None:
        """Bind stream instance to render endpoint ID without opening hardware yet."""
        try:
            self.__m_endpoint_id: str = (
                endpoint_id or WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID
            )
            self.m_sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE
            self.__m_channels: int = WasapiLoopbackConstants.FALLBACK_CHANNELS
            self.__m_bits_per_sample: int = WasapiLoopbackConstants.BITS_32
            self.__m_block_align: int = WasapiLoopbackConstants.DEFAULT_BLOCK_ALIGN
            self.__m_is_float: bool = True
            self.__m_period_frames: int = 0
            self.__m_audio_client: ctypes.c_void_p | None = None
            self.__m_capture_client: ctypes.c_void_p | None = None
            self.__m_event_handle: ctypes.c_void_p | None = None
            self.__m_event_driven: bool = False
            self.__m_silent_keeper: WasapiSilentRenderKeeper | None = None
            self.__m_started: bool = False
        except Exception as exc:
            raise RuntimeError(f"Failed initializing WasapiLoopbackStream: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_DecodePcmBytes(
        raw: bytes,
        frames: int,
        channels: int,
        bits_per_sample: int,
        is_float: bool,
    ) -> np.ndarray:
        """Decode raw interleaved PCM/float bytes into normalized mono float32 frames."""
        try:
            return Audio_Decode_Loopback_Bytes(raw, frames, channels, bits_per_sample, is_float)
        except Exception:
            return np.zeros(0, dtype=np.float32)
        finally:
            pass

    def __m_close_event_handle(self) -> bool:
        """Close owned Win32 event handle safely if allocated."""
        try:
            if self.__m_event_handle is not None and getattr(self.__m_event_handle, "value", None):
                with contextlib.suppress(Exception):
                    ctypes.windll.kernel32.CloseHandle(self.__m_event_handle)
            self.__m_event_handle = None
            self.__m_event_driven = False
            return True
        except Exception:
            self.__m_event_handle = None
            self.__m_event_driven = False
            return False
        finally:
            pass

    def m_open(self) -> ServiceResult[bool]:
        """Initialize shared-mode WASAPI loopback with fallback and QPC period probe."""
        try:
            if sys.platform != ComGuardConstants.PLATFORM_WIN32:
                return ServiceResult.s_Err(
                    WasapiLoopbackConstants.MSG_LOOPBACK_NON_WIN, data=False
                )
            with WindowsComApartmentScope():
                dev_ptr: ctypes.c_void_p | None = None
                fmt_ptr = ctypes.c_void_p()
                enum_ptr: ctypes.c_void_p | None = None
                try:
                    enum_res = WasapiComVtableCaller.s_CreateDeviceEnumerator()
                    enum_ptr = enum_res.m_get_data()
                    if enum_res.m_is_err() or enum_ptr is None:
                        return ServiceResult.s_Err(enum_res.m_get_message(), data=False)

                    dev_ptr = Audio_Resolve_Device_Ptr(enum_ptr, self.__m_endpoint_id)
                    if dev_ptr is None:
                        return ServiceResult.s_Err(
                            WasapiLoopbackConstants.MSG_OPEN_ENDPOINT_FAIL, data=False
                        )

                    client_ptr = Audio_Activate_Audio_Client(dev_ptr)
                    if client_ptr is None:
                        return ServiceResult.s_Err(
                            WasapiLoopbackConstants.MSG_ACTIVATE_CLIENT_FAIL, data=False
                        )

                    hr_fmt = WasapiComVtableCaller.s_CallHr(
                        client_ptr,
                        WasapiLoopbackConstants.SLOT_AC_GET_MIX_FORMAT,
                        [ctypes.POINTER(ctypes.c_void_p)],
                        [ctypes.byref(fmt_ptr)],
                    )
                    if hr_fmt < 0 or not fmt_ptr.value:
                        WasapiComVtableCaller.s_ReleaseCom(client_ptr)
                        return ServiceResult.s_Err(
                            WasapiLoopbackConstants.MSG_READ_MIX_FMT_FAIL, data=False
                        )

                    (
                        self.m_sample_rate,
                        self.__m_channels,
                        self.__m_bits_per_sample,
                        self.__m_block_align,
                        self.__m_is_float,
                    ) = Audio_Parse_Wave_Format(fmt_ptr)
                    self.__m_period_frames = Audio_Query_Period_Frames(
                        client_ptr, self.m_sample_rate
                    )

                    init_client, ev_handle, ev_driven, init_hr = (
                        Audio_Init_Event_Or_Polling_Client(dev_ptr, client_ptr, fmt_ptr)
                    )
                    if init_client is None:
                        msg = (
                            WasapiLoopbackConstants.MSG_ACTIVATE_CLIENT_FAIL
                            if init_hr == -1
                            else (
                                "IAudioClient::Initialize loopback failed: "
                                f"0x{init_hr & 0xFFFFFFFF:08X}"
                            )
                        )
                        return ServiceResult.s_Err(msg, data=False)

                    self.__m_audio_client = init_client
                    self.__m_event_handle = ev_handle
                    self.__m_event_driven = ev_driven

                    cap_ptr = ctypes.c_void_p()
                    iid_cap = WasapiGuidStruct.s_FromUuidStr(
                        WasapiLoopbackConstants.IID_IAUDIO_CAPTURE_CLIENT
                    )
                    hr_svc = WasapiComVtableCaller.s_CallHr(
                        init_client,
                        WasapiLoopbackConstants.SLOT_AC_GET_SERVICE,
                        [ctypes.POINTER(WasapiGuidStruct), ctypes.POINTER(ctypes.c_void_p)],
                        [ctypes.byref(iid_cap), ctypes.byref(cap_ptr)],
                    )
                    if hr_svc < 0 or not cap_ptr.value:
                        self.m_close()
                        return ServiceResult.s_Err(
                            WasapiLoopbackConstants.MSG_GET_CAPTURE_SVC_FAIL, data=False
                        )
                    self.__m_capture_client = cap_ptr
                    return ServiceResult.s_Ok(True, WasapiLoopbackConstants.MSG_LOOPBACK_OPENED)
                finally:
                    if fmt_ptr.value:
                        with contextlib.suppress(Exception):
                            ctypes.windll.ole32.CoTaskMemFree(fmt_ptr)
                    WasapiComVtableCaller.s_ReleaseCom(dev_ptr)
                    WasapiComVtableCaller.s_ReleaseCom(enum_ptr)
        except Exception as exc:
            self.m_close()
            return ServiceResult.s_Err(f"WASAPI loopback open error: {exc}", data=False)
        finally:
            pass

    def m_start(self) -> bool:
        """Start IAudioClient capture and companion silent render keeper."""
        try:
            if self.__m_audio_client is None or self.__m_started:
                return False
            with WindowsComApartmentScope():
                hr = WasapiComVtableCaller.s_CallHr(
                    self.__m_audio_client,
                    WasapiLoopbackConstants.SLOT_AC_START,
                    [],
                    [],
                )
                self.__m_started = hr >= 0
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
                WasapiComVtableCaller.s_CallHr(
                    self.__m_audio_client,
                    WasapiLoopbackConstants.SLOT_AC_STOP,
                    [],
                    [],
                )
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
            return self.m_sample_rate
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

    def m_wait_for_packet(
        self, timeout_ms: int = WasapiLoopbackConstants.EVENT_WAIT_TIMEOUT_MS
    ) -> bool:
        """Wait for next event-driven packet signal and keep silent render clock topped up."""
        try:
            if self.__m_silent_keeper is not None:
                self.__m_silent_keeper.m_pump_silence()
            if (
                not self.__m_event_driven
                or self.__m_event_handle is None
                or not getattr(self.__m_event_handle, "value", None)
            ):
                return False
            wait_res = int(
                ctypes.windll.kernel32.WaitForSingleObject(
                    self.__m_event_handle,
                    max(1, timeout_ms),
                )
            )
            if self.__m_silent_keeper is not None:
                self.__m_silent_keeper.m_pump_silence()
            return wait_res == WasapiLoopbackConstants.WAIT_OBJECT_0
        except Exception:
            return False
        finally:
            pass

    def m_read_packet(self, max_frames: int) -> LoopbackPacket:
        """Pull queued WASAPI loopback packets up to max_frames with QPC metadata."""
        try:
            if self.__m_silent_keeper is not None:
                self.__m_silent_keeper.m_pump_silence()
            if self.__m_capture_client is None or not self.__m_started:
                return LoopbackPacket(
                    samples=np.zeros(0, dtype=np.float32),
                    is_silent=True,
                    arrival_s=time.perf_counter(),
                )
            with WindowsComApartmentScope():
                return Audio_Drain_Capture_Packets(
                    self.__m_capture_client,
                    max_frames,
                    self.__m_block_align,
                    self.__m_channels,
                    self.__m_bits_per_sample,
                    self.__m_is_float,
                )
        except Exception:
            return LoopbackPacket(
                samples=np.zeros(0, dtype=np.float32),
                is_silent=True,
                arrival_s=time.perf_counter(),
            )
        finally:
            pass

    def m_read_packet_frames(self, max_frames: int) -> tuple[np.ndarray, bool]:
        """Pull queued WASAPI loopback packets up to max_frames without blocking."""
        try:
            pkt = self.m_read_packet(max_frames)
            return (pkt.m_samples, pkt.m_is_silent)
        except Exception:
            return (np.zeros(0, dtype=np.float32), True)
        finally:
            pass
