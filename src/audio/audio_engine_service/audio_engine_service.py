"""Real-time audio engine routing mic capture through DSP to browser monitor and recorder."""

from __future__ import annotations

import threading
import time
from dataclasses import replace

import numpy as np

from src.audio.audio_engine_config import AudioEngineConfig
from src.audio.audio_engine_constants import AudioEngineConstants
from src.audio.audio_engine_service.utils import (
    Audio_Build_Dsp_Health_Dict,
    Audio_Close_Input,
    Audio_Ensure_Input_Ring,
    Audio_Is_Worker_Alive,
    Audio_Log_Error_Result,
    Audio_Process_Engine_Block,
    Audio_Reset_Engine_Buffers,
    Audio_Retire_Worker,
    Audio_Run_At_Audio_Priority,
)
from src.audio.browser_audio_stream_service import BrowserAudioStreamService
from src.audio.dual_track_recorder_service import DualTrackRecorderService
from src.audio.enums import AudioEngineStatus, ReconfigureOutcome
from src.audio.hardware_output_bus import HardwareOutputBus
from src.audio.i_audio_stream_factory import IAudioStreamFactory
from src.audio.i_managed_audio_stream import IManagedAudioStream
from src.audio.i_node_command_executor import INodeCommandExecutor
from src.audio.loopback_reference_service import LoopbackReferenceService
from src.audio.loopback_target import LoopbackTarget
from src.audio.sound_device_stream_factory import SoundDeviceStreamFactory
from src.audio.worker_command_executor import WorkerCommandExecutor
from src.dsp_core import DspErrorText, DspLog, NodeFaultConstants, ServiceResult
from src.dsp_graph import AudioPipelineService, PipelineFaultSummary
from src.dsp_math import (
    AudioFormatAdapter,
    InputSampleType,
    RingBufferMetrics,
    SpscRingBuffer,
    StreamingResampler,
)
from src.visualizer import TelemetryCollectorService


class AudioEngineService:
    """Real-time audio engine orchestrating capture, SPSC transport, DSP worker, and monitoring."""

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
        """Initialize real-time engine buffers, resampler, worker executor, and loopback."""
        try:
            self.__m_pipeline: AudioPipelineService = pipeline
            self.__m_telemetry: TelemetryCollectorService = telemetry
            self.__m_browser_stream: BrowserAudioStreamService = browser_stream
            self.__m_recorder: DualTrackRecorderService | None = recorder
            self.__m_stream_factory: IAudioStreamFactory = (
                stream_factory or SoundDeviceStreamFactory()
            )
            self.__m_config: AudioEngineConfig = config or AudioEngineConfig()
            self.m_output_bus: HardwareOutputBus = HardwareOutputBus(self.__m_stream_factory)
            block_size = self.__m_config.m_get_buffer_size_samples()
            self.__m_loopback: LoopbackReferenceService = (
                loopback_service
                or LoopbackReferenceService(None, self.__m_config.m_sample_rate, block_size)
            )
            self.__m_loopback_target: LoopbackTarget = LoopbackTarget(
                self.__m_loopback.m_get_active_endpoint_id(), self.__m_loopback.m_is_enabled()
            )
            self.__m_status: AudioEngineStatus = AudioEngineStatus.NOT_INITIATED
            self.__m_lifecycle_lock: threading.RLock = threading.RLock()
            self.__m_in_ring: SpscRingBuffer = Audio_Ensure_Input_Ring(None, block_size)
            self.__m_input_overflows: int = 0
            self.__m_resampler: StreamingResampler = StreamingResampler(
                src_rate=self.__m_config.m_input_sample_rate,
                dst_rate=self.__m_config.m_sample_rate,
            )
            self.__m_scratch_in: np.ndarray = np.zeros(block_size, dtype=np.float32)
            self.__m_scratch_ref: np.ndarray = np.zeros(block_size * 2, dtype=np.float32)
            self.__m_input_stream: IManagedAudioStream | None = None
            self.m_worker_thread: threading.Thread | None = None
            self.__m_stop_event: threading.Event = threading.Event()
            self.__m_blocks_processed: int = 0
            self.__m_command_executor: WorkerCommandExecutor = WorkerCommandExecutor()
            self.__m_dsp_error_count: int = 0
            self.__m_dsp_consecutive_errors: int = 0
            self.__m_last_dsp_error: str = NodeFaultConstants.NO_ERROR_TEXT
            self.__m_last_dsp_error_ns: int = NodeFaultConstants.NEVER_NS
        except Exception as exc:
            raise RuntimeError(f"Failed initializing AudioEngineService: {exc}") from exc
        finally:
            pass

    def m_get_status(self) -> AudioEngineStatus:
        """Return current engine lifecycle status."""
        try:
            return self.__m_status
        except Exception:
            return AudioEngineStatus.ERROR
        finally:
            pass

    def m_is_running(self) -> bool:
        """Return True when input stream and DSP worker are actively running."""
        try:
            return self.__m_status == AudioEngineStatus.RUNNING
        except Exception:
            return False
        finally:
            pass

    def m_get_config(self) -> AudioEngineConfig:
        """Return active immutable AudioEngineConfig."""
        try:
            return self.__m_config
        except Exception:
            return AudioEngineConfig()
        finally:
            pass

    def m_get_blocks_processed(self) -> int:
        """Return cumulative number of audio blocks processed by the DSP worker."""
        try:
            return self.__m_blocks_processed
        except Exception:
            return 0
        finally:
            pass

    def m_get_input_latency_ms(self) -> float:
        """Return the delay the open microphone stream reports; 0.0 without a stream."""
        try:
            stream = self.__m_input_stream
            return stream.m_get_latency_ms() if stream is not None else 0.0
        except Exception as exc:
            raise RuntimeError(f"Microphone delay unavailable: {exc}") from exc
        finally:
            pass

    def m_get_command_executor(self) -> INodeCommandExecutor:
        """Return executor applying node mutations on the DSP worker between blocks."""
        try:
            return self.__m_command_executor
        except Exception as exc:
            raise RuntimeError(f"Command executor unavailable: {exc}") from exc
        finally:
            pass

    def m_get_dsp_error_count(self) -> int:
        """Return contained node failures plus whole blocks dropped by escaped exceptions."""
        try:
            return (
                self.__m_dsp_error_count
                + self.__m_pipeline.m_build_fault_summary().m_get_total_failures()
            )
        except Exception as exc:  # the own count alone would hide the failed nodes
            raise RuntimeError(f"DSP error count unavailable: {exc}") from exc
        finally:
            pass

    def m_get_last_dsp_error(self) -> str:
        """Return most recent DSP error (node or worker) as one bounded line."""
        try:
            summary = self.__m_pipeline.m_build_fault_summary()
            if summary.m_get_last_error_ns() > self.__m_last_dsp_error_ns:
                return summary.m_get_last_error()
            return self.__m_last_dsp_error
        except Exception:
            return self.__m_last_dsp_error
        finally:
            pass

    def m_get_dsp_health(self) -> dict[str, object]:
        """Return GET /api/state dsp_health payload."""
        try:
            return Audio_Build_Dsp_Health_Dict(
                self.__m_pipeline.m_build_fault_summary(), self.__m_dsp_consecutive_errors
            )
        except Exception:
            return Audio_Build_Dsp_Health_Dict(
                PipelineFaultSummary([]), self.__m_dsp_consecutive_errors
            )
        finally:
            pass

    def m_get_loopback_service(self) -> LoopbackReferenceService:
        """Return associated LoopbackReferenceService instance."""
        try:
            return self.__m_loopback
        except Exception as exc:
            raise RuntimeError(f"Loopback service unavailable: {exc}") from exc
        finally:
            pass

    def m_is_loopback_wanted(self) -> bool:
        """Return True when speaker loopback capture is wanted, running or not."""
        try:
            return self.__m_loopback_target.m_should_run
        except Exception:
            return False
        finally:
            pass

    def m_set_loopback_target(self, target: LoopbackTarget) -> ServiceResult[bool]:
        """Remember which speaker to capture; it is captured only while the engine runs.

        The wish stays also when the speaker cannot be opened: it is retried.
        """
        try:
            with self.__m_lifecycle_lock:
                self.__m_loopback_target = target
                if self.m_is_running() and target.m_should_run:
                    return self.__m_loopback.m_start_capture(target.m_device)
                self.__m_loopback.m_stop()
                if target.m_should_run:
                    return ServiceResult.s_Ok(True, AudioEngineConstants.MSG_LOOPBACK_ARMED)
                return ServiceResult.s_Ok(True, AudioEngineConstants.MSG_LOOPBACK_OFF)
        except Exception as exc:
            return ServiceResult.s_Err(f"Set loopback target failed: {exc}", data=False)
        finally:
            pass

    def m_get_ring_metrics(self) -> dict[str, RingBufferMetrics]:
        """Return the counters of both rings, and what Windows lost before the input ring."""
        try:
            return {
                AudioEngineConstants.KEY_MICROPHONE: RingBufferMetrics(
                    0, 0, overrun_count=self.__m_input_overflows, underrun_count=0
                ),
                AudioEngineConstants.KEY_INPUT_RING: self.__m_in_ring.m_get_metrics(),
                AudioEngineConstants.KEY_BROWSER_RING: self.__m_browser_stream.m_get_ring_metrics(),
            }
        except Exception:
            return {}
        finally:
            pass

    def m_set_monitoring_enabled(self, enabled: bool) -> ServiceResult[bool]:
        """Toggle live browser page monitoring without restarting mic stream."""
        try:
            with self.__m_lifecycle_lock:
                self.__m_config = replace(self.__m_config, m_monitor_enabled=enabled)
                if enabled:
                    self.__m_browser_stream.m_flush_ring()
                else:
                    self.__m_browser_stream.m_reset()
                return ServiceResult.s_Ok(enabled, AudioEngineConstants.MSG_MONITORING_UPDATED)
        except Exception as exc:
            return ServiceResult.s_Err(f"Toggle monitoring failed: {exc}", data=False)
        finally:
            pass

    def __m_on_input_callback(
        self, indata: np.ndarray, _frames: int, _time_info: object, status: object
    ) -> bool:
        """Hard real-time audio callback: converts to mono float32 lock-free."""
        try:
            if getattr(status, "input_overflow", False):  # sound lost before it came here
                self.__m_input_overflows += 1
            mono = AudioFormatAdapter.s_ToFloat32Mono(indata, InputSampleType.FLOAT32)
            self.__m_in_ring.m_write(mono)
            return True
        except Exception:
            return True
        finally:
            pass

    def __m_reallocate_buffers(self, cfg: AudioEngineConfig) -> ServiceResult[bool]:
        """Prepare buffers, resampler and node rates for cfg, serialized with inline commands."""
        try:
            prepared = self.__m_command_executor.m_run_exclusive(
                lambda: Audio_Reset_Engine_Buffers(
                    cfg, self.__m_in_ring, self.__m_browser_stream, self.__m_loopback,
                    self.__m_resampler, self.__m_pipeline, self.__m_telemetry, self.__m_recorder,
                )
            )
            self.__m_in_ring, self.__m_scratch_in, self.__m_scratch_ref = prepared
            return ServiceResult.s_Ok(True)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), data=False)
        finally:
            pass

    @Audio_Log_Error_Result
    def m_start(self) -> ServiceResult[bool]:
        """Open hardware mic input stream and start background DSP worker thread."""
        try:
            with self.__m_lifecycle_lock:
                if self.__m_status == AudioEngineStatus.RUNNING:
                    return ServiceResult.s_Ok(True, AudioEngineConstants.MSG_ALREADY_RUNNING)
                config = self.__m_config
                if (valid := config.m_validate()).m_is_err():
                    return valid
                if Audio_Is_Worker_Alive(self.m_worker_thread):
                    return ServiceResult.s_Err(AudioEngineConstants.MSG_WORKER_STUCK, data=False)
                self.__m_status = AudioEngineStatus.STARTING
                prepared = self.__m_reallocate_buffers(config)
                if prepared.m_is_err():
                    self.__m_status = AudioEngineStatus.ERROR
                    return prepared
                open_res = self.__m_stream_factory.m_open_input_stream(
                    device_index=config.m_input_device_index,
                    sample_rate=config.m_input_sample_rate,
                    block_size=config.m_get_buffer_size_samples(),
                    callback=self.__m_on_input_callback,
                )
                stream_handle = open_res.m_get_data()
                if open_res.m_is_err() or stream_handle is None:
                    self.__m_status = AudioEngineStatus.ERROR
                    return ServiceResult.s_Err(open_res.m_get_message(), data=False)

                new_worker: threading.Thread | None = None
                try:
                    self.__m_input_stream = stream_handle
                    self.__m_stop_event.clear()
                    new_worker = threading.Thread(
                        target=Audio_Run_At_Audio_Priority, args=(self.__m_dsp_worker_loop,),
                        name=AudioEngineConstants.WORKER_THREAD_NAME, daemon=True,
                    )
                    self.m_worker_thread = new_worker
                    if not self.__m_command_executor.m_attach_worker(new_worker):
                        raise RuntimeError(AudioEngineConstants.MSG_WORKER_NOT_ATTACHED)
                    self.__m_pipeline.m_start_async_workers()
                    new_worker.start()
                    if not self.__m_input_stream.m_start():
                        raise RuntimeError(AudioEngineConstants.MSG_INPUT_NOT_STARTED)
                    if self.__m_loopback_target.m_should_run:
                        self.__m_loopback.m_start_capture(self.__m_loopback_target.m_device)
                    self.__m_status = AudioEngineStatus.RUNNING
                    return ServiceResult.s_Ok(True, AudioEngineConstants.MSG_STARTED)
                except Exception as exc:
                    self.__m_stop_event.set()
                    if Audio_Retire_Worker(
                        new_worker, self.__m_command_executor, self.__m_pipeline
                    ):
                        self.m_worker_thread = None
                    Audio_Close_Input(self.__m_input_stream)
                    self.__m_input_stream = None
                    self.__m_status = AudioEngineStatus.ERROR
                    return ServiceResult.s_Err(f"Audio stream start failed: {exc}", data=False)
        except Exception as exc:
            return ServiceResult.s_Err(f"Audio engine start failed: {exc}", data=False)
        finally:
            pass

    @Audio_Log_Error_Result
    def m_stop(
        self, end_status: AudioEngineStatus = AudioEngineStatus.STOPPED
    ) -> ServiceResult[bool]:
        """Stop callbacks and the DSP worker; end in end_status (INPUT_LOST: mic died, KD-017)."""
        try:
            with self.__m_lifecycle_lock:
                if self.__m_status in (AudioEngineStatus.NOT_INITIATED, AudioEngineStatus.STOPPED):
                    self.__m_loopback.m_stop()
                    self.__m_status = AudioEngineStatus.STOPPED
                    return ServiceResult.s_Ok(True, AudioEngineConstants.MSG_STOPPED)

                self.__m_status = AudioEngineStatus.STOPPING
                self.__m_stop_event.set()
                Audio_Close_Input(self.__m_input_stream)
                self.__m_input_stream = None
                retired = Audio_Retire_Worker(
                    self.m_worker_thread, self.__m_command_executor, self.__m_pipeline
                )
                self.__m_loopback.m_stop()
                if not retired:
                    self.__m_status = end_status.m_after_stuck_stop()
                    return ServiceResult.s_Err(AudioEngineConstants.MSG_WORKER_STUCK, data=False)
                self.m_worker_thread = None
                self.__m_status = end_status
                return ServiceResult.s_Ok(True, AudioEngineConstants.MSG_STOPPED)
        except Exception as exc:
            self.__m_status = AudioEngineStatus.ERROR
            return ServiceResult.s_Err(f"Audio engine stop failed: {exc}", data=False)
        finally:
            pass

    def m_reconfigure(self, new_config: AudioEngineConfig) -> ServiceResult[ReconfigureOutcome]:
        """Apply a config or go back; a restart that comes late uses the config of before."""
        try:
            with self.__m_lifecycle_lock:
                return self.__m_change_config(new_config, late_config=self.__m_config)
        except Exception:
            raise
        finally:
            pass

    def m_reconfigure_saved(self, config: AudioEngineConfig) -> ServiceResult[ReconfigureOutcome]:
        """Apply a config the settings already hold, so a late restart uses it too (KD-047)."""
        try:
            with self.__m_lifecycle_lock:
                return self.__m_change_config(config, late_config=config)
        except Exception:
            raise
        finally:
            pass

    @Audio_Log_Error_Result
    def __m_change_config(
        self, new_config: AudioEngineConfig, late_config: AudioEngineConfig
    ) -> ServiceResult[ReconfigureOutcome]:
        """Restart with new_config, or with the present one when that fails (lock held)."""
        try:
            if (valid := new_config.m_validate()).m_is_err():
                return valid.m_as_error(ReconfigureOutcome.REFUSED)
            prev_config = self.__m_config
            was_running = self.__m_status.m_owes_audio()  # a lost mic restarts here
            if not was_running and Audio_Is_Worker_Alive(self.m_worker_thread):
                self.__m_config = late_config
                return ServiceResult.s_Err(
                    AudioEngineConstants.MSG_WORKER_STUCK, data=ReconfigureOutcome.DEFERRED
                )
            self.__m_status = AudioEngineStatus.RECONFIGURING
            if was_running and (stopped := self.m_stop()).m_is_err():
                self.__m_status = AudioEngineStatus.INPUT_LOST  # restart still owed (KD-027)
                self.__m_config = late_config
                return stopped.m_as_error(ReconfigureOutcome.DEFERRED)

            self.__m_config = new_config
            if not was_running:
                staged = self.__m_reallocate_buffers(new_config)  # a start does it otherwise
                self.__m_status = AudioEngineStatus.STOPPED
                if staged.m_is_err():
                    self.__m_config = prev_config
                    return staged.m_as_error(ReconfigureOutcome.REFUSED)
                return ServiceResult.s_Ok(
                    ReconfigureOutcome.STAGED, AudioEngineConstants.MSG_STAGED
                )
            if (started := self.m_start()).m_is_ok():
                return ServiceResult.s_Ok(
                    ReconfigureOutcome.APPLIED, AudioEngineConstants.MSG_RECONFIGURED
                )
            self.__m_config = prev_config
            outcome, reason = ReconfigureOutcome.ROLLED_BACK, AudioEngineConstants.MSG_ROLLBACK
            if self.m_start().m_is_err():
                self.__m_status = AudioEngineStatus.INPUT_LOST  # still owed (KD-027)
                outcome = ReconfigureOutcome.STOPPED
                reason = AudioEngineConstants.MSG_ROLLBACK_FAILED
            return ServiceResult.s_Err(f"{reason}: {started.m_get_message()}", data=outcome)
        except Exception as exc:
            message = f"Reconfigure failed: {exc}"
            return ServiceResult.s_Err(message, data=ReconfigureOutcome.STOPPED)
        finally:
            pass

    def m_record_dsp_error(self, exc: Exception) -> bool:
        """Count a block dropped by an exception no node contained."""
        try:
            self.__m_dsp_error_count += 1
            self.__m_dsp_consecutive_errors += 1
            self.__m_last_dsp_error = DspErrorText.s_Format(exc)
            self.__m_last_dsp_error_ns = time.monotonic_ns()
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_dsp_worker_loop(self) -> int:
        """Apply queued node commands between blocks, then pull and process mic blocks."""
        block_size = self.__m_config.m_get_buffer_size_samples()
        this_worker = threading.current_thread()
        DspLog.s_MarkRealtimeThread()
        try:
            while (
                not self.__m_stop_event.is_set()
                and self.__m_command_executor.m_is_attached_worker(this_worker)
            ):
                self.__m_command_executor.m_drain()
                if self.__m_in_ring.m_available_read() < block_size:
                    time.sleep(AudioEngineConstants.WORKER_IDLE_SLEEP_S)
                    continue
                try:
                    self.__m_scratch_ref = Audio_Process_Engine_Block(
                        self.__m_config, self.__m_in_ring, self.__m_scratch_in,
                        self.__m_scratch_ref, self.__m_resampler, self.__m_loopback,
                        self.__m_pipeline, self.__m_recorder, self.__m_browser_stream,
                        self.m_output_bus, self.__m_telemetry, self.m_get_ring_metrics,
                    )
                    self.__m_blocks_processed += 1
                    self.__m_dsp_consecutive_errors = 0
                except Exception as exc:
                    self.m_record_dsp_error(exc)
                    time.sleep(AudioEngineConstants.WORKER_IDLE_SLEEP_S)
            return self.__m_blocks_processed
        except Exception as exc:
            self.m_record_dsp_error(exc)  # the probe logs it: this thread writes no log
            return self.__m_blocks_processed
        finally:
            DspLog.s_UnmarkRealtimeThread()
            self.__m_command_executor.m_detach_worker(this_worker)
