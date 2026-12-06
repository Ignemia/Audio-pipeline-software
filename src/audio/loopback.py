"""Pure-Python ctypes Windows Core Audio (WASAPI) loopback capture and drift-regulated reference
service.
"""

import contextlib
import ctypes
import sys
import threading
import time
import uuid
from abc import ABC, abstractmethod
from collections.abc import Sequence
from typing import Any, ClassVar

import numpy as np

from src.audio.com_guard import ComGuardConstants, WindowsComApartmentScope
from src.audio.ring_buffer import SpscRingBuffer
from src.dsp_core import DspBaseConstants, ServiceResult, StatusCode
from src.dsp_math import (
    ClockDriftConstants,
    ClockDriftController,
    DspConstants,
    LevelMeter,
    PacketTimingDll,
    ScratchBuffer,
    VariableRateResampler,
)


class WasapiLoopbackConstants:
    """Core Audio COM CLSIDs/IIDs, flags, WAVEFORMAT constants, and drift bounds."""

    CLSID_MM_DEVICE_ENUMERATOR: str = "{BCDE0395-E52F-467C-8E3D-C4579291692E}"
    IID_IMM_DEVICE_ENUMERATOR: str = "{A95664D2-9614-4F35-A746-DE8DB63617E6}"
    IID_IAUDIO_CLIENT: str = "{1CB9AD4C-DBFA-4C32-B178-C2F568A703B2}"
    IID_IAUDIO_CAPTURE_CLIENT: str = "{C8ADBD64-E71E-48A0-A4DE-185C395CD317}"
    IID_IAUDIO_RENDER_CLIENT: str = "{F294ACFC-3146-4483-A7BF-ADDCA7C260E2}"
    PKEY_FRIENDLY_NAME_GUID: str = "{A45C254E-DF1C-4EFD-8020-67D146A850E0}"
    PKEY_FRIENDLY_NAME_PID: int = 14
    SUBTYPE_IEEE_FLOAT: str = "00000003-0000-0010-8000-00aa00389b71"
    SUBTYPE_PCM: str = "00000001-0000-0010-8000-00aa00389b71"

    CLSCTX_ALL: int = 0x17
    E_DATA_FLOW_RENDER: int = 0
    E_ROLE_CONSOLE: int = 0
    DEVICE_STATE_ACTIVE: int = 1
    STGM_READ: int = 0
    AUDCLNT_SHAREMODE_SHARED: int = 0
    AUDCLNT_STREAMFLAGS_LOOPBACK: int = 0x00020000
    AUDCLNT_STREAMFLAGS_EVENTCALLBACK: int = 0x00040000
    AUDCLNT_BUFFERFLAGS_DATA_DISCONTINUITY: int = 0x1
    AUDCLNT_BUFFERFLAGS_SILENT: int = 0x2
    BUFFER_DURATION_HNS: int = 200_000  # 20 ms shared buffer in 100-ns units
    SILENT_KEEPER_BUFFER_HNS: int = 400_000  # 40 ms shared render buffer for continuous clock
    EVENT_WAIT_TIMEOUT_MS: int = 20
    WAIT_OBJECT_0: int = 0
    DEFAULT_PERIOD_MS: float = 10.0
    MIN_PERIOD_FRAMES: int = 16
    HNS_PER_SEC: float = 10_000_000.0
    HNS_TO_NS: int = 100
    NS_TO_SEC: float = 1e-9
    QPC_REANCHOR_DRIFT_S: float = 0.050
    SRC_SCRATCH_INIT_CAPACITY: int = 2048
    VT_LPWSTR: int = 31

    WAVE_FORMAT_PCM: int = 1
    WAVE_FORMAT_IEEE_FLOAT: int = 3
    WAVE_FORMAT_EXTENSIBLE: int = 0xFFFE
    BITS_16: int = 16
    BITS_24: int = 24
    BITS_32: int = 32
    SCALE_INT16: float = 1.0 / 32768.0
    SCALE_INT24: float = 1.0 / 8388608.0
    SCALE_INT32: float = 1.0 / 2147483648.0

    DEFAULT_ENDPOINT_ID: str = "default"
    DEFAULT_FRIENDLY_NAME: str = "OS Default Speaker Output"
    FALLBACK_CHANNELS: int = 2
    RING_CAPACITY: int = 16384
    MAX_PACKET_FRAMES: int = 1920
    MIN_BLOCK_SIZE: int = 32
    DEFAULT_BLOCK_ALIGN: int = 8
    STEREO_HALF: float = 0.5
    TARGET_FILL_BLOCKS: int = 2
    MAX_FILL_BLOCKS: int = 4
    SIGNAL_PEAK_THRESHOLD: float = 1e-4
    CHANNEL_ACTIVE_RMS: float = 1e-6
    MIN_DOWNMIX_CLIP: float = -1.0
    MAX_DOWNMIX_CLIP: float = 1.0
    ITU_DOWNMIX_6CH: ClassVar[tuple[float, ...]] = (0.5, 0.5, 0.35, 0.0, 0.25, 0.25)
    ITU_DOWNMIX_8CH: ClassVar[tuple[float, ...]] = (0.5, 0.5, 0.35, 0.0, 0.25, 0.25, 0.25, 0.25)
    CAPTURE_POLL_SLEEP_S: float = 0.002
    STOP_JOIN_TIMEOUT_S: float = 1.5
    THREAD_NAME: str = "ResonantAudioWasapiLoopbackThread"

    SLOT_RELEASE: int = 2
    SLOT_ENUM_ENDPOINTS: int = 3
    SLOT_GET_DEFAULT_ENDPOINT: int = 4
    SLOT_GET_DEVICE: int = 5
    SLOT_COLL_GET_COUNT: int = 3
    SLOT_COLL_ITEM: int = 4
    SLOT_DEV_ACTIVATE: int = 3
    SLOT_DEV_OPEN_PROPS: int = 4
    SLOT_DEV_GET_ID: int = 5
    SLOT_PROP_GET_VALUE: int = 5
    SLOT_AC_INITIALIZE: int = 3
    SLOT_AC_GET_BUFFER_SIZE: int = 4
    SLOT_AC_GET_CURRENT_PADDING: int = 6
    SLOT_AC_GET_MIX_FORMAT: int = 8
    SLOT_AC_GET_DEVICE_PERIOD: int = 9
    SLOT_AC_START: int = 10
    SLOT_AC_STOP: int = 11
    SLOT_AC_SET_EVENT_HANDLE: int = 13
    SLOT_AC_GET_SERVICE: int = 14
    SLOT_ACC_GET_BUFFER: int = 3
    SLOT_ACC_RELEASE_BUFFER: int = 4
    SLOT_ACC_GET_NEXT_PACKET: int = 5
    SLOT_ARC_GET_BUFFER: int = 3
    SLOT_ARC_RELEASE_BUFFER: int = 4

    KEY_ID: str = "endpoint_id"
    KEY_NAME: str = "name"
    KEY_SAMPLE_RATE: str = "sample_rate"
    KEY_CHANNELS: str = "channels"
    KEY_IS_DEFAULT: str = "is_default"
    KEY_ENABLED: str = "enabled"
    KEY_HAS_SIGNAL: str = "has_signal"
    KEY_LEVEL_DBFS: str = "level_dbfs"
    KEY_DRIFT_PPM: str = "drift_ppm"
    KEY_FILL_MS: str = "fill_ms"
    KEY_TARGET_FILL_MS: str = "target_fill_ms"
    KEY_UNDERRUN_COUNT: str = "underrun_count"
    KEY_HARD_SKIP_COUNT: str = "hard_skip_count"
    KEY_DISCONTINUITY_COUNT: str = "discontinuity_count"
    KEY_EVENT_DRIVEN: str = "event_driven"
    KEY_SILENT_KEEPER_ACTIVE: str = "silent_keeper_active"
    KEY_PRIMED: str = "primed"
    MSG_LOOPBACK_UPDATED: str = "Loopback reference target updated"
    MSG_LOOPBACK_OPENED: str = "WASAPI loopback opened"
    MSG_SILENT_KEEPER_STARTED: str = "WASAPI silent render keeper active"
    MSG_SILENT_KEEPER_UNAVAIL: str = "WASAPI silent render keeper unavailable"
    MSG_WINDOWS_ONLY: str = "WASAPI is only supported on Windows"
    MSG_LOOPBACK_NON_WIN: str = "WASAPI loopback unavailable on non-Windows"
    MSG_OPEN_ENDPOINT_FAIL: str = "Failed to open render endpoint for loopback"
    MSG_ACTIVATE_CLIENT_FAIL: str = "Failed to activate IAudioClient"
    MSG_READ_MIX_FMT_FAIL: str = "Failed to read loopback mix format"
    MSG_GET_CAPTURE_SVC_FAIL: str = "Failed to get IAudioCaptureClient service"
    MSG_GET_RENDER_SVC_FAIL: str = "Failed to get IAudioRenderClient service"


class WasapiGuidStruct(ctypes.Structure):
    """Windows GUID C-struct compatible with ole32 and mmdevapi."""

    _fields_ = [
        ("Data1", ctypes.c_uint32),
        ("Data2", ctypes.c_uint16),
        ("Data3", ctypes.c_uint16),
        ("Data4", ctypes.c_ubyte * 8),
    ]

    @classmethod
    def from_uuid_str(cls, guid_str: str) -> "WasapiGuidStruct":
        """Parse string GUID into little-endian Windows GUID structure."""
        parsed = uuid.UUID(guid_str)
        raw = parsed.bytes_le
        inst = cls()
        ctypes.memmove(ctypes.byref(inst), raw, 16)
        return inst

    def to_uuid_str(self) -> str:
        """Convert C struct back to lowercase canonical UUID string."""
        raw = ctypes.string_at(ctypes.byref(self), 16)
        return str(uuid.UUID(bytes_le=raw)).lower()


class WasapiPropertyKeyStruct(ctypes.Structure):
    """Windows PROPERTYKEY struct (GUID fmtid + DWORD pid)."""

    _fields_ = [
        ("fmtid", WasapiGuidStruct),
        ("pid", ctypes.c_uint32),
    ]


class WasapiPropVariantStruct(ctypes.Structure):
    """64-bit-safe Windows PROPVARIANT holding VT_LPWSTR pointer cleanly."""

    _fields_ = [
        ("vt", ctypes.c_uint16),
        ("wReserved1", ctypes.c_uint16),
        ("wReserved2", ctypes.c_uint16),
        ("wReserved3", ctypes.c_uint16),
        ("ptrVal", ctypes.c_void_p),
        ("pad2", ctypes.c_uint64),
    ]


class WaveFormatExStruct(ctypes.Structure):
    """Packed WAVEFORMATEX matching WinMM binary layout."""

    _pack_ = 2
    _fields_ = [
        ("wFormatTag", ctypes.c_uint16),
        ("nChannels", ctypes.c_uint16),
        ("nSamplesPerSec", ctypes.c_uint32),
        ("nAvgBytesPerSec", ctypes.c_uint32),
        ("nBlockAlign", ctypes.c_uint16),
        ("wBitsPerSample", ctypes.c_uint16),
        ("cbSize", ctypes.c_uint16),
    ]


class WaveFormatExtensibleStruct(ctypes.Structure):
    """Packed WAVEFORMATEXTENSIBLE exposing exact ValidBits and SubFormat GUID."""

    _pack_ = 2
    _fields_ = [
        ("Format", WaveFormatExStruct),
        ("wValidBitsPerSample", ctypes.c_uint16),
        ("dwChannelMask", ctypes.c_uint32),
        ("SubFormat", WasapiGuidStruct),
    ]


class WasapiComVtableCaller:
    """Invokes COM object vtable slots via ctypes without third-party COM wrappers."""

    @classmethod
    def get_vtable_fn(
        cls,
        com_ptr: ctypes.c_void_p,
        slot_index: int,
        restype: Any,
        argtypes: Sequence[Any],
    ) -> Any:
        """Resolve typed WINFUNCTYPE / CFUNCTYPE bound to com_ptr's vtable slot."""
        vtable_ptr = ctypes.cast(com_ptr, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
        fn_addr = vtable_ptr[slot_index]
        proto = ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, *argtypes)
        return proto(fn_addr)

    @classmethod
    def call_hr(
        cls,
        com_ptr: ctypes.c_void_p,
        slot_index: int,
        argtypes: Sequence[Any],
        args: list[object],
    ) -> int:
        """Invoke COM slot returning HRESULT integer."""
        fn = cls.get_vtable_fn(com_ptr, slot_index, ctypes.c_long, argtypes)
        return int(fn(com_ptr, *args))

    @classmethod
    def release_com(cls, com_ptr: ctypes.c_void_p | None) -> bool:
        """Safely invoke IUnknown::Release() if com_ptr is non-null."""
        if com_ptr is None or not getattr(com_ptr, "value", None):
            return False
        try:
            fn = cls.get_vtable_fn(
                com_ptr, WasapiLoopbackConstants.SLOT_RELEASE, ctypes.c_ulong, []
            )
            fn(com_ptr)
            return True
        except Exception:
            return False

    @classmethod
    def create_device_enumerator(cls) -> ServiceResult[ctypes.c_void_p]:
        """CoCreateInstance(CLSID_MMDeviceEnumerator, IID_IMMDeviceEnumerator)."""
        if sys.platform != ComGuardConstants.PLATFORM_WIN32:
            return ServiceResult.s_Err(
                WasapiLoopbackConstants.MSG_WINDOWS_ONLY, code=StatusCode.ERROR
            )
        clsid = WasapiGuidStruct.from_uuid_str(WasapiLoopbackConstants.CLSID_MM_DEVICE_ENUMERATOR)
        iid = WasapiGuidStruct.from_uuid_str(WasapiLoopbackConstants.IID_IMM_DEVICE_ENUMERATOR)
        out_ptr = ctypes.c_void_p()
        hr = int(
            ctypes.windll.ole32.CoCreateInstance(
                ctypes.byref(clsid),
                None,
                WasapiLoopbackConstants.CLSCTX_ALL,
                ctypes.byref(iid),
                ctypes.byref(out_ptr),
            )
        )
        if hr < 0 or not out_ptr.value:
            return ServiceResult.s_Err(f"CoCreateInstance failed: HRESULT=0x{hr & 0xFFFFFFFF:08X}")
        return ServiceResult.s_Ok(out_ptr)


class LoopbackDeviceInfo:
    """Immutable descriptor of a Windows playback endpoint eligible for WASAPI loopback."""

    def __init__(
        self,
        endpoint_id: str,
        name: str,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        channels: int = WasapiLoopbackConstants.FALLBACK_CHANNELS,
        is_default: bool = False,
    ) -> None:
        self._endpoint_id: str = endpoint_id
        self.m_name: str = name
        self.m_sample_rate: int = sample_rate
        self._channels: int = channels
        self._is_default: bool = is_default

    def get_endpoint_id(self) -> str:
        """Return Windows MMDevice endpoint string ID."""
        return self._endpoint_id

    def get_name(self) -> str:
        """Return friendly endpoint name."""
        return self.m_name

    def get_sample_rate(self) -> int:
        """Return native mix sample rate in Hz."""
        return self.m_sample_rate

    def get_channels(self) -> int:
        """Return native mix channel count."""
        return self._channels

    def is_default(self) -> bool:
        """Return True if this is the OS default render endpoint."""
        return self._is_default

    def to_dict(self) -> dict[str, object]:
        """Serialize descriptor for GET /api/devices playback_outputs array."""
        return {
            WasapiLoopbackConstants.KEY_ID: self._endpoint_id,
            WasapiLoopbackConstants.KEY_NAME: self.m_name,
            WasapiLoopbackConstants.KEY_SAMPLE_RATE: self.m_sample_rate,
            WasapiLoopbackConstants.KEY_CHANNELS: self._channels,
            WasapiLoopbackConstants.KEY_IS_DEFAULT: self._is_default,
        }


class LoopbackPacket:
    """Captured speaker loopback packet with PCM samples, buffer flags, and QPC timing metadata."""

    def __init__(
        self,
        samples: np.ndarray,
        is_silent: bool = True,
        is_discontinuity: bool = False,
        dev_pos: int = 0,
        qpc_ns: int = 0,
        arrival_s: float = DspConstants.ZERO,
    ) -> None:
        self.samples: np.ndarray = samples
        self.is_silent: bool = is_silent
        self.is_discontinuity: bool = is_discontinuity
        self.dev_pos: int = dev_pos
        self.qpc_ns: int = qpc_ns
        self.arrival_s: float = float(arrival_s)

    def frame_count(self) -> int:
        """Return number of mono source frames carried by this packet."""
        return int(self.samples.shape[0])

    def effective_timestamp_s(self) -> float:
        """Return monotonic timestamp in seconds (arrival_s when available, else QPC seconds)."""
        if self.arrival_s > DspConstants.ZERO:
            return self.arrival_s
        if self.qpc_ns > 0:
            return float(self.qpc_ns) * WasapiLoopbackConstants.NS_TO_SEC
        return DspConstants.ZERO


class LoopbackDiagnostics:
    """Read-only clock-drift, buffer-fill, and WASAPI transport diagnostic snapshot."""

    def __init__(
        self,
        drift_ppm: float = DspConstants.ZERO,
        fill_ms: float = DspConstants.ZERO,
        target_fill_ms: float = DspConstants.ZERO,
        underrun_count: int = 0,
        hard_skip_count: int = 0,
        discontinuity_count: int = 0,
        event_driven: bool = False,
        silent_keeper_active: bool = False,
        primed: bool = False,
    ) -> None:
        self.drift_ppm: float = float(drift_ppm)
        self.fill_ms: float = float(fill_ms)
        self.target_fill_ms: float = float(target_fill_ms)
        self.underrun_count: int = underrun_count
        self.hard_skip_count: int = hard_skip_count
        self.discontinuity_count: int = discontinuity_count
        self.event_driven: bool = event_driven
        self.silent_keeper_active: bool = silent_keeper_active
        self.primed: bool = primed

    def to_dict(self) -> dict[str, object]:
        """Serialize diagnostic metrics cleanly for GET /api/state."""
        return {
            WasapiLoopbackConstants.KEY_DRIFT_PPM: round(self.drift_ppm, 2),
            WasapiLoopbackConstants.KEY_FILL_MS: round(self.fill_ms, 2),
            WasapiLoopbackConstants.KEY_TARGET_FILL_MS: round(self.target_fill_ms, 2),
            WasapiLoopbackConstants.KEY_UNDERRUN_COUNT: self.underrun_count,
            WasapiLoopbackConstants.KEY_HARD_SKIP_COUNT: self.hard_skip_count,
            WasapiLoopbackConstants.KEY_DISCONTINUITY_COUNT: self.discontinuity_count,
            WasapiLoopbackConstants.KEY_EVENT_DRIVEN: self.event_driven,
            WasapiLoopbackConstants.KEY_SILENT_KEEPER_ACTIVE: self.silent_keeper_active,
            WasapiLoopbackConstants.KEY_PRIMED: self.primed,
        }


class ILoopbackStream(ABC):
    """Abstract speaker loopback capture handle allowing deterministic mock injection."""

    @abstractmethod
    def start(self) -> bool:
        """Start loopback packet capture."""
        ...

    @abstractmethod
    def stop(self) -> bool:
        """Stop loopback packet capture."""
        ...

    @abstractmethod
    def close(self) -> bool:
        """Release underlying COM or native loopback handles."""
        ...

    @abstractmethod
    def get_native_sample_rate(self) -> int:
        """Return captured speaker stream sample rate in Hz."""
        ...

    @abstractmethod
    def read_packet_frames(self, max_frames: int) -> tuple[np.ndarray, bool]:
        """Return (mono_float32_frames, is_silent) non-blocking for next available packet."""
        ...

    def read_packet(self, max_frames: int) -> LoopbackPacket:
        """Return rich LoopbackPacket wrapping read_packet_frames for legacy mock compatibility."""
        samples, is_silent = self.read_packet_frames(max_frames)
        return LoopbackPacket(
            samples=samples,
            is_silent=is_silent,
            arrival_s=time.perf_counter(),
        )

    def wait_for_packet(self, timeout_ms: int) -> bool:
        """Wait up to timeout_ms for next event-driven packet (False for polling streams)."""
        _ = timeout_ms
        return False

    def get_device_period_frames(self) -> int:
        """Return native engine period in source frames (>0 for periodic hardware, 0 for legacy
        mocks).
        """
        return 0

    def is_event_driven(self) -> bool:
        """Return True when packet arrival uses OS event signaling."""
        return False

    def is_silent_keeper_active(self) -> bool:
        """Return True when companion silent render stream is keeping endpoint ticks active."""
        return False


class ILoopbackStreamFactory(ABC):
    """Abstract DIP factory enumerating speaker outputs and opening loopback streams."""

    @abstractmethod
    def list_render_devices(self) -> list[LoopbackDeviceInfo]:
        """Return available speaker playback endpoints."""
        ...

    @abstractmethod
    def open_loopback(self, endpoint_id: str) -> ServiceResult[ILoopbackStream]:
        """Open non-blocking speaker loopback stream for endpoint_id ('default' allowed)."""
        ...


class WasapiLoopbackEnumerator:
    """Enumerates active Windows audio render endpoints via Core Audio COM."""

    @classmethod
    def _read_device_id(cls, dev_ptr: ctypes.c_void_p) -> str:
        """Read IMMDevice::GetId and free COM string memory."""
        str_ptr = ctypes.c_wchar_p()
        hr = WasapiComVtableCaller.call_hr(
            dev_ptr,
            WasapiLoopbackConstants.SLOT_DEV_GET_ID,
            [ctypes.POINTER(ctypes.c_wchar_p)],
            [ctypes.byref(str_ptr)],
        )
        if hr < 0 or not str_ptr.value:
            return ""
        try:
            return str_ptr.value
        finally:
            ctypes.windll.ole32.CoTaskMemFree(str_ptr)

    @classmethod
    def _read_friendly_name(cls, dev_ptr: ctypes.c_void_p) -> str:
        """Read PKEY_Device_FriendlyName from IMMDevice property store."""
        prop_ptr = ctypes.c_void_p()
        hr = WasapiComVtableCaller.call_hr(
            dev_ptr,
            WasapiLoopbackConstants.SLOT_DEV_OPEN_PROPS,
            [ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p)],
            [WasapiLoopbackConstants.STGM_READ, ctypes.byref(prop_ptr)],
        )
        if hr < 0 or not prop_ptr.value:
            return WasapiLoopbackConstants.DEFAULT_FRIENDLY_NAME

        pv = WasapiPropVariantStruct()
        try:
            key = WasapiPropertyKeyStruct(
                fmtid=WasapiGuidStruct.from_uuid_str(
                    WasapiLoopbackConstants.PKEY_FRIENDLY_NAME_GUID
                ),
                pid=WasapiLoopbackConstants.PKEY_FRIENDLY_NAME_PID,
            )
            hr_val = WasapiComVtableCaller.call_hr(
                prop_ptr,
                WasapiLoopbackConstants.SLOT_PROP_GET_VALUE,
                [ctypes.POINTER(WasapiPropertyKeyStruct), ctypes.POINTER(WasapiPropVariantStruct)],
                [ctypes.byref(key), ctypes.byref(pv)],
            )
            if hr_val >= 0 and pv.vt == WasapiLoopbackConstants.VT_LPWSTR and pv.ptrVal:
                return ctypes.wstring_at(pv.ptrVal)
            return WasapiLoopbackConstants.DEFAULT_FRIENDLY_NAME
        finally:
            with contextlib.suppress(Exception):
                ctypes.windll.ole32.PropVariantClear(ctypes.byref(pv))
            WasapiComVtableCaller.release_com(prop_ptr)

    @classmethod
    def _probe_mix_format(cls, dev_ptr: ctypes.c_void_p) -> tuple[int, int]:
        """Inspect native sample rate and channel count without starting loopback."""
        client_ptr = ctypes.c_void_p()
        iid_ac = WasapiGuidStruct.from_uuid_str(WasapiLoopbackConstants.IID_IAUDIO_CLIENT)
        hr = WasapiComVtableCaller.call_hr(
            dev_ptr,
            WasapiLoopbackConstants.SLOT_DEV_ACTIVATE,
            [
                ctypes.POINTER(WasapiGuidStruct),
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
        if hr < 0 or not client_ptr.value:
            return (DspBaseConstants.DEFAULT_SAMPLE_RATE, WasapiLoopbackConstants.FALLBACK_CHANNELS)
        fmt_ptr = ctypes.c_void_p()
        try:
            hr_fmt = WasapiComVtableCaller.call_hr(
                client_ptr,
                WasapiLoopbackConstants.SLOT_AC_GET_MIX_FORMAT,
                [ctypes.POINTER(ctypes.c_void_p)],
                [ctypes.byref(fmt_ptr)],
            )
            if hr_fmt < 0 or not fmt_ptr.value:
                return (
                    DspBaseConstants.DEFAULT_SAMPLE_RATE,
                    WasapiLoopbackConstants.FALLBACK_CHANNELS,
                )
            wfx = ctypes.cast(fmt_ptr, ctypes.POINTER(WaveFormatExStruct)).contents
            return (int(wfx.nSamplesPerSec), int(wfx.nChannels))
        finally:
            if fmt_ptr.value:
                ctypes.windll.ole32.CoTaskMemFree(fmt_ptr)
            WasapiComVtableCaller.release_com(client_ptr)

    def enumerate_render_devices(self) -> ServiceResult[list[LoopbackDeviceInfo]]:
        """Query active Windows render endpoints safely inside WindowsComApartmentScope."""
        if sys.platform != ComGuardConstants.PLATFORM_WIN32:
            return ServiceResult.s_Ok([])

        with WindowsComApartmentScope():
            enum_res = WasapiComVtableCaller.create_device_enumerator()
            enum_ptr = enum_res.m_get_data()
            if enum_res.m_is_err() or enum_ptr is None:
                return ServiceResult.s_Err(enum_res.m_get_message(), data=[])

            coll_ptr = ctypes.c_void_p()
            def_dev_ptr = ctypes.c_void_p()
            try:
                default_id = ""
                hr_def = WasapiComVtableCaller.call_hr(
                    enum_ptr,
                    WasapiLoopbackConstants.SLOT_GET_DEFAULT_ENDPOINT,
                    [ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p)],
                    [
                        WasapiLoopbackConstants.E_DATA_FLOW_RENDER,
                        WasapiLoopbackConstants.E_ROLE_CONSOLE,
                        ctypes.byref(def_dev_ptr),
                    ],
                )
                if hr_def >= 0 and def_dev_ptr.value:
                    default_id = self._read_device_id(def_dev_ptr)

                hr_col = WasapiComVtableCaller.call_hr(
                    enum_ptr,
                    WasapiLoopbackConstants.SLOT_ENUM_ENDPOINTS,
                    [ctypes.c_int, ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p)],
                    [
                        WasapiLoopbackConstants.E_DATA_FLOW_RENDER,
                        WasapiLoopbackConstants.DEVICE_STATE_ACTIVE,
                        ctypes.byref(coll_ptr),
                    ],
                )
                if hr_col < 0 or not coll_ptr.value:
                    return ServiceResult.s_Ok([])

                count = ctypes.c_uint32(0)
                WasapiComVtableCaller.call_hr(
                    coll_ptr,
                    WasapiLoopbackConstants.SLOT_COLL_GET_COUNT,
                    [ctypes.POINTER(ctypes.c_uint32)],
                    [ctypes.byref(count)],
                )

                devices: list[LoopbackDeviceInfo] = []
                for idx in range(count.value):
                    item_ptr = ctypes.c_void_p()
                    hr_item = WasapiComVtableCaller.call_hr(
                        coll_ptr,
                        WasapiLoopbackConstants.SLOT_COLL_ITEM,
                        [ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p)],
                        [idx, ctypes.byref(item_ptr)],
                    )
                    if hr_item < 0 or not item_ptr.value:
                        continue
                    try:
                        dev_id = self._read_device_id(item_ptr)
                        name = self._read_friendly_name(item_ptr)
                        sr, ch = self._probe_mix_format(item_ptr)
                        devices.append(
                            LoopbackDeviceInfo(
                                endpoint_id=dev_id,
                                name=name,
                                sample_rate=sr,
                                channels=ch,
                                is_default=bool(default_id and dev_id == default_id),
                            )
                        )
                    finally:
                        WasapiComVtableCaller.release_com(item_ptr)

                devices.sort(key=lambda d: (0 if d.is_default() else 1, d.get_name().lower()))
                return ServiceResult.s_Ok(devices)
            except Exception as exc:
                return ServiceResult.s_Err(f"WASAPI render scan error: {exc}", data=[])
            finally:
                WasapiComVtableCaller.release_com(def_dev_ptr)
                WasapiComVtableCaller.release_com(coll_ptr)
                WasapiComVtableCaller.release_com(enum_ptr)


class WasapiSilentRenderKeeper:
    """Companion shared-mode render stream submitting AUDCLNT_BUFFERFLAGS_SILENT so loopback never
    stalls.
    """

    def __init__(self, endpoint_id: str = WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID) -> None:
        self._endpoint_id: str = endpoint_id or WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID
        self._audio_client: ctypes.c_void_p | None = None
        self._render_client: ctypes.c_void_p | None = None
        self._buffer_frames: int = 0
        self._active: bool = False

    def is_active(self) -> bool:
        """Return True when companion silent render stream is running cleanly."""
        return self._active

    def start(self) -> ServiceResult[bool]:
        """Initialize and start shared-mode silent render client on target render endpoint."""
        if sys.platform != ComGuardConstants.PLATFORM_WIN32:
            return ServiceResult.s_Err(
                WasapiLoopbackConstants.MSG_SILENT_KEEPER_UNAVAIL, data=False
            )
        if self._active:
            return ServiceResult.s_Ok(True, WasapiLoopbackConstants.MSG_SILENT_KEEPER_STARTED)

        with WindowsComApartmentScope():
            enum_res = WasapiComVtableCaller.create_device_enumerator()
            enum_ptr = enum_res.m_get_data()
            if enum_res.m_is_err() or enum_ptr is None:
                return ServiceResult.s_Err(
                    WasapiLoopbackConstants.MSG_SILENT_KEEPER_UNAVAIL, data=False
                )

            dev_ptr = ctypes.c_void_p()
            fmt_ptr = ctypes.c_void_p()
            client_ptr = ctypes.c_void_p()
            render_ptr = ctypes.c_void_p()
            try:
                if self._endpoint_id in ("", WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID):
                    hr_dev = WasapiComVtableCaller.call_hr(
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
                    hr_dev = WasapiComVtableCaller.call_hr(
                        enum_ptr,
                        WasapiLoopbackConstants.SLOT_GET_DEVICE,
                        [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_void_p)],
                        [self._endpoint_id, ctypes.byref(dev_ptr)],
                    )
                if hr_dev < 0 or not dev_ptr.value:
                    return ServiceResult.s_Err(
                        WasapiLoopbackConstants.MSG_SILENT_KEEPER_UNAVAIL, data=False
                    )

                iid_ac = WasapiGuidStruct.from_uuid_str(WasapiLoopbackConstants.IID_IAUDIO_CLIENT)
                hr_act = WasapiComVtableCaller.call_hr(
                    dev_ptr,
                    WasapiLoopbackConstants.SLOT_DEV_ACTIVATE,
                    [
                        ctypes.POINTER(WasapiGuidStruct),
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
                    return ServiceResult.s_Err(
                        WasapiLoopbackConstants.MSG_SILENT_KEEPER_UNAVAIL, data=False
                    )

                hr_fmt = WasapiComVtableCaller.call_hr(
                    client_ptr,
                    WasapiLoopbackConstants.SLOT_AC_GET_MIX_FORMAT,
                    [ctypes.POINTER(ctypes.c_void_p)],
                    [ctypes.byref(fmt_ptr)],
                )
                if hr_fmt < 0 or not fmt_ptr.value:
                    WasapiComVtableCaller.release_com(client_ptr)
                    return ServiceResult.s_Err(
                        WasapiLoopbackConstants.MSG_SILENT_KEEPER_UNAVAIL, data=False
                    )

                hr_init = WasapiComVtableCaller.call_hr(
                    client_ptr,
                    WasapiLoopbackConstants.SLOT_AC_INITIALIZE,
                    [
                        ctypes.c_int,
                        ctypes.c_uint32,
                        ctypes.c_int64,
                        ctypes.c_int64,
                        ctypes.c_void_p,
                        ctypes.c_void_p,
                    ],
                    [
                        WasapiLoopbackConstants.AUDCLNT_SHAREMODE_SHARED,
                        0,
                        WasapiLoopbackConstants.SILENT_KEEPER_BUFFER_HNS,
                        0,
                        fmt_ptr,
                        None,
                    ],
                )
                if hr_init < 0:
                    WasapiComVtableCaller.release_com(client_ptr)
                    return ServiceResult.s_Err(
                        WasapiLoopbackConstants.MSG_SILENT_KEEPER_UNAVAIL, data=False
                    )

                buf_frames = ctypes.c_uint32(0)
                hr_bs = WasapiComVtableCaller.call_hr(
                    client_ptr,
                    WasapiLoopbackConstants.SLOT_AC_GET_BUFFER_SIZE,
                    [ctypes.POINTER(ctypes.c_uint32)],
                    [ctypes.byref(buf_frames)],
                )
                iid_rc = WasapiGuidStruct.from_uuid_str(
                    WasapiLoopbackConstants.IID_IAUDIO_RENDER_CLIENT
                )
                hr_rc = WasapiComVtableCaller.call_hr(
                    client_ptr,
                    WasapiLoopbackConstants.SLOT_AC_GET_SERVICE,
                    [ctypes.POINTER(WasapiGuidStruct), ctypes.POINTER(ctypes.c_void_p)],
                    [ctypes.byref(iid_rc), ctypes.byref(render_ptr)],
                )
                if hr_bs < 0 or hr_rc < 0 or not render_ptr.value or buf_frames.value == 0:
                    WasapiComVtableCaller.release_com(render_ptr)
                    WasapiComVtableCaller.release_com(client_ptr)
                    return ServiceResult.s_Err(
                        WasapiLoopbackConstants.MSG_GET_RENDER_SVC_FAIL, data=False
                    )

                self._audio_client = client_ptr
                self._render_client = render_ptr
                self._buffer_frames = buf_frames.value
                self._active = True
                self.pump_silence()
                hr_start = WasapiComVtableCaller.call_hr(
                    client_ptr,
                    WasapiLoopbackConstants.SLOT_AC_START,
                    [],
                    [],
                )
                if hr_start < 0:
                    self.stop()
                    return ServiceResult.s_Err(
                        WasapiLoopbackConstants.MSG_SILENT_KEEPER_UNAVAIL, data=False
                    )
                return ServiceResult.s_Ok(True, WasapiLoopbackConstants.MSG_SILENT_KEEPER_STARTED)
            except Exception:
                self.stop()
                return ServiceResult.s_Err(
                    WasapiLoopbackConstants.MSG_SILENT_KEEPER_UNAVAIL, data=False
                )
            finally:
                if fmt_ptr.value:
                    ctypes.windll.ole32.CoTaskMemFree(fmt_ptr)
                WasapiComVtableCaller.release_com(dev_ptr)
                WasapiComVtableCaller.release_com(enum_ptr)

    def pump_silence(self) -> bool:
        """Top up render buffer with zero-cost AUDCLNT_BUFFERFLAGS_SILENT frames."""
        if not self._active or self._audio_client is None or self._render_client is None:
            return False
        with WindowsComApartmentScope():
            padding = ctypes.c_uint32(0)
            hr_pad = WasapiComVtableCaller.call_hr(
                self._audio_client,
                WasapiLoopbackConstants.SLOT_AC_GET_CURRENT_PADDING,
                [ctypes.POINTER(ctypes.c_uint32)],
                [ctypes.byref(padding)],
            )
            if hr_pad < 0:
                return False
            avail = self._buffer_frames - padding.value
            if avail <= 0:
                return True
            data_ptr = ctypes.c_void_p()
            hr_get = WasapiComVtableCaller.call_hr(
                self._render_client,
                WasapiLoopbackConstants.SLOT_ARC_GET_BUFFER,
                [ctypes.c_uint32, ctypes.POINTER(ctypes.c_void_p)],
                [avail, ctypes.byref(data_ptr)],
            )
            if hr_get < 0:
                return False
            WasapiComVtableCaller.call_hr(
                self._render_client,
                WasapiLoopbackConstants.SLOT_ARC_RELEASE_BUFFER,
                [ctypes.c_uint32, ctypes.c_uint32],
                [avail, WasapiLoopbackConstants.AUDCLNT_BUFFERFLAGS_SILENT],
            )
            return True

    def stop(self) -> bool:
        """Stop silent render stream and release COM pointers cleanly."""
        self._active = False
        if self._audio_client is None and self._render_client is None:
            return True
        with WindowsComApartmentScope():
            if self._audio_client is not None:
                WasapiComVtableCaller.call_hr(
                    self._audio_client,
                    WasapiLoopbackConstants.SLOT_AC_STOP,
                    [],
                    [],
                )
            WasapiComVtableCaller.release_com(self._render_client)
            WasapiComVtableCaller.release_com(self._audio_client)
        self._render_client = None
        self._audio_client = None
        self._buffer_frames = 0
        return True


class WasapiLoopbackStream(ILoopbackStream):
    """Concrete shared-mode WASAPI loopback capture stream with event wakeups and QPC timing."""

    def __init__(self, endpoint_id: str = WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID) -> None:
        self._endpoint_id: str = endpoint_id or WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID
        self.m_sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE
        self._channels: int = WasapiLoopbackConstants.FALLBACK_CHANNELS
        self._bits_per_sample: int = WasapiLoopbackConstants.BITS_32
        self._block_align: int = WasapiLoopbackConstants.DEFAULT_BLOCK_ALIGN
        self._is_float: bool = True
        self._period_frames: int = 0
        self._audio_client: ctypes.c_void_p | None = None
        self._capture_client: ctypes.c_void_p | None = None
        self._event_handle: ctypes.c_void_p | None = None
        self._event_driven: bool = False
        self._silent_keeper: WasapiSilentRenderKeeper | None = None
        self._started: bool = False

    @classmethod
    def decode_pcm_bytes(
        cls,
        raw: bytes,
        frames: int,
        channels: int,
        bits_per_sample: int,
        is_float: bool,
    ) -> np.ndarray:
        """Decode raw interleaved float32 or PCM 16/24/32 bytes into normalized mono float32."""
        if frames <= 0 or channels <= 0 or not raw:
            return np.zeros(0, dtype=np.float32)

        if is_float and bits_per_sample == WasapiLoopbackConstants.BITS_32:
            arr = np.frombuffer(raw, dtype="<f4", count=frames * channels).astype(np.float32)
        elif bits_per_sample == WasapiLoopbackConstants.BITS_16:
            arr = (
                np.frombuffer(raw, dtype="<i2", count=frames * channels).astype(np.float32)
                * WasapiLoopbackConstants.SCALE_INT16
            )
        elif bits_per_sample == WasapiLoopbackConstants.BITS_24:
            u8 = np.frombuffer(raw, dtype=np.uint8, count=frames * channels * 3).reshape(-1, 3)
            signed = (
                u8[:, 0].astype(np.int32)
                | (u8[:, 1].astype(np.int32) << 8)
                | (u8[:, 2].astype(np.int8).astype(np.int32) << 16)
            )
            arr = signed.astype(np.float32) * WasapiLoopbackConstants.SCALE_INT24
        elif bits_per_sample == WasapiLoopbackConstants.BITS_32 and not is_float:
            arr = (
                np.frombuffer(raw, dtype="<i4", count=frames * channels).astype(np.float32)
                * WasapiLoopbackConstants.SCALE_INT32
            )
        else:
            return np.zeros(frames, dtype=np.float32)

        if channels == 1:
            return arr
        shaped = arr.reshape(frames, channels)
        if channels == 2:
            return (WasapiLoopbackConstants.STEREO_HALF * (shaped[:, 0] + shaped[:, 1])).astype(
                np.float32, copy=False
            )
        if channels == 6:
            weights = np.asarray(WasapiLoopbackConstants.ITU_DOWNMIX_6CH, dtype=np.float32)
            return np.clip(
                shaped @ weights,
                WasapiLoopbackConstants.MIN_DOWNMIX_CLIP,
                WasapiLoopbackConstants.MAX_DOWNMIX_CLIP,
            ).astype(np.float32, copy=False)
        if channels == 8:
            weights = np.asarray(WasapiLoopbackConstants.ITU_DOWNMIX_8CH, dtype=np.float32)
            return np.clip(
                shaped @ weights,
                WasapiLoopbackConstants.MIN_DOWNMIX_CLIP,
                WasapiLoopbackConstants.MAX_DOWNMIX_CLIP,
            ).astype(np.float32, copy=False)
        ch_rms = LevelMeter.s_RmsPerChannel(shaped)
        active_cnt = max(
            2, int(np.count_nonzero(ch_rms > WasapiLoopbackConstants.CHANNEL_ACTIVE_RMS))
        )
        return np.clip(
            np.sum(shaped, axis=1, dtype=np.float32) / np.float32(active_cnt),
            WasapiLoopbackConstants.MIN_DOWNMIX_CLIP,
            WasapiLoopbackConstants.MAX_DOWNMIX_CLIP,
        ).astype(np.float32, copy=False)

    @classmethod
    def _parse_wave_format(cls, fmt_ptr: ctypes.c_void_p) -> tuple[int, int, int, int, bool]:
        """Extract (sample_rate, channels, bits_per_sample, block_align, is_float) from
        WAVEFORMATEX.
        """
        wfx = ctypes.cast(fmt_ptr, ctypes.POINTER(WaveFormatExStruct)).contents
        tag = int(wfx.wFormatTag)
        sr = int(wfx.nSamplesPerSec)
        ch = max(1, int(wfx.nChannels))
        bits = int(wfx.wBitsPerSample)
        align = int(wfx.nBlockAlign)
        is_float = tag == WasapiLoopbackConstants.WAVE_FORMAT_IEEE_FLOAT
        if tag == WasapiLoopbackConstants.WAVE_FORMAT_EXTENSIBLE:
            ext = ctypes.cast(fmt_ptr, ctypes.POINTER(WaveFormatExtensibleStruct)).contents
            sub_uuid = ext.SubFormat.to_uuid_str()
            is_float = sub_uuid == WasapiLoopbackConstants.SUBTYPE_IEEE_FLOAT
        return (sr, ch, bits, align, is_float)

    def _query_device_period_frames(self, client_ptr: ctypes.c_void_p) -> int:
        """Query IAudioClient::GetDevicePeriod default period in source frames."""
        def_hns = ctypes.c_int64(0)
        min_hns = ctypes.c_int64(0)
        hr_p = WasapiComVtableCaller.call_hr(
            client_ptr,
            WasapiLoopbackConstants.SLOT_AC_GET_DEVICE_PERIOD,
            [ctypes.POINTER(ctypes.c_int64), ctypes.POINTER(ctypes.c_int64)],
            [ctypes.byref(def_hns), ctypes.byref(min_hns)],
        )
        period_ms = (
            float(def_hns.value)
            * WasapiLoopbackConstants.HNS_TO_NS
            * WasapiLoopbackConstants.NS_TO_SEC
            * DspConstants.MS_PER_SEC
            if hr_p >= 0 and def_hns.value > 0
            else WasapiLoopbackConstants.DEFAULT_PERIOD_MS
        )
        est = round((period_ms / DspConstants.MS_PER_SEC) * float(self.m_sample_rate))
        return max(WasapiLoopbackConstants.MIN_PERIOD_FRAMES, est)

    @classmethod
    def _activate_audio_client(cls, dev_ptr: ctypes.c_void_p) -> ctypes.c_void_p | None:
        """Activate IAudioClient on an already resolved IMMDevice."""
        client_ptr = ctypes.c_void_p()
        iid_ac = WasapiGuidStruct.from_uuid_str(WasapiLoopbackConstants.IID_IAUDIO_CLIENT)
        hr_act = WasapiComVtableCaller.call_hr(
            dev_ptr,
            WasapiLoopbackConstants.SLOT_DEV_ACTIVATE,
            [
                ctypes.POINTER(WasapiGuidStruct),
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

    def _close_event_handle(self) -> bool:
        """Close owned Win32 event handle safely if allocated."""
        if self._event_handle is not None and getattr(self._event_handle, "value", None):
            with contextlib.suppress(Exception):
                ctypes.windll.kernel32.CloseHandle(self._event_handle)
        self._event_handle = None
        self._event_driven = False
        return True

    def open(self) -> ServiceResult[bool]:
        """Initialize shared-mode WASAPI loopback with fallback and QPC period probe."""
        if sys.platform != ComGuardConstants.PLATFORM_WIN32:
            return ServiceResult.s_Err(WasapiLoopbackConstants.MSG_LOOPBACK_NON_WIN, data=False)

        with WindowsComApartmentScope():
            enum_res = WasapiComVtableCaller.create_device_enumerator()
            enum_ptr = enum_res.m_get_data()
            if enum_res.m_is_err() or enum_ptr is None:
                return ServiceResult.s_Err(enum_res.m_get_message(), data=False)

            dev_ptr = ctypes.c_void_p()
            fmt_ptr = ctypes.c_void_p()
            try:
                if self._endpoint_id in ("", WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID):
                    hr_dev = WasapiComVtableCaller.call_hr(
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
                    hr_dev = WasapiComVtableCaller.call_hr(
                        enum_ptr,
                        WasapiLoopbackConstants.SLOT_GET_DEVICE,
                        [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_void_p)],
                        [self._endpoint_id, ctypes.byref(dev_ptr)],
                    )
                if hr_dev < 0 or not dev_ptr.value:
                    return ServiceResult.s_Err(
                        WasapiLoopbackConstants.MSG_OPEN_ENDPOINT_FAIL, data=False
                    )

                client_ptr = self._activate_audio_client(dev_ptr)
                if client_ptr is None:
                    return ServiceResult.s_Err(
                        WasapiLoopbackConstants.MSG_ACTIVATE_CLIENT_FAIL, data=False
                    )

                hr_fmt = WasapiComVtableCaller.call_hr(
                    client_ptr,
                    WasapiLoopbackConstants.SLOT_AC_GET_MIX_FORMAT,
                    [ctypes.POINTER(ctypes.c_void_p)],
                    [ctypes.byref(fmt_ptr)],
                )
                if hr_fmt < 0 or not fmt_ptr.value:
                    WasapiComVtableCaller.release_com(client_ptr)
                    return ServiceResult.s_Err(
                        WasapiLoopbackConstants.MSG_READ_MIX_FMT_FAIL, data=False
                    )

                (
                    self.m_sample_rate,
                    self._channels,
                    self._bits_per_sample,
                    self._block_align,
                    self._is_float,
                ) = self._parse_wave_format(fmt_ptr)
                self._period_frames = self._query_device_period_frames(client_ptr)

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
                hr_init = WasapiComVtableCaller.call_hr(
                    client_ptr,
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
                self._event_driven = False
                if hr_init >= 0:
                    ev = ctypes.windll.kernel32.CreateEventW(None, False, False, None)
                    if ev:
                        hr_ev = WasapiComVtableCaller.call_hr(
                            client_ptr,
                            WasapiLoopbackConstants.SLOT_AC_SET_EVENT_HANDLE,
                            [ctypes.c_void_p],
                            [ev],
                        )
                        if hr_ev >= 0:
                            self._event_handle = ctypes.c_void_p(ev)
                            self._event_driven = True
                        else:
                            ctypes.windll.kernel32.CloseHandle(ev)

                if not self._event_driven:
                    WasapiComVtableCaller.release_com(client_ptr)
                    client_ptr = self._activate_audio_client(dev_ptr)
                    if client_ptr is None:
                        return ServiceResult.s_Err(
                            WasapiLoopbackConstants.MSG_ACTIVATE_CLIENT_FAIL, data=False
                        )
                    hr_init = WasapiComVtableCaller.call_hr(
                        client_ptr,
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
                    if hr_init < 0:
                        WasapiComVtableCaller.release_com(client_ptr)
                        return ServiceResult.s_Err(
                            "IAudioClient::Initialize loopback failed: "
                            f"0x{hr_init & 0xFFFFFFFF:08X}",
                            data=False,
                        )

                self._audio_client = client_ptr
                cap_ptr = ctypes.c_void_p()
                iid_cap = WasapiGuidStruct.from_uuid_str(
                    WasapiLoopbackConstants.IID_IAUDIO_CAPTURE_CLIENT
                )
                hr_svc = WasapiComVtableCaller.call_hr(
                    client_ptr,
                    WasapiLoopbackConstants.SLOT_AC_GET_SERVICE,
                    [ctypes.POINTER(WasapiGuidStruct), ctypes.POINTER(ctypes.c_void_p)],
                    [ctypes.byref(iid_cap), ctypes.byref(cap_ptr)],
                )
                if hr_svc < 0 or not cap_ptr.value:
                    self.close()
                    return ServiceResult.s_Err(
                        WasapiLoopbackConstants.MSG_GET_CAPTURE_SVC_FAIL, data=False
                    )
                self._capture_client = cap_ptr
                return ServiceResult.s_Ok(True, WasapiLoopbackConstants.MSG_LOOPBACK_OPENED)
            finally:
                if fmt_ptr.value:
                    ctypes.windll.ole32.CoTaskMemFree(fmt_ptr)
                WasapiComVtableCaller.release_com(dev_ptr)
                WasapiComVtableCaller.release_com(enum_ptr)

    def start(self) -> bool:
        """Start IAudioClient capture and companion silent render keeper."""
        if self._audio_client is None or self._started:
            return False
        with WindowsComApartmentScope():
            hr = WasapiComVtableCaller.call_hr(
                self._audio_client,
                WasapiLoopbackConstants.SLOT_AC_START,
                [],
                [],
            )
            self._started = hr >= 0
        if self._started:
            keeper = WasapiSilentRenderKeeper(endpoint_id=self._endpoint_id)
            keeper_res = keeper.start()
            if keeper_res.m_is_ok():
                self._silent_keeper = keeper
            else:
                keeper.stop()
                self._silent_keeper = None
        return self._started

    def stop(self) -> bool:
        """Stop IAudioClient capture and silent render keeper."""
        if self._silent_keeper is not None:
            self._silent_keeper.stop()
            self._silent_keeper = None
        if self._audio_client is None or not self._started:
            return False
        with WindowsComApartmentScope():
            WasapiComVtableCaller.call_hr(
                self._audio_client,
                WasapiLoopbackConstants.SLOT_AC_STOP,
                [],
                [],
            )
            self._started = False
            return True

    def close(self) -> bool:
        """Stop and release all Core Audio COM handles, silent keeper, and OS event handle."""
        self.stop()
        with WindowsComApartmentScope():
            WasapiComVtableCaller.release_com(self._capture_client)
            WasapiComVtableCaller.release_com(self._audio_client)
        self._capture_client = None
        self._audio_client = None
        self._close_event_handle()
        return True

    def get_native_sample_rate(self) -> int:
        """Return native playback endpoint mix sample rate."""
        return self.m_sample_rate

    def get_device_period_frames(self) -> int:
        """Return queried hardware mix period in source frames."""
        return self._period_frames

    def is_event_driven(self) -> bool:
        """Return True when WAIT_OBJECT_0 event signaling is active."""
        return self._event_driven

    def is_silent_keeper_active(self) -> bool:
        """Return True while companion silent render keeper is feeding zero buffers."""
        return self._silent_keeper is not None and self._silent_keeper.is_active()

    def wait_for_packet(
        self, timeout_ms: int = WasapiLoopbackConstants.EVENT_WAIT_TIMEOUT_MS
    ) -> bool:
        """Wait for next event-driven packet signal and keep silent render clock topped up."""
        if self._silent_keeper is not None:
            self._silent_keeper.pump_silence()
        if (
            not self._event_driven
            or self._event_handle is None
            or not getattr(self._event_handle, "value", None)
        ):
            return False
        wait_res = int(
            ctypes.windll.kernel32.WaitForSingleObject(
                self._event_handle,
                max(1, timeout_ms),
            )
        )
        if self._silent_keeper is not None:
            self._silent_keeper.pump_silence()
        return wait_res == WasapiLoopbackConstants.WAIT_OBJECT_0

    def read_packet(self, max_frames: int) -> LoopbackPacket:
        """Pull queued WASAPI loopback packets up to max_frames with QPC metadata."""
        if self._silent_keeper is not None:
            self._silent_keeper.pump_silence()
        if self._capture_client is None or not self._started:
            return LoopbackPacket(
                samples=np.zeros(0, dtype=np.float32),
                is_silent=True,
                arrival_s=time.perf_counter(),
            )

        with WindowsComApartmentScope():
            pkt_len = ctypes.c_uint32(0)
            hr_next = WasapiComVtableCaller.call_hr(
                self._capture_client,
                WasapiLoopbackConstants.SLOT_ACC_GET_NEXT_PACKET,
                [ctypes.POINTER(ctypes.c_uint32)],
                [ctypes.byref(pkt_len)],
            )
            if hr_next < 0 or pkt_len.value == 0:
                return LoopbackPacket(
                    samples=np.zeros(0, dtype=np.float32),
                    is_silent=True,
                    arrival_s=time.perf_counter(),
                )

            chunks: list[np.ndarray] = []
            collected = 0
            all_silent = True
            any_discontinuity = False
            first_dev_pos = 0
            first_qpc_ns = 0
            have_timing = False

            while pkt_len.value > 0 and collected < max_frames:
                data_ptr = ctypes.c_void_p()
                frames_read = ctypes.c_uint32(0)
                flags = ctypes.c_uint32(0)
                dev_pos = ctypes.c_uint64(0)
                qpc_pos = ctypes.c_uint64(0)
                hr_get = WasapiComVtableCaller.call_hr(
                    self._capture_client,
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
                    break
                n_frames = frames_read.value
                pkt_flags = flags.value
                try:
                    if n_frames > 0:
                        if not have_timing:
                            first_dev_pos = dev_pos.value
                            first_qpc_ns = qpc_pos.value * WasapiLoopbackConstants.HNS_TO_NS
                            have_timing = True
                        if (
                            pkt_flags
                            & WasapiLoopbackConstants.AUDCLNT_BUFFERFLAGS_DATA_DISCONTINUITY
                        ):
                            any_discontinuity = True
                        if pkt_flags & WasapiLoopbackConstants.AUDCLNT_BUFFERFLAGS_SILENT:
                            chunks.append(np.zeros(n_frames, dtype=np.float32))
                        elif data_ptr.value:
                            raw = ctypes.string_at(data_ptr.value, n_frames * self._block_align)
                            mono = self.decode_pcm_bytes(
                                raw,
                                n_frames,
                                self._channels,
                                self._bits_per_sample,
                                self._is_float,
                            )
                            chunks.append(mono)
                            all_silent = False
                        collected += n_frames
                finally:
                    WasapiComVtableCaller.call_hr(
                        self._capture_client,
                        WasapiLoopbackConstants.SLOT_ACC_RELEASE_BUFFER,
                        [ctypes.c_uint32],
                        [n_frames],
                    )

                pkt_len.value = 0
                WasapiComVtableCaller.call_hr(
                    self._capture_client,
                    WasapiLoopbackConstants.SLOT_ACC_GET_NEXT_PACKET,
                    [ctypes.POINTER(ctypes.c_uint32)],
                    [ctypes.byref(pkt_len)],
                )

            arrival_s = time.perf_counter()
            if not chunks:
                return LoopbackPacket(
                    samples=np.zeros(0, dtype=np.float32),
                    is_silent=True,
                    is_discontinuity=any_discontinuity,
                    dev_pos=first_dev_pos,
                    qpc_ns=first_qpc_ns,
                    arrival_s=arrival_s,
                )
            merged = chunks[0] if len(chunks) == 1 else np.concatenate(chunks)
            return LoopbackPacket(
                samples=merged,
                is_silent=all_silent,
                is_discontinuity=any_discontinuity,
                dev_pos=first_dev_pos,
                qpc_ns=first_qpc_ns,
                arrival_s=arrival_s,
            )

    def read_packet_frames(self, max_frames: int) -> tuple[np.ndarray, bool]:
        """Pull queued WASAPI loopback packets up to max_frames without blocking."""
        pkt = self.read_packet(max_frames)
        return (pkt.samples, pkt.is_silent)


class WasapiLoopbackStreamFactory(ILoopbackStreamFactory):
    """Production factory wrapping WasapiLoopbackEnumerator and WasapiLoopbackStream."""

    def __init__(self) -> None:
        self._enumerator: WasapiLoopbackEnumerator = WasapiLoopbackEnumerator()

    def list_render_devices(self) -> list[LoopbackDeviceInfo]:
        """Return available Windows speaker output endpoints."""
        res = self._enumerator.enumerate_render_devices()
        return res.m_get_data() or []

    def open_loopback(self, endpoint_id: str) -> ServiceResult[ILoopbackStream]:
        """Open initialized shared-mode WASAPI loopback stream."""
        stream = WasapiLoopbackStream(endpoint_id=endpoint_id)
        open_res = stream.open()
        if open_res.m_is_err():
            return ServiceResult.s_Err(open_res.m_get_message())
        return ServiceResult.s_Ok(stream, WasapiLoopbackConstants.MSG_LOOPBACK_OPENED)


class LoopbackReferenceService:
    """Manages event-driven WASAPI loopback capture and lock-free consumer-pull ASRC
    synchronization.
    """

    def __init__(
        self,
        factory: ILoopbackStreamFactory | None = None,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        block_size: int = DspBaseConstants.DEFAULT_BUFFER_SIZE,
    ) -> None:
        self._factory: ILoopbackStreamFactory = (
            factory if factory is not None else WasapiLoopbackStreamFactory()
        )
        self._target_sample_rate: int = sample_rate
        self._block_size: int = block_size
        self._src_sample_rate: int = sample_rate
        self._ring: SpscRingBuffer = SpscRingBuffer(capacity=WasapiLoopbackConstants.RING_CAPACITY)
        self._timing_dll: PacketTimingDll = PacketTimingDll(
            sample_rate=sample_rate,
            packet_frames=block_size,
        )
        self._drift_ctrl: ClockDriftController = ClockDriftController(
            src_rate=sample_rate,
            dst_rate=sample_rate,
            unit_frames=block_size,
            packet_frames=block_size,
        )
        self._var_resampler: VariableRateResampler = VariableRateResampler(
            src_rate=sample_rate,
            dst_rate=sample_rate,
        )
        self._src_scratch: np.ndarray = np.zeros(
            WasapiLoopbackConstants.SRC_SCRATCH_INIT_CAPACITY,
            dtype=np.float32,
        )
        self._lock: threading.RLock = threading.RLock()
        self._stream: ILoopbackStream | None = None
        self._thread: threading.Thread | None = None
        self._stop_event: threading.Event = threading.Event()
        self.m_enabled: bool = False
        self._periodic_mode: bool = False
        self._packet_frames: int = block_size
        self._drift_unit_frames: int = block_size
        self._pkt_seq: int = 0
        self._consumed_pkt_seq: int = 0
        self._latest_pkt_snap: tuple[int, int, float, bool] = (0, 0, DspConstants.ZERO, False)
        self._qpc_offset_anchored: bool = False
        self._qpc_to_local_offset_s: float = DspConstants.ZERO
        self._underrun_count: int = 0
        self._hard_skip_count: int = 0
        self._discontinuity_count: int = 0
        self._active_endpoint: str = WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID
        self._active_device_name: str = WasapiLoopbackConstants.DEFAULT_FRIENDLY_NAME
        self._has_signal: bool = False
        self._last_level_dbfs: float = DspBaseConstants.SILENCE_DBFS

    def list_devices(self) -> list[LoopbackDeviceInfo]:
        """Return render endpoints eligible for loopback reference."""
        return self._factory.list_render_devices()

    def is_enabled(self) -> bool:
        """Return True when loopback capture is armed."""
        return self.m_enabled

    def get_active_endpoint_id(self) -> str:
        """Return currently configured speaker endpoint ID or 'default'."""
        return self._active_endpoint

    def get_active_device_name(self) -> str:
        """Return friendly name of active loopback speaker device."""
        return self._active_device_name

    def get_loopback_level_dbfs(self) -> float:
        """Return most recent loopback RMS level in dBFS."""
        return self._last_level_dbfs

    def has_live_signal(self) -> bool:
        """Return True if non-silent speaker audio was recently captured."""
        return self._has_signal

    def _reset_sync_state(self, src_rate: int, period_frames: int) -> bool:
        """Configure DLL, PI drift controller, and Smith-Gossett ASRC for rate/period."""
        self._src_sample_rate = max(DspBaseConstants.MIN_SAMPLE_RATE, src_rate)
        self._periodic_mode = period_frames > 0
        self._packet_frames = period_frames if period_frames > 0 else self._block_size
        self._drift_unit_frames = self._block_size
        self._pkt_seq = 0
        self._consumed_pkt_seq = 0
        self._latest_pkt_snap = (0, 0, DspConstants.ZERO, False)
        self._qpc_offset_anchored = False
        self._qpc_to_local_offset_s = DspConstants.ZERO
        self._underrun_count = 0
        self._hard_skip_count = 0
        self._discontinuity_count = 0
        self._ring.reset()
        self._var_resampler.m_configure(
            src_rate=self._src_sample_rate,
            dst_rate=self._target_sample_rate,
        )
        self._timing_dll.m_configure(
            sample_rate=self._src_sample_rate,
            packet_frames=self._packet_frames,
        )
        self._drift_ctrl.m_configure(
            src_rate=self._src_sample_rate,
            dst_rate=self._target_sample_rate,
            unit_frames=self._drift_unit_frames,
            packet_frames=self._packet_frames,
        )
        return True

    def update_sample_rate(self, sample_rate: int, block_size: int) -> bool:
        """Update DSP sample rate & block size safely without racing an active capture thread."""
        with self._lock:
            self._target_sample_rate = max(DspBaseConstants.MIN_SAMPLE_RATE, sample_rate)
            self._block_size = max(WasapiLoopbackConstants.MIN_BLOCK_SIZE, block_size)
            was_enabled = self.m_enabled
            active_endpoint = self._active_endpoint
            if was_enabled:
                self.stop()
                self.set_target_device(endpoint_id=active_endpoint, enabled=True)
                return True
            src_rate = (
                self._stream.get_native_sample_rate()
                if self._stream is not None
                else self._target_sample_rate
            )
            period_frames = (
                self._stream.get_device_period_frames() if self._stream is not None else 0
            )
            self._reset_sync_state(src_rate=src_rate, period_frames=period_frames)
            return True

    def _resolve_friendly_name(self, endpoint_id: str) -> str:
        """Look up friendly name from render devices for manifests & UI."""
        devices = self._factory.list_render_devices()
        for dev in devices:
            if endpoint_id == WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID and dev.is_default():
                return dev.get_name()
            if dev.get_endpoint_id() == endpoint_id:
                return dev.get_name()
        return WasapiLoopbackConstants.DEFAULT_FRIENDLY_NAME

    def set_target_device(
        self,
        endpoint_id: str = WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID,
        enabled: bool = True,
    ) -> ServiceResult[bool]:
        """Start, retarget, or stop WASAPI loopback capture safely without disturbing mic audio."""
        clean_id = (
            endpoint_id.strip()
            if endpoint_id and endpoint_id.strip()
            else WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID
        )
        with self._lock:
            if not enabled:
                self.stop()
                self._active_endpoint = clean_id
                self._active_device_name = self._resolve_friendly_name(clean_id)
                return ServiceResult.s_Ok(True, WasapiLoopbackConstants.MSG_LOOPBACK_UPDATED)

            if self.m_enabled and self._active_endpoint == clean_id and self._stream is not None:
                return ServiceResult.s_Ok(True, WasapiLoopbackConstants.MSG_LOOPBACK_UPDATED)

            self.stop()
            open_res = self._factory.open_loopback(clean_id)
            stream = open_res.m_get_data()
            if open_res.m_is_err() or stream is None:
                self._active_endpoint = clean_id
                self._active_device_name = self._resolve_friendly_name(clean_id)
                self.m_enabled = False
                self._has_signal = False
                self._last_level_dbfs = DspBaseConstants.SILENCE_DBFS
                return ServiceResult.s_Err(
                    open_res.m_get_message(),
                    code=StatusCode.ERROR,
                    data=False,
                )

            self._reset_sync_state(
                src_rate=stream.get_native_sample_rate(),
                period_frames=stream.get_device_period_frames(),
            )
            self._stream = stream
            self._active_endpoint = clean_id
            self._active_device_name = self._resolve_friendly_name(clean_id)
            self.m_enabled = True
            self._has_signal = False
            self._last_level_dbfs = DspBaseConstants.SILENCE_DBFS
            self._stop_event.clear()
            stream.start()
            self._thread = threading.Thread(
                target=self._capture_loop,
                name=WasapiLoopbackConstants.THREAD_NAME,
                daemon=True,
            )
            self._thread.start()
            return ServiceResult.s_Ok(True, WasapiLoopbackConstants.MSG_LOOPBACK_UPDATED)

    def _resolve_producer_timestamp(self, pkt: LoopbackPacket) -> float:
        """Align hardware QPC precision onto local monotonic perf_counter domain when both exist."""
        if pkt.qpc_ns > 0 and pkt.arrival_s > DspConstants.ZERO:
            qpc_s = float(pkt.qpc_ns) * WasapiLoopbackConstants.NS_TO_SEC
            if not self._qpc_offset_anchored:
                self._qpc_to_local_offset_s = qpc_s - pkt.arrival_s
                self._qpc_offset_anchored = True
            else:
                local_qpc = qpc_s - self._qpc_to_local_offset_s
                if abs(local_qpc - pkt.arrival_s) > WasapiLoopbackConstants.QPC_REANCHOR_DRIFT_S:
                    self._qpc_to_local_offset_s = qpc_s - pkt.arrival_s
            return qpc_s - self._qpc_to_local_offset_s
        return pkt.effective_timestamp_s()

    def _capture_loop(self) -> int:
        """Capture raw source-rate loopback packets and publish atomic timing snapshots to SPSC
        ring.
        """
        packets_processed = 0
        while not self._stop_event.is_set():
            stream = self._stream
            if stream is None:
                break
            if stream.is_event_driven():
                stream.wait_for_packet(WasapiLoopbackConstants.EVENT_WAIT_TIMEOUT_MS)
                if self._stop_event.is_set():
                    break
            pkt = stream.read_packet(WasapiLoopbackConstants.MAX_PACKET_FRAMES)
            n_frames = pkt.frame_count()
            if n_frames > 0:
                self._ring.write(pkt.samples)
                ts_s = self._resolve_producer_timestamp(pkt)
                self._pkt_seq += 1
                is_disc = pkt.is_discontinuity and self._pkt_seq > 1
                self._latest_pkt_snap = (self._pkt_seq, n_frames, ts_s, is_disc)
                if pkt.is_silent:
                    self._has_signal = False
                else:
                    peak = LevelMeter.s_Peak(pkt.samples)
                    self._has_signal = peak > WasapiLoopbackConstants.SIGNAL_PEAK_THRESHOLD
                packets_processed += 1
            elif not stream.is_event_driven():
                time.sleep(WasapiLoopbackConstants.CAPTURE_POLL_SLEEP_S)
        return packets_processed

    def _ingest_producer_timing(self) -> int:
        """Consume any new producer timing snapshot safely on the DSP worker thread."""
        snap_seq, n_frames, ts_s, is_disc = self._latest_pkt_snap
        if snap_seq != self._consumed_pkt_seq and n_frames > 0:
            self._consumed_pkt_seq = snap_seq
            if is_disc:
                self._discontinuity_count += 1
            self._timing_dll.m_update(
                timestamp_s=ts_s,
                packet_frames=n_frames,
                discontinuity=is_disc,
            )
            return 1
        return 0

    def _read_periodic_asrc(self, dst: np.ndarray, count: int, now_s: float) -> bool:
        """Pull clock-drift-compensated loopback block via Adriaensen DLL/PI + ASRC."""
        avail = self._ring.available_read()
        if not self._drift_ctrl.m_is_primed():
            if count > self._drift_unit_frames:
                self._drift_unit_frames = count
                self._drift_ctrl.m_configure(
                    src_rate=self._src_sample_rate,
                    dst_rate=self._target_sample_rate,
                    unit_frames=self._drift_unit_frames,
                    packet_frames=self._packet_frames,
                )
            prime_thr = self._drift_ctrl.m_get_prime_threshold_src()
            if not self._timing_dll.m_is_initialized() or avail < prime_thr:
                dst[:count] = DspConstants.ZERO
                self._last_level_dbfs = DspBaseConstants.SILENCE_DBFS
                self._has_signal = False
                return False
            rate_scale = float(self._target_sample_rate) / float(self._src_sample_rate)
            pkt_src = (
                self._timing_dll.m_get_packet_frames()
                if self._timing_dll.m_get_packet_frames() > 0
                else self._packet_frames
            )
            desired_avail = round(
                (self._drift_ctrl.m_get_target_fill_dst() / rate_scale)
                - self._timing_dll.m_estimate_progress(now_s) * float(pkt_src)
            )
            max_start_avail = max(prime_thr, desired_avail + (pkt_src // 2))
            if avail > max_start_avail:
                trim = avail - max(prime_thr, desired_avail)
                if trim > 0:
                    self._ring.skip(trim)
                    avail -= trim
            self._drift_ctrl.m_mark_primed(now_s)

        ratio_corr = self._drift_ctrl.m_update(
            avail_src=avail,
            resampler_queued_src=self._var_resampler.m_get_queued_src_samples(),
            out_count=count,
            now_s=now_s,
            dll=self._timing_dll,
        )
        need = self._var_resampler.m_needed_source_samples(count, ratio_corr)
        if avail < need:
            self._underrun_count += 1
            self._drift_ctrl.m_clear_primed()
            self._var_resampler.m_reset()
            dst[:count] = DspConstants.ZERO
            self._last_level_dbfs = DspBaseConstants.SILENCE_DBFS
            self._has_signal = False
            return False

        self._src_scratch = ScratchBuffer.s_Ensure(self._src_scratch, need)
        if need > 0:
            self._ring.read_into(self._src_scratch[:need])
        self._var_resampler.m_synthesize_into(
            self._src_scratch[:need],
            dst[:count],
            count,
            ratio_corr=ratio_corr,
        )

        pkt_frames = (
            self._timing_dll.m_get_packet_frames()
            if self._timing_dll.m_get_packet_frames() > 0
            else self._packet_frames
        )
        emerg_max = max(
            ClockDriftConstants.EMERGENCY_MIN_SAMPLES,
            ClockDriftConstants.EMERGENCY_HIGH_MULT * pkt_frames,
        )
        post_avail = self._ring.available_read()
        if post_avail > emerg_max:
            keep = min(post_avail, self._drift_ctrl.m_get_prime_threshold_src())
            self._ring.skip(post_avail - keep)
            self._hard_skip_count += 1

        self._last_level_dbfs = LevelMeter.s_RmsDbfs(dst[:count])
        peak = LevelMeter.s_Peak(dst[:count])
        active = peak > WasapiLoopbackConstants.SIGNAL_PEAK_THRESHOLD
        self._has_signal = active
        return active

    def _read_unperiodic_compat(self, dst: np.ndarray, count: int) -> bool:
        """Legacy immediate-read mode for unperiodic mock streams with cross-rate ASRC."""
        if self._var_resampler.m_is_unity_passthrough_ready(DspConstants.UNITY):
            avail = self._ring.available_read()
            if avail < count:
                dst[:count] = DspConstants.ZERO
                self._last_level_dbfs = DspBaseConstants.SILENCE_DBFS
                self._has_signal = False
                return False
            unit = max(count, self._block_size)
            max_queued = WasapiLoopbackConstants.MAX_FILL_BLOCKS * unit
            if avail > max_queued:
                target_queued = max(count, WasapiLoopbackConstants.TARGET_FILL_BLOCKS * unit)
                self._ring.skip(avail - target_queued)
            self._src_scratch = ScratchBuffer.s_Ensure(self._src_scratch, count)
            self._ring.read_into(self._src_scratch[:count])
            self._var_resampler.m_passthrough_into(self._src_scratch[:count], dst[:count], count)
        else:
            need = self._var_resampler.m_needed_source_samples(count, DspConstants.UNITY)
            avail = self._ring.available_read()
            if avail < need:
                dst[:count] = DspConstants.ZERO
                self._last_level_dbfs = DspBaseConstants.SILENCE_DBFS
                self._has_signal = False
                return False
            self._src_scratch = ScratchBuffer.s_Ensure(self._src_scratch, need)
            if need > 0:
                self._ring.read_into(self._src_scratch[:need])
            self._var_resampler.m_synthesize_into(
                self._src_scratch[:need],
                dst[:count],
                count,
                ratio_corr=DspConstants.UNITY,
            )

        self._last_level_dbfs = LevelMeter.s_RmsDbfs(dst[:count])
        peak = LevelMeter.s_Peak(dst[:count])
        active = peak > WasapiLoopbackConstants.SIGNAL_PEAK_THRESHOLD
        self._has_signal = active
        return active

    def read_aligned_block(
        self,
        dst: np.ndarray,
        count: int,
        now_s: float | None = None,
    ) -> bool:
        """Strictly non-blocking lock-free pull of drift-corrected loopback samples."""
        if count <= 0:
            return False
        if not self.m_enabled:
            dst[:count] = DspConstants.ZERO
            self._last_level_dbfs = DspBaseConstants.SILENCE_DBFS
            self._has_signal = False
            return False

        self._ingest_producer_timing()
        if self._periodic_mode:
            t_now = time.perf_counter() if now_s is None else float(now_s)
            return self._read_periodic_asrc(dst=dst, count=count, now_s=t_now)
        return self._read_unperiodic_compat(dst=dst, count=count)

    def stop(self) -> bool:
        """Stop background loopback capture thread and release stream handles."""
        with self._lock:
            self.m_enabled = False
            self._has_signal = False
            self._last_level_dbfs = DspBaseConstants.SILENCE_DBFS
            self._stop_event.set()
            if self._thread is not None and self._thread.is_alive():
                self._thread.join(timeout=WasapiLoopbackConstants.STOP_JOIN_TIMEOUT_S)
            self._thread = None
            if self._stream is not None:
                self._stream.close()
                self._stream = None
            self._ring.reset()
            self._drift_ctrl.m_reset()
            self._timing_dll.m_reset()
            self._var_resampler.m_reset()
            return True

    def get_diagnostics(self) -> LoopbackDiagnostics:
        """Return non-intrusive diagnostic snapshot of drift, fill, and WASAPI transport flags."""
        stream = self._stream
        return LoopbackDiagnostics(
            drift_ppm=self._drift_ctrl.m_get_drift_ppm(),
            fill_ms=self._drift_ctrl.m_get_fill_ms(),
            target_fill_ms=self._drift_ctrl.m_get_target_fill_ms(),
            underrun_count=self._underrun_count,
            hard_skip_count=self._hard_skip_count,
            discontinuity_count=self._discontinuity_count,
            event_driven=(stream.is_event_driven() if stream is not None else False),
            silent_keeper_active=(
                stream.is_silent_keeper_active() if stream is not None else False
            ),
            primed=self._drift_ctrl.m_is_primed(),
        )

    def get_status_dict(self) -> dict[str, object]:
        """Serialize loopback capture state and clock-sync diagnostics for GET /api/state."""
        status: dict[str, object] = {
            WasapiLoopbackConstants.KEY_ENABLED: self.m_enabled,
            WasapiLoopbackConstants.KEY_ID: self._active_endpoint,
            WasapiLoopbackConstants.KEY_NAME: self._active_device_name,
            WasapiLoopbackConstants.KEY_HAS_SIGNAL: self._has_signal,
            WasapiLoopbackConstants.KEY_LEVEL_DBFS: round(self._last_level_dbfs, 2),
        }
        status.update(self.get_diagnostics().to_dict())
        return status


__all__ = [
    "WasapiLoopbackConstants",
    "WasapiGuidStruct",
    "WasapiPropertyKeyStruct",
    "WasapiPropVariantStruct",
    "WaveFormatExStruct",
    "WaveFormatExtensibleStruct",
    "WasapiComVtableCaller",
    "LoopbackDeviceInfo",
    "LoopbackPacket",
    "LoopbackDiagnostics",
    "ILoopbackStream",
    "ILoopbackStreamFactory",
    "WasapiLoopbackEnumerator",
    "WasapiSilentRenderKeeper",
    "WasapiLoopbackStream",
    "WasapiLoopbackStreamFactory",
    "LoopbackReferenceService",
]
