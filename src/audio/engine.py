"""Real-time audio engine orchestrating mic capture, SPSC transport, DSP worker, browser monitoring,
and recording.
"""

import contextlib
import threading
import time
from abc import ABC, abstractmethod
from collections.abc import Callable
from enum import Enum
from typing import Any

import numpy as np

from src.api.audio_stream import BrowserAudioStreamService
from src.audio.com_guard import WindowsComApartmentScope
from src.audio.command_executor import INodeCommandExecutor
from src.audio.loopback import LoopbackReferenceService, WasapiLoopbackConstants
from src.audio.recorder import DualTrackRecorderService
from src.audio.ring_buffer import RingBufferConstants, RingBufferMetrics, SpscRingBuffer
from src.audio.worker_command_executor import WorkerCommandExecutor
from src.dsp_core import (
    DspBaseConstants,
    DspErrorText,
    NodeFaultConstants,
    ServiceResult,
    StatusCode,
)
from src.dsp_graph import AudioPipelineService, PipelineFaultSummary
from src.dsp_math import AudioFormatAdapter, InputSampleType, StreamingResampler
from src.visualizer.telemetry import TelemetryCollectorService


class AudioEngineStatus(Enum):
    """Lifecycle states of AudioEngineService."""

    NOT_INITIATED = "NOT_INITIATED"
    STARTING = "STARTING"
    RUNNING = "RUNNING"
    RECONFIGURING = "RECONFIGURING"
    STOPPING = "STOPPING"
    STOPPED = "STOPPED"
    ERROR = "ERROR"


class BufferSizePreset(Enum):
    """Supported block sizes matching the browser workstation Settings dropdown."""

    ULTRA_LOW = 64
    BALANCED = 128
    STABLE = 256

    @classmethod
    def from_int(cls, value: int) -> "BufferSizePreset | None":
        """Resolve an integer sample count into a validated BufferSizePreset."""
        for member in cls:
            if member.value == value:
                return member
        return None


class MonitorOutputTarget(Enum):
    """Active destination for monitored audio."""

    BROWSER_PAGE = "browser"
    HARDWARE_DEVICE = "hardware"
    DISABLED = "disabled"


class AudioEngineConstants:
    """Thread timing, channel count, and diagnostic message constants."""

    CHANNEL_COUNT: int = 1
    FALLBACK_STEREO_CHANNELS: int = 2
    FALLBACK_AUTO_BLOCKSIZE: int = 0
    FLOAT32_DTYPE: str = "float32"
    WORKER_IDLE_SLEEP_S: float = 0.0005
    STOP_JOIN_TIMEOUT_S: float = 2.0
    WORKER_THREAD_NAME: str = "ResonantAudioDspWorkerThread"
    MAX_DSP_ERROR_TEXT_CHARS: int = NodeFaultConstants.MAX_ERROR_TEXT_CHARS
    KEY_DEGRADED: str = "degraded"
    KEY_CONSECUTIVE: str = "consecutive_errors"
    KEY_BYPASSED_NODES: str = "bypassed_nodes"
    KEY_FAILING_NODES: str = "failing_nodes"
    KEY_FAULTED_NODES: str = "faulted_nodes"
    US_PER_SEC: float = 1_000_000.0
    KEY_INPUT_RING: str = "input_ring"
    KEY_BROWSER_RING: str = "browser_monitor_ring"
    MSG_STARTED: str = "Real-time audio engine started"
    MSG_ALREADY_RUNNING: str = "Audio engine is already running"
    MSG_STOPPED: str = "Real-time audio engine stopped"
    MSG_RECONFIGURED: str = "Audio engine reconfigured cleanly"
    MSG_STAGED: str = "Audio engine config staged while stopped"
    MSG_ROLLBACK: str = "Audio engine reconfiguration failed; rolled back to previous config"
    MSG_LOOPBACK_ARMED: str = "Speaker loopback target armed for next engine start"


class AudioEngineConfig:
    """Immutable validated configuration snapshot for AudioEngineService."""

    def __init__(
        self,
        input_device_index: int | None = None,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        input_sample_rate: int | None = None,
        buffer_size: BufferSizePreset = BufferSizePreset.BALANCED,
        monitor_target: MonitorOutputTarget = MonitorOutputTarget.BROWSER_PAGE,
        monitor_enabled: bool = False,
    ) -> None:
        self._input_device_index: int | None = input_device_index
        self._sample_rate: int = sample_rate
        self._input_sample_rate: int = (
            input_sample_rate if input_sample_rate is not None else sample_rate
        )
        self._buffer_size: BufferSizePreset = buffer_size
        self._monitor_target: MonitorOutputTarget = monitor_target
        self._monitor_enabled: bool = monitor_enabled

    def get_input_device_index(self) -> int | None:
        """Return target hardware microphone device index (None = OS default)."""
        return self._input_device_index

    def get_sample_rate(self) -> int:
        """Return internal DSP sample rate in Hz."""
        return self._sample_rate

    def get_input_sample_rate(self) -> int:
        """Return hardware microphone capture sample rate in Hz."""
        return self._input_sample_rate

    def get_buffer_size_preset(self) -> BufferSizePreset:
        """Return BufferSizePreset enum."""
        return self._buffer_size

    def get_buffer_size_samples(self) -> int:
        """Return block size in samples (64, 128, or 256)."""
        return self._buffer_size.value

    def get_monitor_target(self) -> MonitorOutputTarget:
        """Return monitor audio routing destination."""
        return self._monitor_target

    def is_monitor_enabled(self) -> bool:
        """Return True if live monitoring is enabled."""
        return self._monitor_enabled

    def get_deadline_us(self) -> float:
        """Return real-time buffer processing deadline in microseconds."""
        return (
            float(self._buffer_size.value) / float(self._sample_rate)
        ) * AudioEngineConstants.US_PER_SEC

    def with_monitoring(self, enabled: bool) -> "AudioEngineConfig":
        """Return a new AudioEngineConfig with updated monitor_enabled flag."""
        return AudioEngineConfig(
            input_device_index=self._input_device_index,
            sample_rate=self._sample_rate,
            input_sample_rate=self._input_sample_rate,
            buffer_size=self._buffer_size,
            monitor_target=self._monitor_target,
            monitor_enabled=enabled,
        )

    def equals_engine_settings(self, other: "AudioEngineConfig") -> bool:
        """Return True if all real-time stream configuration fields match other."""
        return (
            self._input_device_index == other._input_device_index
            and self._sample_rate == other._sample_rate
            and self._input_sample_rate == other._input_sample_rate
            and self._buffer_size == other._buffer_size
            and self._monitor_target == other._monitor_target
            and self._monitor_enabled == other._monitor_enabled
        )

    def validate(self) -> ServiceResult[bool]:
        """Validate sample rates and buffer preset constraints."""
        if (
            self._sample_rate < DspBaseConstants.MIN_SAMPLE_RATE
            or self._sample_rate > DspBaseConstants.MAX_SAMPLE_RATE
        ):
            return ServiceResult.s_Err(
                f"Internal sample rate {self._sample_rate} Hz out of bounds",
                code=StatusCode.INVALID_PARAMETER,
                data=False,
            )
        if (
            self._input_sample_rate < DspBaseConstants.MIN_SAMPLE_RATE
            or self._input_sample_rate > DspBaseConstants.MAX_SAMPLE_RATE
        ):
            return ServiceResult.s_Err(
                f"Input sample rate {self._input_sample_rate} Hz out of bounds",
                code=StatusCode.INVALID_PARAMETER,
                data=False,
            )
        return ServiceResult.s_Ok(True, "AudioEngineConfig valid")

    def to_dict(self) -> dict[str, object]:
        """Serialize active engine configuration for GET /api/state."""
        return {
            "input_device_index": self._input_device_index,
            "sample_rate": self._sample_rate,
            "input_sample_rate": self._input_sample_rate,
            "buffer_size": self._buffer_size.value,
            "deadline_us": round(self.get_deadline_us(), 2),
            "monitor_target": self._monitor_target.value,
            "monitor_enabled": self._monitor_enabled,
        }


class IManagedAudioStream(ABC):
    """Abstract lifecycle handle for an opened hardware audio stream."""

    @abstractmethod
    def start(self) -> bool:
        """Begin audio callbacks."""
        ...

    @abstractmethod
    def stop(self) -> bool:
        """Stop audio callbacks."""
        ...

    @abstractmethod
    def close(self) -> bool:
        """Release underlying OS audio resources."""
        ...

    @abstractmethod
    def is_active(self) -> bool:
        """Return True while audio stream is actively running."""
        ...


class IAudioStreamFactory(ABC):
    """Abstract PortAudio stream factory for Dependency Inversion and deterministic unit tests."""

    @abstractmethod
    def open_input_stream(
        self,
        device_index: int | None,
        sample_rate: int,
        block_size: int,
        callback: Callable[[np.ndarray, int, object, object], bool],
    ) -> ServiceResult[IManagedAudioStream]:
        """Open a mono float32 hardware input stream."""
        ...


class SoundDeviceManagedStream(IManagedAudioStream):
    """Concrete IManagedAudioStream wrapper around sounddevice.InputStream."""

    def __init__(self, stream: object) -> None:
        self._stream: Any = stream

    def start(self) -> bool:
        """Start PortAudio stream inside a COM-initialized thread scope."""
        with WindowsComApartmentScope():
            self._stream.start()  # type: ignore[attr-defined]
        return True

    def stop(self) -> bool:
        """Stop PortAudio stream inside a COM-initialized thread scope."""
        with WindowsComApartmentScope():
            self._stream.stop()  # type: ignore[attr-defined]
        return True

    def close(self) -> bool:
        """Close PortAudio stream inside a COM-initialized thread scope."""
        with WindowsComApartmentScope():
            self._stream.close()  # type: ignore[attr-defined]
        return True

    def is_active(self) -> bool:
        """Return True when PortAudio stream is running."""
        with WindowsComApartmentScope():
            return bool(self._stream.active)  # type: ignore[attr-defined]


class SoundDeviceStreamFactory(IAudioStreamFactory):
    """Concrete sounddevice stream factory producing float32 PortAudio input streams."""

    def __init__(self, sounddevice_module: Any | None = None) -> None:
        self._sounddevice_module: Any | None = sounddevice_module

    def _resolve_sounddevice_module(self) -> ServiceResult[Any]:
        """Return injected sounddevice backend or lazily import sounddevice."""
        if self._sounddevice_module is not None:
            return ServiceResult.s_Ok(self._sounddevice_module)
        try:
            import sounddevice as sd
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Failed to import sounddevice: {exc}",
                code=StatusCode.ERROR,
            )
        return ServiceResult.s_Ok(sd)

    @classmethod
    def _query_max_input_channels(cls, sd_mod: Any, device_index: int | None) -> int:
        """Query max input channel count cleanly inside an active COM scope."""
        try:
            target_idx = device_index
            if target_idx is None:
                default_pair = sd_mod.default.device  # type: ignore[attr-defined]
                if default_pair and default_pair[0] is not None and int(default_pair[0]) >= 0:
                    target_idx = int(default_pair[0])
            if target_idx is None:
                return AudioEngineConstants.CHANNEL_COUNT
            dev_info = sd_mod.query_devices(target_idx)  # type: ignore[attr-defined]
            return int(dev_info.get("max_input_channels", AudioEngineConstants.CHANNEL_COUNT))
        except Exception:
            return AudioEngineConstants.CHANNEL_COUNT

    def open_input_stream(
        self,
        device_index: int | None,
        sample_rate: int,
        block_size: int,
        callback: Callable[[np.ndarray, int, object, object], bool],
    ) -> ServiceResult[IManagedAudioStream]:
        """Instantiate sounddevice.InputStream with mono/stereo and host-blocksize fallbacks."""
        with WindowsComApartmentScope():
            sd_res = self._resolve_sounddevice_module()
            sd = sd_res.m_get_data()
            if sd_res.m_is_err() or sd is None:
                return ServiceResult.s_Err(
                    sd_res.m_get_message(),
                    code=StatusCode.ERROR,
                )

            max_channels = self._query_max_input_channels(sd, device_index)
            candidates: list[tuple[int, int]] = [
                (AudioEngineConstants.CHANNEL_COUNT, block_size),
            ]
            if max_channels >= AudioEngineConstants.FALLBACK_STEREO_CHANNELS:
                candidates.append((AudioEngineConstants.FALLBACK_STEREO_CHANNELS, block_size))
            if block_size != AudioEngineConstants.FALLBACK_AUTO_BLOCKSIZE:
                candidates.append(
                    (
                        AudioEngineConstants.CHANNEL_COUNT,
                        AudioEngineConstants.FALLBACK_AUTO_BLOCKSIZE,
                    )
                )
                if max_channels >= AudioEngineConstants.FALLBACK_STEREO_CHANNELS:
                    candidates.append(
                        (
                            AudioEngineConstants.FALLBACK_STEREO_CHANNELS,
                            AudioEngineConstants.FALLBACK_AUTO_BLOCKSIZE,
                        )
                    )

            last_exc: Exception | None = None
            for channels, blk in candidates:
                try:
                    stream = sd.InputStream(
                        device=device_index,
                        samplerate=sample_rate,
                        blocksize=blk,
                        channels=channels,
                        dtype=AudioEngineConstants.FLOAT32_DTYPE,
                        callback=callback,
                    )
                    # PaStreamInfo reports the rate PortAudio actually runs the hardware at
                    # (sounddevice exposes it as stream.samplerate); a silent deviation from the
                    # request means resampling or clock drift the pipeline must not absorb.
                    actual_sr = int(stream.samplerate)
                    if actual_sr != sample_rate:
                        stream.close()
                        return ServiceResult.s_Err(
                            f"Hardware sample-rate mismatch: requested {sample_rate} Hz, "
                            f"negotiated {actual_sr} Hz on device index {device_index}. "
                            "Set the Windows audio format to match the engine configuration.",
                            code=StatusCode.ERROR,
                        )
                    # The callback block size is NOT verified here: sounddevice echoes the
                    # requested value and PortAudio may deliver other sizes anyway. The engine
                    # observes the delivered frame count in _on_input_callback instead; the SPSC
                    # ring decouples it from the fixed-size DSP worker blocks.
                    return ServiceResult.s_Ok(
                        SoundDeviceManagedStream(stream), "Input stream opened"
                    )
                except Exception as exc:
                    last_exc = exc

            return ServiceResult.s_Err(
                f"Failed to open hardware input stream: {last_exc}",
                code=StatusCode.ERROR,
            )


class AudioEngineService:
    """Real-time audio engine routing mic capture through DSP to browser monitor and recorder."""

    def __init__(
        self,
        pipeline: AudioPipelineService,
        telemetry: TelemetryCollectorService,
        browser_stream: BrowserAudioStreamService,
        recorder: DualTrackRecorderService | None = None,
        stream_factory: IAudioStreamFactory | None = None,
        config: AudioEngineConfig | None = None,
        loopback_service: LoopbackReferenceService | None = None,
    ) -> None:
        self._pipeline: AudioPipelineService = pipeline
        self.m_telemetry: TelemetryCollectorService = telemetry
        self._browser_stream: BrowserAudioStreamService = browser_stream
        self._recorder: DualTrackRecorderService | None = recorder
        self._stream_factory: IAudioStreamFactory = (
            stream_factory if stream_factory is not None else SoundDeviceStreamFactory()
        )
        self._config: AudioEngineConfig = config if config is not None else AudioEngineConfig()
        self._loopback: LoopbackReferenceService = (
            loopback_service
            if loopback_service is not None
            else LoopbackReferenceService(
                sample_rate=self._config.get_sample_rate(),
                block_size=self._config.get_buffer_size_samples(),
            )
        )
        self._loopback_desired: bool = self._loopback.is_enabled()
        self._loopback_endpoint: str = self._loopback.get_active_endpoint_id()
        self._status: AudioEngineStatus = AudioEngineStatus.NOT_INITIATED
        self._lifecycle_lock: threading.RLock = threading.RLock()

        self._in_ring: SpscRingBuffer = SpscRingBuffer(
            capacity=RingBufferConstants.DEFAULT_CAPACITY
        )
        self._resampler: StreamingResampler = StreamingResampler(
            src_rate=self._config.get_input_sample_rate(),
            dst_rate=self._config.get_sample_rate(),
        )
        self._scratch_in: np.ndarray = np.zeros(
            self._config.get_buffer_size_samples(),
            dtype=np.float32,
        )
        self._scratch_ref: np.ndarray = np.zeros(
            self._config.get_buffer_size_samples() * 2,
            dtype=np.float32,
        )
        self._input_stream: IManagedAudioStream | None = None
        self._worker_thread: threading.Thread | None = None
        self._stop_event: threading.Event = threading.Event()
        self._blocks_processed: int = 0
        self._negotiated_input_block_size: int = 0
        self._command_executor: WorkerCommandExecutor = WorkerCommandExecutor()
        self._dsp_error_count: int = 0
        self._dsp_consecutive_errors: int = 0
        self._last_dsp_error: str = NodeFaultConstants.NO_ERROR_TEXT
        self._last_dsp_error_ns: int = NodeFaultConstants.NEVER_NS

    def get_status(self) -> AudioEngineStatus:
        """Return current engine lifecycle status."""
        return self._status

    def is_running(self) -> bool:
        """Return True when input stream and DSP worker are actively running."""
        return self._status == AudioEngineStatus.RUNNING

    def get_config(self) -> AudioEngineConfig:
        """Return active immutable AudioEngineConfig."""
        return self._config

    def get_blocks_processed(self) -> int:
        """Return cumulative number of audio blocks processed by the DSP worker."""
        return self._blocks_processed

    def get_negotiated_input_block_size(self) -> int:
        """Return frames per block the hardware callback actually delivers (0 before first
        callback). PortAudio may call back with sizes other than the configured preset (e.g. the
        WASAPI host period); the SPSC ring absorbs the difference, so this is diagnostics only.
        """
        return self._negotiated_input_block_size

    def get_command_executor(self) -> INodeCommandExecutor:
        """Return the executor that applies node mutations on the DSP worker between blocks."""
        return self._command_executor

    def get_dsp_error_count(self) -> int:
        """Return contained node failures plus whole blocks dropped by an uncontained exception."""
        return self._dsp_error_count + self._pipeline.m_build_fault_summary().m_get_total_failures()

    def get_last_dsp_error(self) -> str:
        """Return the most recent DSP error (node or worker) as one bounded line (empty if none)."""
        return self._newest_error(self._pipeline.m_build_fault_summary())

    def _newest_error(self, summary: PipelineFaultSummary) -> str:
        """Pick the newer of the worker's own last error and the nodes' last error."""
        if summary.m_get_last_error_ns() > self._last_dsp_error_ns:
            return summary.m_get_last_error()
        return self._last_dsp_error

    def get_dsp_health(self) -> dict[str, object]:
        """Return the GET /api/state dsp_health payload: degraded flag and faulted node lists.

        Degraded means audio is flowing with reduced processing (a node is failing or auto-
        bypassed) or blocks are being dropped by an uncontained worker exception.
        """
        summary = self._pipeline.m_build_fault_summary()
        degraded = (
            self._dsp_consecutive_errors > 0
            or len(summary.m_get_bypassed_ids()) > 0
            or len(summary.m_get_failing_ids()) > 0
        )
        return {
            AudioEngineConstants.KEY_DEGRADED: degraded,
            AudioEngineConstants.KEY_CONSECUTIVE: self._dsp_consecutive_errors,
            AudioEngineConstants.KEY_BYPASSED_NODES: list(summary.m_get_bypassed_ids()),
            AudioEngineConstants.KEY_FAILING_NODES: list(summary.m_get_failing_ids()),
            AudioEngineConstants.KEY_FAULTED_NODES: list(summary.m_get_faulted_nodes()),
        }

    def get_loopback_service(self) -> LoopbackReferenceService:
        """Return associated LoopbackReferenceService instance."""
        return self._loopback

    def is_loopback_armed(self) -> bool:
        """Return True when speaker loopback capture is armed for live or next start."""
        return self._loopback_desired

    def arm_loopback_target(self, endpoint_id: str, enabled: bool) -> ServiceResult[bool]:
        """Arm loopback endpoint without starting COM capture until engine is running."""
        with self._lifecycle_lock:
            if self.is_running():
                return self.set_loopback_target(endpoint_id=endpoint_id, enabled=enabled)
            clean_id = (
                endpoint_id.strip()
                if endpoint_id and endpoint_id.strip()
                else WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID
            )
            self._loopback_endpoint = clean_id
            self._loopback_desired = enabled
            if not enabled:
                self._loopback.stop()
            return ServiceResult.s_Ok(True, AudioEngineConstants.MSG_LOOPBACK_ARMED)

    def set_loopback_target(self, endpoint_id: str, enabled: bool) -> ServiceResult[bool]:
        """Switch or toggle speaker loopback capture target without disturbing mic audio."""
        with self._lifecycle_lock:
            clean_id = (
                endpoint_id.strip()
                if endpoint_id and endpoint_id.strip()
                else WasapiLoopbackConstants.DEFAULT_ENDPOINT_ID
            )
            self._loopback_endpoint = clean_id
            res = self._loopback.set_target_device(endpoint_id=clean_id, enabled=enabled)
            self._loopback_desired = enabled and res.m_is_ok()
            return res

    def get_ring_metrics(self) -> dict[str, RingBufferMetrics]:
        """Return input and browser monitor ring buffer diagnostics."""
        return {
            AudioEngineConstants.KEY_INPUT_RING: self._in_ring.get_metrics(),
            AudioEngineConstants.KEY_BROWSER_RING: self._browser_stream.get_ring_metrics(),
        }

    def set_monitoring_enabled(self, enabled: bool) -> ServiceResult[bool]:
        """Toggle live browser page monitoring without restarting the hardware mic stream."""
        with self._lifecycle_lock:
            self._config = self._config.with_monitoring(enabled)
            if enabled:
                self._browser_stream.flush_ring()
            else:
                self._browser_stream.reset()
            return ServiceResult.s_Ok(enabled, "Browser monitoring state updated")

    def _on_input_callback(
        self,
        indata: np.ndarray,
        _frames: int,
        _time_info: object,
        _status: object,
    ) -> bool:
        """Hard real-time audio callback: converts to mono float32 and writes lock-free to SPSC
        ring.
        """
        if self._negotiated_input_block_size == 0:
            self._negotiated_input_block_size = int(indata.shape[0])
        mono = AudioFormatAdapter.s_ToFloat32Mono(indata, InputSampleType.FLOAT32)
        self._in_ring.write(mono)
        return True

    def _reallocate_buffers(self, cfg: AudioEngineConfig) -> bool:
        """Re-initialize pre-allocated buffers, resampler, and timing metadata while stopped."""
        self._in_ring.reset()
        self._browser_stream.set_sample_rate(cfg.get_sample_rate())
        self._scratch_in = np.zeros(cfg.get_buffer_size_samples(), dtype=np.float32)
        self._scratch_ref = np.zeros(cfg.get_buffer_size_samples() * 2, dtype=np.float32)
        self._loopback.update_sample_rate(
            sample_rate=cfg.get_sample_rate(),
            block_size=cfg.get_buffer_size_samples(),
        )
        self._resampler.m_configure(
            src_rate=cfg.get_input_sample_rate(),
            dst_rate=cfg.get_sample_rate(),
        )
        self._pipeline.m_update_sample_rate(cfg.get_sample_rate())
        self.m_telemetry.update_stream_timing(
            sample_rate=cfg.get_sample_rate(),
            buffer_size=cfg.get_buffer_size_samples(),
        )
        if self._recorder is not None:
            self._recorder.set_sample_rate(cfg.get_sample_rate())
        return True

    def start(self) -> ServiceResult[bool]:
        """Open hardware mic input stream and start background DSP worker thread."""
        with self._lifecycle_lock:
            if self._status == AudioEngineStatus.RUNNING:
                return ServiceResult.s_Ok(True, AudioEngineConstants.MSG_ALREADY_RUNNING)

            val_res = self._config.validate()
            if val_res.m_is_err():
                return val_res

            self._status = AudioEngineStatus.STARTING
            self._reallocate_buffers(self._config)

            open_res = self._stream_factory.open_input_stream(
                device_index=self._config.get_input_device_index(),
                sample_rate=self._config.get_input_sample_rate(),
                block_size=self._config.get_buffer_size_samples(),
                callback=self._on_input_callback,
            )
            stream_handle = open_res.m_get_data()
            if open_res.m_is_err() or stream_handle is None:
                self._status = AudioEngineStatus.ERROR
                return ServiceResult.s_Err(
                    open_res.m_get_message(),
                    code=StatusCode.ERROR,
                    data=False,
                )

            new_worker: threading.Thread | None = None
            try:
                self._input_stream = stream_handle
                self._stop_event.clear()
                new_worker = threading.Thread(
                    target=self._dsp_worker_loop,
                    name=AudioEngineConstants.WORKER_THREAD_NAME,
                    daemon=True,
                )
                self._worker_thread = new_worker
                self._command_executor.attach_worker(new_worker)
                new_worker.start()
                self._input_stream.start()
                if self._loopback_desired and not self._loopback.is_enabled():
                    self._loopback.set_target_device(
                        endpoint_id=self._loopback_endpoint,
                        enabled=True,
                    )
                self._status = AudioEngineStatus.RUNNING
                return ServiceResult.s_Ok(True, AudioEngineConstants.MSG_STARTED)
            except Exception as exc:
                self._stop_event.set()
                if new_worker is not None:
                    self._command_executor.detach_worker(new_worker)
                if self._input_stream is not None:
                    with contextlib.suppress(Exception):
                        self._input_stream.close()
                    self._input_stream = None
                self._status = AudioEngineStatus.ERROR
                return ServiceResult.s_Err(
                    f"Failed to activate audio stream: {exc}",
                    code=StatusCode.ERROR,
                    data=False,
                )

    def stop(self) -> ServiceResult[bool]:
        """Stop hardware input callbacks, terminate DSP worker thread, and release resources."""
        with self._lifecycle_lock:
            if self._status in (AudioEngineStatus.NOT_INITIATED, AudioEngineStatus.STOPPED):
                self._status = AudioEngineStatus.STOPPED
                return ServiceResult.s_Ok(True, AudioEngineConstants.MSG_STOPPED)

            self._status = AudioEngineStatus.STOPPING
            self._stop_event.set()

            if self._input_stream is not None:
                try:
                    self._input_stream.stop()
                finally:
                    self._input_stream.close()
                self._input_stream = None
                self._negotiated_input_block_size = 0

            stopping_worker = self._worker_thread
            if stopping_worker is not None and stopping_worker.is_alive():
                stopping_worker.join(timeout=AudioEngineConstants.STOP_JOIN_TIMEOUT_S)
            self._worker_thread = None
            if stopping_worker is not None:
                self._command_executor.detach_worker(stopping_worker)

            self._loopback.stop()
            self._status = AudioEngineStatus.STOPPED
            return ServiceResult.s_Ok(True, AudioEngineConstants.MSG_STOPPED)

    def reconfigure(self, new_config: AudioEngineConfig) -> ServiceResult[bool]:
        """Atomically apply new mic/buffer config; rolls back to prior working config on failure."""
        with self._lifecycle_lock:
            val_res = new_config.validate()
            if val_res.m_is_err():
                return val_res

            prev_config = self._config
            was_running = self.is_running()
            self._status = AudioEngineStatus.RECONFIGURING

            if was_running:
                self.stop()

            self._config = new_config
            self._reallocate_buffers(new_config)

            if not was_running:
                self._status = AudioEngineStatus.STOPPED
                return ServiceResult.s_Ok(True, AudioEngineConstants.MSG_STAGED)

            start_res = self.start()
            if start_res.m_is_err():
                self._config = prev_config
                self._reallocate_buffers(prev_config)
                self.start()
                return ServiceResult.s_Err(
                    f"{AudioEngineConstants.MSG_ROLLBACK}: {start_res.m_get_message()}",
                    code=StatusCode.ERROR,
                    data=False,
                )

            return ServiceResult.s_Ok(True, AudioEngineConstants.MSG_RECONFIGURED)

    def _record_dsp_error(self, exc: Exception) -> bool:
        """Count a block dropped by an exception no node contained (no logging)."""
        self._dsp_error_count += 1
        self._dsp_consecutive_errors += 1
        self._last_dsp_error = DspErrorText.s_Format(exc)
        self._last_dsp_error_ns = time.monotonic_ns()
        return True

    def _process_one_block(self) -> bool:
        """Evaluate DAG + audition for one mic block and route it to monitor or A/B recorder."""
        self._in_ring.read_into(self._scratch_in)
        raw_norm = self._resampler.m_process(self._scratch_in)
        ref_len = int(raw_norm.shape[0])
        if self._scratch_ref.shape[0] < ref_len:
            self._scratch_ref = np.zeros(ref_len, dtype=np.float32)
        ref_view = self._scratch_ref[:ref_len]
        ref_has_signal = self._loopback.read_aligned_block(ref_view, ref_len)

        t_start = time.perf_counter_ns()
        block_out = self._pipeline.m_process_block(
            raw_norm,
            far_end_reference=ref_view,
            ref_has_signal=ref_has_signal,
        )
        total_ns = time.perf_counter_ns() - t_start

        monitor_buf = block_out.m_get_monitor_buffer()

        # Exclusive branch: Dual-track A/B recording suppresses live browser monitoring
        if self._recorder is not None and self._recorder.is_recording():
            self._recorder.push_aligned_pair(raw_norm, monitor_buf)
        elif (
            self._config.is_monitor_enabled()
            and self._config.get_monitor_target() == MonitorOutputTarget.BROWSER_PAGE
        ):
            self._browser_stream.push_monitor_block(monitor_buf)

        self.m_telemetry.collect_cycle(
            input_buffer=raw_norm,
            output_buffer=monitor_buf,
            total_dsp_ns=total_ns,
            executed_nodes=block_out.m_get_executed_nodes(),
            ring_metrics=self.get_ring_metrics(),
            audition_label=block_out.m_get_audition_label(),
            audition_nodes=block_out.m_get_audition_nodes(),
        )
        self._blocks_processed += 1
        return True

    def _dsp_worker_loop(self) -> int:
        """Apply queued node commands between blocks, then pull and process mic blocks.

        Node exceptions are contained inside AudioNode.process (fail-over output + circuit
        breaker); an exception that escapes the nodes drops only that block and is counted.
        """
        block_size = self._config.get_buffer_size_samples()
        this_worker = threading.current_thread()
        try:
            while not self._stop_event.is_set() and self._command_executor.is_attached_worker(
                this_worker
            ):
                self._command_executor.drain()
                if self._in_ring.available_read() < block_size:
                    time.sleep(AudioEngineConstants.WORKER_IDLE_SLEEP_S)
                    continue
                try:
                    self._process_one_block()
                    self._dsp_consecutive_errors = 0
                except Exception as exc:
                    self._record_dsp_error(exc)
                    time.sleep(AudioEngineConstants.WORKER_IDLE_SLEEP_S)
        finally:
            self._command_executor.detach_worker(this_worker)
        return self._blocks_processed


__all__ = [
    "AudioEngineStatus",
    "BufferSizePreset",
    "MonitorOutputTarget",
    "AudioEngineConstants",
    "AudioEngineConfig",
    "IManagedAudioStream",
    "IAudioStreamFactory",
    "SoundDeviceManagedStream",
    "SoundDeviceStreamFactory",
    "AudioEngineService",
]
