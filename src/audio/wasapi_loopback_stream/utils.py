"""COM activation and packet drain helpers for WasapiLoopbackStream."""

import ctypes
import time

import numpy as np

from src.audio.loopback_client_handles import LoopbackClientHandles
from src.audio.loopback_packet import LoopbackPacket
from src.audio.wasapi_audio_client import WasapiAudioClient
from src.audio.wasapi_com_vtable_caller import WasapiComVtableCaller
from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.audio.wasapi_loopback_stream.dsp import Audio_Decode_Loopback_Bytes
from src.audio.wasapi_mix_format import WasapiMixFormat
from src.audio.wasapi_render_endpoint import WasapiRenderEndpoint
from src.dsp_core import ServiceResult, TimeUnitConstants
from src.win32 import NamedEvent


def Audio_Query_Period_Frames(client_ptr: ctypes.c_void_p, sample_rate: int) -> int:
    """Query IAudioClient::GetDevicePeriod in source frames; 10 ms when Windows has no answer."""
    period_s = WasapiLoopbackConstants.DEFAULT_PERIOD_MS / TimeUnitConstants.MS_PER_SEC
    try:
        def_hns = ctypes.c_int64(0)
        min_hns = ctypes.c_int64(0)
        hr_p = WasapiComVtableCaller.s_CallHr(
            client_ptr,
            WasapiLoopbackConstants.SLOT_AC_GET_DEVICE_PERIOD,
            [ctypes.POINTER(ctypes.c_int64), ctypes.POINTER(ctypes.c_int64)],
            [ctypes.byref(def_hns), ctypes.byref(min_hns)],
        )
        if hr_p >= 0 and def_hns.value > 0:
            period_s = float(def_hns.value) / WasapiLoopbackConstants.HNS_PER_SEC
        return max(WasapiLoopbackConstants.MIN_PERIOD_FRAMES, round(period_s * sample_rate))
    except Exception:
        return max(WasapiLoopbackConstants.MIN_PERIOD_FRAMES, round(period_s * sample_rate))
    finally:
        pass


def Audio_Init_Event_Or_Polling_Client(
    endpoint: WasapiRenderEndpoint,
    initial_client: ctypes.c_void_p,
    fmt_ptr: ctypes.c_void_p,
) -> ServiceResult[LoopbackClientHandles]:
    """Initialize loopback IAudioClient in event-driven mode with polling fallback."""
    try:
        ev_flags = (
            WasapiLoopbackConstants.AUDCLNT_STREAMFLAGS_LOOPBACK
            | WasapiLoopbackConstants.AUDCLNT_STREAMFLAGS_EVENTCALLBACK
        )
        hr_init = WasapiAudioClient.s_Initialize(
            initial_client, ev_flags, WasapiLoopbackConstants.BUFFER_DURATION_HNS, fmt_ptr
        )
        if hr_init >= 0:
            wake_up = NamedEvent(create=True)
            if wake_up.m_is_open():
                hr_ev = WasapiComVtableCaller.s_CallHr(
                    initial_client,
                    WasapiLoopbackConstants.SLOT_AC_SET_EVENT_HANDLE,
                    [ctypes.c_void_p],
                    [wake_up.m_get_handle()],
                )
                if hr_ev >= 0:
                    return ServiceResult.s_Ok(LoopbackClientHandles(initial_client, wake_up))
                wake_up.m_close()

        WasapiComVtableCaller.s_ReleaseCom(initial_client)
        fallback_client = endpoint.m_activate_client()
        if fallback_client is None:
            return ServiceResult.s_Err(WasapiLoopbackConstants.MSG_ACTIVATE_CLIENT_FAIL)
        hr_fb = WasapiAudioClient.s_Initialize(
            fallback_client,
            WasapiLoopbackConstants.AUDCLNT_STREAMFLAGS_LOOPBACK,
            WasapiLoopbackConstants.BUFFER_DURATION_HNS,
            fmt_ptr,
        )
        if hr_fb < 0:
            WasapiComVtableCaller.s_ReleaseCom(fallback_client)
            return ServiceResult.s_Err(
                WasapiLoopbackConstants.MSG_INITIALIZE_FAIL.format(
                    code=WasapiComVtableCaller.s_FormatHresult(hr_fb)
                )
            )
        return ServiceResult.s_Ok(LoopbackClientHandles(fallback_client))
    except Exception as exc:
        return ServiceResult.s_Err(
            WasapiLoopbackConstants.MSG_CLIENT_SETUP_FAIL.format(error=exc)
        )
    finally:
        pass


def Audio_Resolve_Packet_Qpc_Ns(flags: int, qpc_position: int) -> int:
    """Return the capture time of a packet in ns; 0 when Windows marks it as invalid.

    A packet without a time is stamped with its arrival time instead.
    """
    try:
        if flags & WasapiLoopbackConstants.AUDCLNT_BUFFERFLAGS_TIMESTAMP_ERROR:
            return 0
        return qpc_position * WasapiLoopbackConstants.HNS_TO_NS
    except Exception:
        return 0
    finally:
        pass


def Audio_Query_Next_Packet_Frames(capture_client: ctypes.c_void_p) -> tuple[int, int]:
    """Return (HRESULT, frames) of IAudioCaptureClient::GetNextPacketSize."""
    try:
        packet_frames = ctypes.c_uint32(0)
        hr_next = WasapiComVtableCaller.s_CallHr(
            capture_client,
            WasapiLoopbackConstants.SLOT_ACC_GET_NEXT_PACKET,
            [ctypes.POINTER(ctypes.c_uint32)],
            [ctypes.byref(packet_frames)],
        )
        return (hr_next, packet_frames.value)
    except Exception:
        return (-1, 0)
    finally:
        pass


def Audio_Read_Capture_Packet(
    capture_client: ctypes.c_void_p,
    mix_format: WasapiMixFormat,
) -> LoopbackPacket:
    """Take one queued packet out of IAudioCaptureClient and give its buffer back."""
    try:
        data_ptr = ctypes.c_void_p()
        frames_read = ctypes.c_uint32(0)
        flags = ctypes.c_uint32(0)
        dev_pos = ctypes.c_uint64(0)
        qpc_pos = ctypes.c_uint64(0)
        hr_get = WasapiComVtableCaller.s_CallHr(
            capture_client,
            WasapiLoopbackConstants.SLOT_ACC_GET_BUFFER,
            [
                ctypes.POINTER(ctypes.c_void_p),
                ctypes.POINTER(ctypes.c_uint32),
                ctypes.POINTER(ctypes.c_uint32),
                ctypes.POINTER(ctypes.c_uint64),
                ctypes.POINTER(ctypes.c_uint64),
            ],
            [
                ctypes.byref(data_ptr),
                ctypes.byref(frames_read),
                ctypes.byref(flags),
                ctypes.byref(dev_pos),
                ctypes.byref(qpc_pos),
            ],
        )
        if hr_get < 0:
            return LoopbackPacket.s_Empty(is_error=True)
        n_frames = frames_read.value
        pkt_flags = flags.value
        try:
            samples = np.zeros(0, dtype=np.float32)
            is_silent = True
            if n_frames > 0 and pkt_flags & WasapiLoopbackConstants.AUDCLNT_BUFFERFLAGS_SILENT:
                samples = np.zeros(n_frames, dtype=np.float32)
            elif n_frames > 0 and data_ptr.value:
                raw = ctypes.string_at(data_ptr.value, n_frames * mix_format.m_block_align)
                samples = Audio_Decode_Loopback_Bytes(raw, n_frames, mix_format)
                is_silent = False
            return LoopbackPacket(
                m_samples=samples,
                m_is_silent=is_silent,
                m_is_discontinuity=bool(
                    pkt_flags & WasapiLoopbackConstants.AUDCLNT_BUFFERFLAGS_DATA_DISCONTINUITY
                ),
                m_qpc_ns=Audio_Resolve_Packet_Qpc_Ns(pkt_flags, qpc_pos.value),
            )
        finally:
            WasapiComVtableCaller.s_CallHr(
                capture_client,
                WasapiLoopbackConstants.SLOT_ACC_RELEASE_BUFFER,
                [ctypes.c_uint32],
                [n_frames],
            )
    except Exception:
        return LoopbackPacket.s_Empty(is_error=True)
    finally:
        pass


def Audio_Drain_Capture_Packets(
    capture_client: ctypes.c_void_p,
    max_frames: int,
    mix_format: WasapiMixFormat,
) -> LoopbackPacket:
    """Drain queued IAudioCaptureClient packets into one merged LoopbackPacket."""
    try:
        hr_next, queued_frames = Audio_Query_Next_Packet_Frames(capture_client)
        if hr_next < 0 or queued_frames == 0:
            return LoopbackPacket.s_Empty(is_error=hr_next < 0)

        sounding: list[LoopbackPacket] = []  # packets that carry frames
        collected = 0
        any_discontinuity = False
        read_failed = False

        while queued_frames > 0 and collected < max_frames:
            packet = Audio_Read_Capture_Packet(capture_client, mix_format)
            if packet.m_is_error:
                read_failed = True
                break
            any_discontinuity = any_discontinuity or packet.m_is_discontinuity
            if packet.m_frame_count() > 0:
                sounding.append(packet)
                collected += packet.m_frame_count()
            _hr_next, queued_frames = Audio_Query_Next_Packet_Frames(capture_client)

        if not sounding:
            return LoopbackPacket.s_Empty(
                is_error=read_failed, is_discontinuity=any_discontinuity
            )
        chunks = [packet.m_samples for packet in sounding]
        return LoopbackPacket(
            m_samples=chunks[0] if len(chunks) == 1 else np.concatenate(chunks),
            m_is_silent=all(packet.m_is_silent for packet in sounding),
            m_is_discontinuity=any_discontinuity,
            m_qpc_ns=sounding[0].m_qpc_ns,
            m_arrival_s=time.perf_counter(),
        )
    except Exception:
        return LoopbackPacket.s_Empty(is_error=True)
    finally:
        pass
