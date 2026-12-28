"""COM format inspection, activation, and packet drain helpers for WasapiLoopbackStream."""

import contextlib
import ctypes
import time

import numpy as np

from src.audio.loopback_client_handles import LoopbackClientHandles
from src.audio.loopback_packet import LoopbackPacket
from src.audio.wasapi_com_vtable_caller import WasapiComVtableCaller
from src.audio.wasapi_loopback_constants import WasapiLoopbackConstants
from src.audio.wasapi_loopback_stream.dsp import Audio_Decode_Loopback_Bytes
from src.audio.wave_format_ex_struct import WaveFormatExStruct
from src.audio.wave_format_extensible_struct import WaveFormatExtensibleStruct
from src.dsp_core import DspBaseConstants, ServiceResult
from src.dsp_math import DspConstants
from src.win32 import GuidStruct


def Audio_Parse_Wave_Format(fmt_ptr: ctypes.c_void_p) -> tuple[int, int, int, int, bool]:
    """Extract (sample_rate, channels, bits_per_sample, block_align, is_float) from WAVEFORMATEX."""
    try:
        wfx = ctypes.cast(fmt_ptr, ctypes.POINTER(WaveFormatExStruct)).contents
        tag = int(wfx.wFormatTag)
        sample_rate = int(wfx.nSamplesPerSec)
        channels = max(1, int(wfx.nChannels))
        bits = int(wfx.wBitsPerSample)
        align = int(wfx.nBlockAlign)
        is_float = tag == WasapiLoopbackConstants.WAVE_FORMAT_IEEE_FLOAT
        if tag == WasapiLoopbackConstants.WAVE_FORMAT_EXTENSIBLE:
            ext = ctypes.cast(fmt_ptr, ctypes.POINTER(WaveFormatExtensibleStruct)).contents
            sub_uuid = ext.SubFormat.m_to_uuid_str()
            is_float = sub_uuid == WasapiLoopbackConstants.SUBTYPE_IEEE_FLOAT
        return (sample_rate, channels, bits, align, is_float)
    except Exception:
        return (
            DspBaseConstants.DEFAULT_SAMPLE_RATE,
            WasapiLoopbackConstants.FALLBACK_CHANNELS,
            WasapiLoopbackConstants.BITS_32,
            WasapiLoopbackConstants.DEFAULT_BLOCK_ALIGN,
            True,
        )
    finally:
        pass


def Audio_Activate_Audio_Client(dev_ptr: ctypes.c_void_p) -> ctypes.c_void_p | None:
    """Activate IAudioClient on an already resolved IMMDevice."""
    try:
        client_ptr = ctypes.c_void_p()
        iid_ac = GuidStruct.s_FromUuidStr(WasapiLoopbackConstants.IID_IAUDIO_CLIENT)
        hr_act = WasapiComVtableCaller.s_CallHr(
            dev_ptr,
            WasapiLoopbackConstants.SLOT_DEV_ACTIVATE,
            [
                ctypes.POINTER(GuidStruct),
                ctypes.c_uint32,
                ctypes.c_void_p,
                ctypes.POINTER(ctypes.c_void_p),
            ],
            [
                ctypes.byref(iid_ac),
                WasapiLoopbackConstants.CLSCTX_ALL,
                None,
                ctypes.byref(client_ptr),
            ],
        )
        if hr_act < 0 or not client_ptr.value:
            return None
        return client_ptr
    except Exception:
        return None
    finally:
        pass


def Audio_Query_Period_Frames(client_ptr: ctypes.c_void_p, sample_rate: int) -> int:
    """Query IAudioClient::GetDevicePeriod default period in source frames."""
    try:
        def_hns = ctypes.c_int64(0)
        min_hns = ctypes.c_int64(0)
        hr_p = WasapiComVtableCaller.s_CallHr(
            client_ptr,
            WasapiLoopbackConstants.SLOT_AC_GET_DEVICE_PERIOD,
            [ctypes.POINTER(ctypes.c_int64), ctypes.POINTER(ctypes.c_int64)],
            [ctypes.byref(def_hns), ctypes.byref(min_hns)],
        )
        period_s = (
            float(def_hns.value) / WasapiLoopbackConstants.HNS_PER_SEC
            if hr_p >= 0 and def_hns.value > 0
            else WasapiLoopbackConstants.DEFAULT_PERIOD_MS / DspConstants.MS_PER_SEC
        )
        est = round(period_s * float(sample_rate))
        return max(WasapiLoopbackConstants.MIN_PERIOD_FRAMES, est)
    except Exception:
        return WasapiLoopbackConstants.MIN_PERIOD_FRAMES
    finally:
        pass


def Audio_Resolve_Device_Ptr(enum_ptr: ctypes.c_void_p, endpoint_id: str) -> ctypes.c_void_p | None:
    """Resolve IMMDevice COM pointer for explicit endpoint ID or OS default render."""
    try:
        dev_ptr = ctypes.c_void_p()
        if endpoint_id in ("", WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID):
            hr_dev = WasapiComVtableCaller.s_CallHr(
                enum_ptr,
                WasapiLoopbackConstants.SLOT_GET_DEFAULT_ENDPOINT,
                [ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p)],
                [
                    WasapiLoopbackConstants.E_DATA_FLOW_RENDER,
                    WasapiLoopbackConstants.E_ROLE_CONSOLE,
                    ctypes.byref(dev_ptr),
                ],
            )
        else:
            hr_dev = WasapiComVtableCaller.s_CallHr(
                enum_ptr,
                WasapiLoopbackConstants.SLOT_GET_DEVICE,
                [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_void_p)],
                [endpoint_id, ctypes.byref(dev_ptr)],
            )
        if hr_dev < 0 or not dev_ptr.value:
            return None
        return dev_ptr
    except Exception:
        return None
    finally:
        pass


def Audio_Init_Event_Or_Polling_Client(
    dev_ptr: ctypes.c_void_p,
    initial_client: ctypes.c_void_p,
    fmt_ptr: ctypes.c_void_p,
) -> ServiceResult[LoopbackClientHandles]:
    """Initialize loopback IAudioClient in event-driven mode with polling fallback."""
    try:
        init_argtypes = [
            ctypes.c_int,
            ctypes.c_uint32,
            ctypes.c_int64,
            ctypes.c_int64,
            ctypes.c_void_p,
            ctypes.c_void_p,
        ]
        ev_flags = (
            WasapiLoopbackConstants.AUDCLNT_STREAMFLAGS_LOOPBACK
            | WasapiLoopbackConstants.AUDCLNT_STREAMFLAGS_EVENTCALLBACK
        )
        hr_init = WasapiComVtableCaller.s_CallHr(
            initial_client,
            WasapiLoopbackConstants.SLOT_AC_INITIALIZE,
            init_argtypes,
            [
                WasapiLoopbackConstants.AUDCLNT_SHAREMODE_SHARED,
                ev_flags,
                WasapiLoopbackConstants.BUFFER_DURATION_HNS,
                0,
                fmt_ptr,
                None,
            ],
        )
        if hr_init >= 0:
            event_handle = ctypes.windll.kernel32.CreateEventW(None, False, False, None)
            if event_handle:
                hr_ev = WasapiComVtableCaller.s_CallHr(
                    initial_client,
                    WasapiLoopbackConstants.SLOT_AC_SET_EVENT_HANDLE,
                    [ctypes.c_void_p],
                    [event_handle],
                )
                if hr_ev >= 0:
                    return ServiceResult.s_Ok(
                        LoopbackClientHandles(initial_client, ctypes.c_void_p(event_handle))
                    )
                with contextlib.suppress(Exception):
                    ctypes.windll.kernel32.CloseHandle(event_handle)

        WasapiComVtableCaller.s_ReleaseCom(initial_client)
        fallback_client = Audio_Activate_Audio_Client(dev_ptr)
        if fallback_client is None:
            return ServiceResult.s_Err(WasapiLoopbackConstants.MSG_ACTIVATE_CLIENT_FAIL)
        hr_fb = WasapiComVtableCaller.s_CallHr(
            fallback_client,
            WasapiLoopbackConstants.SLOT_AC_INITIALIZE,
            init_argtypes,
            [
                WasapiLoopbackConstants.AUDCLNT_SHAREMODE_SHARED,
                WasapiLoopbackConstants.AUDCLNT_STREAMFLAGS_LOOPBACK,
                WasapiLoopbackConstants.BUFFER_DURATION_HNS,
                0,
                fmt_ptr,
                None,
            ],
        )
        if hr_fb < 0:
            WasapiComVtableCaller.s_ReleaseCom(fallback_client)
            return ServiceResult.s_Err(
                WasapiLoopbackConstants.MSG_INITIALIZE_FAIL.format(code=hr_fb & 0xFFFFFFFF)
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
    block_align: int,
    channels: int,
    bits_per_sample: int,
    is_float: bool,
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
                raw = ctypes.string_at(data_ptr.value, n_frames * block_align)
                samples = Audio_Decode_Loopback_Bytes(
                    raw, n_frames, channels, bits_per_sample, is_float
                )
                is_silent = False
            return LoopbackPacket(
                samples=samples,
                is_silent=is_silent,
                is_discontinuity=bool(
                    pkt_flags & WasapiLoopbackConstants.AUDCLNT_BUFFERFLAGS_DATA_DISCONTINUITY
                ),
                dev_pos=dev_pos.value,
                qpc_ns=Audio_Resolve_Packet_Qpc_Ns(pkt_flags, qpc_pos.value),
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
    block_align: int,
    channels: int,
    bits_per_sample: int,
    is_float: bool,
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
            packet = Audio_Read_Capture_Packet(
                capture_client, block_align, channels, bits_per_sample, is_float
            )
            if packet.m_is_error:
                read_failed = True
                break
            any_discontinuity = any_discontinuity or packet.m_is_discontinuity
            if packet.m_frame_count() > 0:
                sounding.append(packet)
                collected += packet.m_frame_count()
            queued_frames = Audio_Query_Next_Packet_Frames(capture_client)[1]

        if not sounding:
            return LoopbackPacket.s_Empty(
                is_error=read_failed, is_discontinuity=any_discontinuity
            )
        chunks = [packet.m_samples for packet in sounding]
        return LoopbackPacket(
            samples=chunks[0] if len(chunks) == 1 else np.concatenate(chunks),
            is_silent=all(packet.m_is_silent for packet in sounding),
            is_discontinuity=any_discontinuity,
            dev_pos=sounding[0].m_dev_pos,
            qpc_ns=sounding[0].m_qpc_ns,
            arrival_s=time.perf_counter(),
        )
    except Exception:
        return LoopbackPacket.s_Empty(is_error=True)
    finally:
        pass
