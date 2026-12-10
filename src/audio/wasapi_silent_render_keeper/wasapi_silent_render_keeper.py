"""Companion shared-mode render stream submitting AUDCLNT_BUFFERFLAGS_SILENT frames."""

import ctypes
import sys

from src.audio.com_guard_constants import ComGuardConstants
from src.audio.wasapi_com_vtable_caller import WasapiComVtableCaller
from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.audio.wasapi_silent_render_keeper.utils import Audio_Resolve_Render_Client
from src.audio.windows_com_apartment_scope import WindowsComApartmentScope
from src.dsp_core import ServiceResult


class WasapiSilentRenderKeeper:
    """Companion render stream keeping hardware clock ticks alive during speaker silence."""

    def __init__(self, endpoint_id: str = WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID) -> None:
        """Bind companion keeper to a render endpoint ID or OS default endpoint."""
        try:
            self.__m_endpoint_id: str = (
                endpoint_id or WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID
            )
            self.__m_audio_client: ctypes.c_void_p | None = None
            self.__m_render_client: ctypes.c_void_p | None = None
            self.__m_buffer_frames: int = 0
            self.__m_active: bool = False
        except Exception as exc:
            raise RuntimeError(f"Failed initializing WasapiSilentRenderKeeper: {exc}") from exc
        finally:
            pass

    def m_is_active(self) -> bool:
        """Return True when companion silent render stream is running cleanly."""
        try:
            return self.__m_active
        except Exception:
            return False
        finally:
            pass

    def m_start(self) -> ServiceResult[bool]:
        """Initialize and start shared-mode silent render client on target render endpoint."""
        try:
            if sys.platform != ComGuardConstants.PLATFORM_WIN32:
                return ServiceResult.s_Err(
                    WasapiLoopbackConstants.MSG_SILENT_KEEPER_UNAVAIL, data=False
                )
            if self.__m_active:
                return ServiceResult.s_Ok(True, WasapiLoopbackConstants.MSG_SILENT_KEEPER_STARTED)

            with WindowsComApartmentScope():
                enum_ptr: ctypes.c_void_p | None = None
                try:
                    enum_res = WasapiComVtableCaller.s_CreateDeviceEnumerator()
                    enum_ptr = enum_res.m_get_data()
                    if enum_res.m_is_err() or enum_ptr is None:
                        return ServiceResult.s_Err(
                            WasapiLoopbackConstants.MSG_SILENT_KEEPER_UNAVAIL, data=False
                        )
                    client_ptr, render_ptr, buf_frames = Audio_Resolve_Render_Client(
                        enum_ptr, self.__m_endpoint_id
                    )
                    if client_ptr is None or render_ptr is None or buf_frames <= 0:
                        return ServiceResult.s_Err(
                            WasapiLoopbackConstants.MSG_SILENT_KEEPER_UNAVAIL, data=False
                        )
                    self.__m_audio_client = client_ptr
                    self.__m_render_client = render_ptr
                    self.__m_buffer_frames = buf_frames
                    self.__m_active = True
                    self.m_pump_silence()
                    hr_start = WasapiComVtableCaller.s_CallHr(
                        client_ptr,
                        WasapiLoopbackConstants.SLOT_AC_START,
                        [],
                        [],
                    )
                    if hr_start < 0:
                        self.m_stop()
                        return ServiceResult.s_Err(
                            WasapiLoopbackConstants.MSG_SILENT_KEEPER_UNAVAIL, data=False
                        )
                    return ServiceResult.s_Ok(
                        True, WasapiLoopbackConstants.MSG_SILENT_KEEPER_STARTED
                    )
                finally:
                    WasapiComVtableCaller.s_ReleaseCom(enum_ptr)
        except Exception:
            self.m_stop()
            return ServiceResult.s_Err(
                WasapiLoopbackConstants.MSG_SILENT_KEEPER_UNAVAIL, data=False
            )
        finally:
            pass

    def m_pump_silence(self) -> bool:
        """Top up render buffer with zero-cost AUDCLNT_BUFFERFLAGS_SILENT frames."""
        try:
            if (
                not self.__m_active
                or self.__m_audio_client is None
                or self.__m_render_client is None
            ):
                return False
            with WindowsComApartmentScope():
                padding = ctypes.c_uint32(0)
                hr_pad = WasapiComVtableCaller.s_CallHr(
                    self.__m_audio_client,
                    WasapiLoopbackConstants.SLOT_AC_GET_CURRENT_PADDING,
                    [ctypes.POINTER(ctypes.c_uint32)],
                    [ctypes.byref(padding)],
                )
                if hr_pad < 0:
                    return False
                avail = self.__m_buffer_frames - padding.value
                if avail <= 0:
                    return True
                data_ptr = ctypes.c_void_p()
                hr_get = WasapiComVtableCaller.s_CallHr(
                    self.__m_render_client,
                    WasapiLoopbackConstants.SLOT_ARC_GET_BUFFER,
                    [ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p)],
                    [avail, ctypes.byref(data_ptr)],
                )
                if hr_get < 0:
                    return False
                WasapiComVtableCaller.s_CallHr(
                    self.__m_render_client,
                    WasapiLoopbackConstants.SLOT_ARC_RELEASE_BUFFER,
                    [ctypes.c_uint32, ctypes.c_uint32],
                    [avail, WasapiLoopbackConstants.AUDCLNT_BUFFERFLAGS_SILENT],
                )
                return True
        except Exception:
            return False
        finally:
            pass

    def m_stop(self) -> bool:
        """Stop silent render stream and release COM pointers cleanly."""
        try:
            self.__m_active = False
            if self.__m_audio_client is None and self.__m_render_client is None:
                return True
            with WindowsComApartmentScope():
                if self.__m_audio_client is not None:
                    WasapiComVtableCaller.s_CallHr(
                        self.__m_audio_client,
                        WasapiLoopbackConstants.SLOT_AC_STOP,
                        [],
                        [],
                    )
                WasapiComVtableCaller.s_ReleaseCom(self.__m_render_client)
                WasapiComVtableCaller.s_ReleaseCom(self.__m_audio_client)
            self.__m_render_client = None
            self.__m_audio_client = None
            self.__m_buffer_frames = 0
            return True
        except Exception:
            self.__m_render_client = None
            self.__m_audio_client = None
            return False
        finally:
            pass

