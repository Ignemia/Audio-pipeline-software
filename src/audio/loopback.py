"""Pure-Python ctypes Windows Core Audio (WASAPI) loopback capture and drift-regulated reference service."""

from abc import ABC, abstractmethod
import ctypes
from ctypes import wintypes
import sys
import threading
import time
from typing import ClassVar
import uuid
import numpy as np

from src.audio.com_guard import ComGuardConstants, WindowsComApartmentScope
from src.audio.ring_buffer import SpscRingBuffer
from src.dsp.base import DspBaseConstants, ServiceResult, StatusCode
from src.dsp.primitives import DspPrimitiveConstants, DspUnitConverter
from src.dsp.resampler import StreamingResampler


class WasapiLoopbackConstants:
    """Core Audio COM CLSIDs/IIDs, flags, WAVEFORMAT constants, and drift bounds."""

    CLSID_MM_DEVICE_ENUMERATOR: str = "{BCDE0395-E52F-467C-8E3D-C4579291692E}"
    IID_IMM_DEVICE_ENUMERATOR: str = "{A95664D2-9614-4F35-A746-DE8DB63617E6}"
    IID_IAUDIO_CLIENT: str = "{1CB9AD4C-DBFA-4C32-B178-C2F568A703B2}"
    IID_IAUDIO_CAPTURE_CLIENT: str = "{C8ADBD64-E71E-48A0-A4DE-185C395CD317}"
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
    AUDCLNT_BUFFERFLAGS_SILENT: int = 0x2
    BUFFER_DURATION_HNS: int = 400_000  # 40 ms shared buffer in 100-ns units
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
    MAX_FILL_BLOCKS: int = 6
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
    SLOT_AC_GET_MIX_FORMAT: int = 8
    SLOT_AC_START: int = 10
    SLOT_AC_STOP: int = 11
    SLOT_AC_GET_SERVICE: int = 14
    SLOT_ACC_GET_BUFFER: int = 3
    SLOT_ACC_RELEASE_BUFFER: int = 4
    SLOT_ACC_GET_NEXT_PACKET: int = 5

    KEY_ID: str = "endpoint_id"
    KEY_NAME: str = "name"
    KEY_SAMPLE_RATE: str = "sample_rate"
    KEY_CHANNELS: str = "channels"
    KEY_IS_DEFAULT: str = "is_default"
    KEY_ENABLED: str = "enabled"
    KEY_HAS_SIGNAL: str = "has_signal"
    KEY_LEVEL_DBFS: str = "level_dbfs"
    MSG_LOOPBACK_UPDATED: str = "Loopback reference target updated"
    MSG_LOOPBACK_OPENED: str = "WASAPI loopback opened"
    MSG_WINDOWS_ONLY: str = "WASAPI is only supported on Windows"
    MSG_LOOPBACK_NON_WIN: str = "WASAPI loopback unavailable on non-Windows"
    MSG_OPEN_ENDPOINT_FAIL: str = "Failed to open render endpoint for loopback"
    MSG_ACTIVATE_CLIENT_FAIL: str = "Failed to activate IAudioClient"
    MSG_READ_MIX_FMT_FAIL: str = "Failed to read loopback mix format"
    MSG_GET_CAPTURE_SVC_FAIL: str = "Failed to get IAudioCaptureClient service"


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
        restype: object,
        argtypes: list[object],
    ) -> object:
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
        argtypes: list[object],
        args: list[object],
    ) -> int:
        """Invoke COM slot returning HRESULT integer."""
        fn = cls.get_vtable_fn(com_ptr, slot_index, ctypes.c_long, argtypes)
        return int(fn(com_ptr, *args))  # type: ignore[operator]

    @classmethod
    def release_com(cls, com_ptr: ctypes.c_void_p | None) -> bool:
        """Safely invoke IUnknown::Release() if com_ptr is non-null."""
        if com_ptr is None or not getattr(com_ptr, "value", None):
            return False
        try:
            fn = cls.get_vtable_fn(com_ptr, WasapiLoopbackConstants.SLOT_RELEASE, ctypes.c_ulong, [])
            fn(com_ptr)  # type: ignore[operator]
            return True
        except Exception:
            return False

    @classmethod
    def create_device_enumerator(cls) -> ServiceResult[ctypes.c_void_p]:
        """CoCreateInstance(CLSID_MMDeviceEnumerator, IID_IMMDeviceEnumerator)."""
        if sys.platform != ComGuardConstants.PLATFORM_WIN32:
            return ServiceResult.err(WasapiLoopbackConstants.MSG_WINDOWS_ONLY, code=StatusCode.ERROR)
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
            return ServiceResult.err(f"CoCreateInstance failed: HRESULT=0x{hr & 0xFFFFFFFF:08X}")
        return ServiceResult.ok(out_ptr)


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
        self._name: str = name
        self._sample_rate: int = sample_rate
        self._channels: int = channels
        self._is_default: bool = is_default

    def get_endpoint_id(self) -> str:
        """Return Windows MMDevice endpoint string ID."""
        return self._endpoint_id

    def get_name(self) -> str:
        """Return friendly endpoint name."""
        return self._name

    def get_sample_rate(self) -> int:
        """Return native mix sample rate in Hz."""
        return self._sample_rate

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
            WasapiLoopbackConstants.KEY_NAME: self._name,
            WasapiLoopbackConstants.KEY_SAMPLE_RATE: self._sample_rate,
            WasapiLoopbackConstants.KEY_CHANNELS: self._channels,
            WasapiLoopbackConstants.KEY_IS_DEFAULT: self._is_default,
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
            return str(str_ptr.value)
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
                fmtid=WasapiGuidStruct.from_uuid_str(WasapiLoopbackConstants.PKEY_FRIENDLY_NAME_GUID),
                pid=WasapiLoopbackConstants.PKEY_FRIENDLY_NAME_PID,
            )
            hr_val = WasapiComVtableCaller.call_hr(
                prop_ptr,
                WasapiLoopbackConstants.SLOT_PROP_GET_VALUE,
                [ctypes.POINTER(WasapiPropertyKeyStruct), ctypes.POINTER(WasapiPropVariantStruct)],
                [ctypes.byref(key), ctypes.byref(pv)],
            )
            if hr_val >= 0 and pv.vt == WasapiLoopbackConstants.VT_LPWSTR and pv.ptrVal:
                return str(ctypes.wstring_at(pv.ptrVal))
            return WasapiLoopbackConstants.DEFAULT_FRIENDLY_NAME
        finally:
            try:
                ctypes.windll.ole32.PropVariantClear(ctypes.byref(pv))
            except Exception:
                pass
            WasapiComVtableCaller.release_com(prop_ptr)

    @classmethod
    def _probe_mix_format(cls, dev_ptr: ctypes.c_void_p) -> tuple[int, int]:
        """Inspect native sample rate and channel count without starting loopback."""
        client_ptr = ctypes.c_void_p()
        iid_ac = WasapiGuidStruct.from_uuid_str(WasapiLoopbackConstants.IID_IAUDIO_CLIENT)
        hr = WasapiComVtableCaller.call_hr(
            dev_ptr,
            WasapiLoopbackConstants.SLOT_DEV_ACTIVATE,
            [ctypes.POINTER(WasapiGuidStruct), ctypes.c_uint32, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)],
            [ctypes.byref(iid_ac), WasapiLoopbackConstants.CLSCTX_ALL, None, ctypes.byref(client_ptr)],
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
                return (DspBaseConstants.DEFAULT_SAMPLE_RATE, WasapiLoopbackConstants.FALLBACK_CHANNELS)
            wfx = ctypes.cast(fmt_ptr, ctypes.POINTER(WaveFormatExStruct)).contents
            return (int(wfx.nSamplesPerSec), int(wfx.nChannels))
        finally:
            if fmt_ptr.value:
                ctypes.windll.ole32.CoTaskMemFree(fmt_ptr)
            WasapiComVtableCaller.release_com(client_ptr)

    def enumerate_render_devices(self) -> ServiceResult[list[LoopbackDeviceInfo]]:
        """Query active Windows render endpoints safely inside WindowsComApartmentScope."""
        if sys.platform != ComGuardConstants.PLATFORM_WIN32:
            return ServiceResult.ok([])

        with WindowsComApartmentScope():
            enum_res = WasapiComVtableCaller.create_device_enumerator()
            enum_ptr = enum_res.get_data()
            if enum_res.is_err() or enum_ptr is None:
                return ServiceResult.err(enum_res.get_message(), data=[])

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
                    return ServiceResult.ok([])

                count = ctypes.c_uint32(0)
                WasapiComVtableCaller.call_hr(
                    coll_ptr,
                    WasapiLoopbackConstants.SLOT_COLL_GET_COUNT,
                    [ctypes.POINTER(ctypes.c_uint32)],
                    [ctypes.byref(count)],
                )

                devices: list[LoopbackDeviceInfo] = []
                for idx in range(int(count.value)):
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
                return ServiceResult.ok(devices)
            except Exception as exc:
                return ServiceResult.err(f"WASAPI render scan error: {exc}", data=[])
            finally:
                WasapiComVtableCaller.release_com(def_dev_ptr)
                WasapiComVtableCaller.release_com(coll_ptr)
                WasapiComVtableCaller.release_com(enum_ptr)


class WasapiLoopbackStream(ILoopbackStream):
    """Concrete shared-mode WASAPI loopback capture stream over ctypes COM."""

    def __init__(self, endpoint_id: str = WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID) -> None:
        self._endpoint_id: str = endpoint_id or WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID
        self._sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE
        self._channels: int = WasapiLoopbackConstants.FALLBACK_CHANNELS
        self._bits_per_sample: int = WasapiLoopbackConstants.BITS_32
        self._block_align: int = WasapiLoopbackConstants.DEFAULT_BLOCK_ALIGN
        self._is_float: bool = True
        self._audio_client: ctypes.c_void_p | None = None
        self._capture_client: ctypes.c_void_p | None = None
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
        ch_rms = np.sqrt(np.mean(np.square(shaped, dtype=np.float32), axis=0))
        active_cnt = max(2, int(np.count_nonzero(ch_rms > WasapiLoopbackConstants.CHANNEL_ACTIVE_RMS)))
        return np.clip(
            np.sum(shaped, axis=1, dtype=np.float32) / np.float32(active_cnt),
            WasapiLoopbackConstants.MIN_DOWNMIX_CLIP,
            WasapiLoopbackConstants.MAX_DOWNMIX_CLIP,
        ).astype(np.float32, copy=False)

    @classmethod
    def _parse_wave_format(cls, fmt_ptr: ctypes.c_void_p) -> tuple[int, int, int, int, bool]:
        """Extract (sample_rate, channels, bits_per_sample, block_align, is_float) from WAVEFORMATEX."""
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

    def open(self) -> ServiceResult[bool]:
        """Initialize shared-mode WASAPI loopback IAudioClient and IAudioCaptureClient."""
        if sys.platform != ComGuardConstants.PLATFORM_WIN32:
            return ServiceResult.err(WasapiLoopbackConstants.MSG_LOOPBACK_NON_WIN, data=False)

        with WindowsComApartmentScope():
            enum_res = WasapiComVtableCaller.create_device_enumerator()
            enum_ptr = enum_res.get_data()
            if enum_res.is_err() or enum_ptr is None:
                return ServiceResult.err(enum_res.get_message(), data=False)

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
                    return ServiceResult.err(WasapiLoopbackConstants.MSG_OPEN_ENDPOINT_FAIL, data=False)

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
                    return ServiceResult.err(WasapiLoopbackConstants.MSG_ACTIVATE_CLIENT_FAIL, data=False)

                self._audio_client = client_ptr
                hr_fmt = WasapiComVtableCaller.call_hr(
                    client_ptr,
                    WasapiLoopbackConstants.SLOT_AC_GET_MIX_FORMAT,
                    [ctypes.POINTER(ctypes.c_void_p)],
                    [ctypes.byref(fmt_ptr)],
                )
                if hr_fmt < 0 or not fmt_ptr.value:
                    self.close()
                    return ServiceResult.err(WasapiLoopbackConstants.MSG_READ_MIX_FMT_FAIL, data=False)

                (
                    self._sample_rate,
                    self._channels,
                    self._bits_per_sample,
                    self._block_align,
                    self._is_float,
                ) = self._parse_wave_format(fmt_ptr)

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
                        WasapiLoopbackConstants.AUDCLNT_STREAMFLAGS_LOOPBACK,
                        WasapiLoopbackConstants.BUFFER_DURATION_HNS,
                        0,
                        fmt_ptr,
                        None,
                    ],
                )
                if hr_init < 0:
                    self.close()
                    return ServiceResult.err(
                        f"IAudioClient::Initialize loopback failed: 0x{hr_init & 0xFFFFFFFF:08X}",
                        data=False,
                    )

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
                    return ServiceResult.err(WasapiLoopbackConstants.MSG_GET_CAPTURE_SVC_FAIL, data=False)
                self._capture_client = cap_ptr
                return ServiceResult.ok(True, WasapiLoopbackConstants.MSG_LOOPBACK_OPENED)
            finally:
                if fmt_ptr.value:
                    ctypes.windll.ole32.CoTaskMemFree(fmt_ptr)
                WasapiComVtableCaller.release_com(dev_ptr)
                WasapiComVtableCaller.release_com(enum_ptr)

    def start(self) -> bool:
        """Start IAudioClient capture."""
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
            return self._started

    def stop(self) -> bool:
        """Stop IAudioClient capture."""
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
        """Stop and release all Core Audio COM handles cleanly."""
        self.stop()
        with WindowsComApartmentScope():
            WasapiComVtableCaller.release_com(self._capture_client)
            WasapiComVtableCaller.release_com(self._audio_client)
        self._capture_client = None
        self._audio_client = None
        return True

    def get_native_sample_rate(self) -> int:
        """Return native playback endpoint mix sample rate."""
        return self._sample_rate

    def read_packet_frames(self, max_frames: int) -> tuple[np.ndarray, bool]:
        """Pull queued WASAPI loopback packets up to max_frames without blocking."""
        if self._capture_client is None or not self._started:
            return (np.zeros(0, dtype=np.float32), True)

        with WindowsComApartmentScope():
            pkt_len = ctypes.c_uint32(0)
            hr_next = WasapiComVtableCaller.call_hr(
                self._capture_client,
                WasapiLoopbackConstants.SLOT_ACC_GET_NEXT_PACKET,
                [ctypes.POINTER(ctypes.c_uint32)],
                [ctypes.byref(pkt_len)],
            )
            if hr_next < 0 or pkt_len.value == 0:
                return (np.zeros(0, dtype=np.float32), True)

            chunks: list[np.ndarray] = []
            collected = 0
            all_silent = True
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
                n_frames = int(frames_read.value)
                try:
                    if n_frames > 0:
                        if int(flags.value) & WasapiLoopbackConstants.AUDCLNT_BUFFERFLAGS_SILENT:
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

            if not chunks:
                return (np.zeros(0, dtype=np.float32), True)
            merged = chunks[0] if len(chunks) == 1 else np.concatenate(chunks)
            return (merged, all_silent)


class WasapiLoopbackStreamFactory(ILoopbackStreamFactory):
    """Production factory wrapping WasapiLoopbackEnumerator and WasapiLoopbackStream."""

    def __init__(self) -> None:
        self._enumerator: WasapiLoopbackEnumerator = WasapiLoopbackEnumerator()

    def list_render_devices(self) -> list[LoopbackDeviceInfo]:
        """Return available Windows speaker output endpoints."""
        res = self._enumerator.enumerate_render_devices()
        return res.get_data() or []

    def open_loopback(self, endpoint_id: str) -> ServiceResult[ILoopbackStream]:
        """Open initialized shared-mode WASAPI loopback stream."""
        stream = WasapiLoopbackStream(endpoint_id=endpoint_id)
        open_res = stream.open()
        if open_res.is_err():
            return ServiceResult.err(open_res.get_message())
        return ServiceResult.ok(stream, WasapiLoopbackConstants.MSG_LOOPBACK_OPENED)


class LoopbackReferenceService:
    """Manages non-blocking speaker loopback capture, resampling, drift control, and SPSC pop."""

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
        self._ring: SpscRingBuffer = SpscRingBuffer(capacity=WasapiLoopbackConstants.RING_CAPACITY)
        self._resampler: StreamingResampler = StreamingResampler(
            src_rate=sample_rate,
            dst_rate=sample_rate,
        )
        self._lock: threading.RLock = threading.RLock()
        self._stream: ILoopbackStream | None = None
        self._thread: threading.Thread | None = None
        self._stop_event: threading.Event = threading.Event()
        self._enabled: bool = False
        self._active_endpoint: str = WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID
        self._active_device_name: str = WasapiLoopbackConstants.DEFAULT_FRIENDLY_NAME
        self._has_signal: bool = False
        self._last_level_dbfs: float = DspBaseConstants.SILENCE_DBFS

    def list_devices(self) -> list[LoopbackDeviceInfo]:
        """Return render endpoints eligible for loopback reference."""
        return self._factory.list_render_devices()

    def is_enabled(self) -> bool:
        """Return True when loopback capture is armed."""
        return self._enabled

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

    def update_sample_rate(self, sample_rate: int, block_size: int) -> bool:
        """Update DSP sample rate & block size safely without racing an active capture thread."""
        with self._lock:
            self._target_sample_rate = max(DspBaseConstants.MIN_SAMPLE_RATE, int(sample_rate))
            self._block_size = max(WasapiLoopbackConstants.MIN_BLOCK_SIZE, int(block_size))
            was_enabled = self._enabled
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
            self._resampler.configure(src_rate=src_rate, dst_rate=self._target_sample_rate)
            self._ring.reset()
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
        clean_id = endpoint_id.strip() if endpoint_id and endpoint_id.strip() else WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID
        with self._lock:
            if not enabled:
                self.stop()
                self._active_endpoint = clean_id
                self._active_device_name = self._resolve_friendly_name(clean_id)
                return ServiceResult.ok(True, WasapiLoopbackConstants.MSG_LOOPBACK_UPDATED)

            if self._enabled and self._active_endpoint == clean_id and self._stream is not None:
                return ServiceResult.ok(True, WasapiLoopbackConstants.MSG_LOOPBACK_UPDATED)

            self.stop()
            open_res = self._factory.open_loopback(clean_id)
            stream = open_res.get_data()
            if open_res.is_err() or stream is None:
                self._active_endpoint = clean_id
                self._active_device_name = self._resolve_friendly_name(clean_id)
                self._enabled = False
                self._has_signal = False
                self._last_level_dbfs = DspBaseConstants.SILENCE_DBFS
                return ServiceResult.err(
                    open_res.get_message(),
                    code=StatusCode.ERROR,
                    data=False,
                )

            self._ring.reset()
            self._resampler.configure(
                src_rate=stream.get_native_sample_rate(),
                dst_rate=self._target_sample_rate,
            )
            self._stream = stream
            self._active_endpoint = clean_id
            self._active_device_name = self._resolve_friendly_name(clean_id)
            self._enabled = True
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
            return ServiceResult.ok(True, WasapiLoopbackConstants.MSG_LOOPBACK_UPDATED)

    def _capture_loop(self) -> int:
        """Poll loopback packets, resample to 48 kHz, regulate drift, and push into SPSC ring."""
        packets_processed = 0
        while not self._stop_event.is_set():
            stream = self._stream
            if stream is None:
                break
            pkt, is_silent = stream.read_packet_frames(WasapiLoopbackConstants.MAX_PACKET_FRAMES)
            if pkt.size > 0:
                resampled = self._resampler.process(pkt)
                if resampled.size > 0:
                    self._ring.write(resampled)
                    if is_silent:
                        self._has_signal = False
                    else:
                        peak = float(np.max(np.abs(resampled)))
                        self._has_signal = peak > WasapiLoopbackConstants.SIGNAL_PEAK_THRESHOLD
                packets_processed += 1
            else:
                time.sleep(WasapiLoopbackConstants.CAPTURE_POLL_SLEEP_S)
        return packets_processed

    def read_aligned_block(self, dst: np.ndarray, count: int) -> bool:
        """Strictly non-blocking single-pop read of loopback samples; trims drift on consumer thread."""
        if count <= 0:
            return False
        if not self._enabled or self._ring.available_read() < count:
            dst[:count] = DspPrimitiveConstants.ZERO
            self._last_level_dbfs = DspBaseConstants.SILENCE_DBFS
            return False

        unit = max(count, self._block_size)
        max_queued = WasapiLoopbackConstants.MAX_FILL_BLOCKS * unit
        avail = self._ring.available_read()
        if avail > max_queued:
            target_queued = max(count, WasapiLoopbackConstants.TARGET_FILL_BLOCKS * unit)
            self._ring.skip(avail - target_queued)

        self._ring.read_into(dst[:count])
        rms = float(np.sqrt(np.mean(np.square(dst[:count], dtype=np.float32))))
        self._last_level_dbfs = DspUnitConverter.linear_to_db(rms)
        peak = float(np.max(np.abs(dst[:count])))
        active = peak > WasapiLoopbackConstants.SIGNAL_PEAK_THRESHOLD
        self._has_signal = active
        return active

    def stop(self) -> bool:
        """Stop background loopback capture thread and release stream handles."""
        with self._lock:
            self._enabled = False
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
            return True

    def get_status_dict(self) -> dict[str, object]:
        """Serialize current loopback capture state for GET /api/state."""
        return {
            WasapiLoopbackConstants.KEY_ENABLED: self._enabled,
            WasapiLoopbackConstants.KEY_ID: self._active_endpoint,
            WasapiLoopbackConstants.KEY_NAME: self._active_device_name,
            WasapiLoopbackConstants.KEY_HAS_SIGNAL: self._has_signal,
            WasapiLoopbackConstants.KEY_LEVEL_DBFS: round(self._last_level_dbfs, 2),
        }


__all__ = [
    "WasapiLoopbackConstants",
    "WasapiGuidStruct",
    "WasapiPropertyKeyStruct",
    "WasapiPropVariantStruct",
    "WaveFormatExStruct",
    "WaveFormatExtensibleStruct",
    "WasapiComVtableCaller",
    "LoopbackDeviceInfo",
    "ILoopbackStream",
    "ILoopbackStreamFactory",
    "WasapiLoopbackEnumerator",
    "WasapiLoopbackStream",
    "WasapiLoopbackStreamFactory",
    "LoopbackReferenceService",
]
