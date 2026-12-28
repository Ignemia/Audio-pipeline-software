"""Real-time audio engine routing mic capture through DSP to browser monitor and recorder."""

from __future__ import annotations

import threading
import time
from typing import TYPE_CHECKING

import numpy as np

from src.audio.audio_engine_config import AudioEngineConfig
from src.audio.audio_engine_constants import AudioEngineConstants
from src.audio.audio_engine_service.utils import (
    Audio_Build_Dsp_Health_Dict,
    Audio_Clean_Endpoint_Id,
    Audio_Close_Stream_Handles,
    Audio_Ensure_Input_Ring,
    Audio_Is_Worker_Alive,
    Audio_Owes_Audio,
    Audio_Process_Engine_Block,
    Audio_Reset_Engine_Buffers,
    Audio_Retire_Worker,
    Audio_Run_At_Audio_Priority,
    Audio_Stuck_Status,
)
from src.audio.dual_track_recorder_service import DualTrackRecorderService
from src.audio.enums import AudioEngineStatus
from src.audio.hardware_output_bus import HardwareOutputBus
from src.audio.i_audio_stream_factory import IAudioStreamFactory
from src.audio.i_managed_audio_stream import IManagedAudioStream
from src.audio.i_node_command_executor import INodeCommandExecutor
from src.audio.loopback_reference_service import LoopbackReferenceService
from src.audio.ring_buffer_metrics import RingBufferMetrics
from src.audio.sound_device_stream_factory import SoundDeviceStreamFactory
from src.audio.spsc_ring_buffer import SpscRingBuffer
from src.audio.worker_command_executor import WorkerCommandExecutor
from src.dsp_core import DspErrorText, DspLog, NodeFaultConstants, ServiceResult
from src.dsp_graph import AudioPipelineService, PipelineFaultSummary
from src.dsp_math import AudioFormatAdapter, InputSampleType, StreamingResampler
from src.visualizer import TelemetryCollectorService

if TYPE_CHECKING:
    from src.api import BrowserAudioStreamService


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
            self.m_telemetry: TelemetryCollectorService = telemetry
            self.m_browser_stream: BrowserAudioStreamService = browser_stream
            self.__m_recorder: DualTrackRecorderService | None = recorder
            self.__m_stream_factory: IAudioStreamFactory = (
                stream_factory if stream_factory is not None else SoundDeviceStreamFactory()
            )
            self.__m_config: AudioEngineConfig = (
                config if config is not None else AudioEngineConfig()
            )
            self.m_output_bus: HardwareOutputBus = HardwareOutputBus(self.__m_stream_factory)
            self.__m_loopback: LoopbackReferenceService = (
                loopback_service
                if loopback_service is not None
                else LoopbackReferenceService(
                    sample_rate=self.__m_config.m_get_sample_rate(),
                    block_size=self.__m_config.m_get_buffer_size_samples(),
                )
            )
            self.__m_loopback_desired: bool = self.__m_loopback.m_is_enabled()
            self.__m_loopback_endpoint: str = self.__m_loopback.m_get_active_endpoint_id()
            self.__m_status: AudioEngineStatus = AudioEngineStatus.NOT_INITIATED
            self.__m_lifecycle_lock: threading.RLock = threading.RLock()
            self.__m_in_ring: SpscRingBuffer = Audio_Ensure_Input_Ring(
                None, self.__m_config.m_get_buffer_size_samples()
            )
            self.__m_resampler: StreamingResampler = StreamingResampler(
                src_rate=self.__m_config.m_get_input_sample_rate(),
                dst_rate=self.__m_config.m_get_sample_rate(),
            )
            self.__m_scratch_in: np.ndarray = np.zeros(
                self.__m_config.m_get_buffer_size_samples(), dtype=np.float32
            )
            self.__m_scratch_ref: np.ndarray = np.zeros(
                self.__m_config.m_get_buffer_size_samples() * 2, dtype=np.float32
            )
            self.m_input_stream: IManagedAudioStream | None = None
            self.m_worker_thread: threading.Thread | None = None
            self.__m_stop_event: threading.Event = threading.Event()
            self.__m_blocks_processed: int = 0
            self.__m_negotiated_input_block_size: int = 0
            self.m_command_executor: WorkerCommandExecutor = WorkerCommandExecutor()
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

    def m_get_negotiated_input_block_size(self) -> int:
        """Return frames per block actually delivered by hardware callback."""
        try:
            return self.__m_negotiated_input_block_size
        except Exception:
            return 0
        finally:
            pass

    def m_get_command_executor(self) -> INodeCommandExecutor:
        """Return executor applying node mutations on the DSP worker between blocks."""
        try:
            return self.m_command_executor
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
        except Exception:
            return self.__m_dsp_error_count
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

    def m_is_loopback_armed(self) -> bool:
        """Return True when speaker loopback capture is armed."""
        try:
            return self.__m_loopback_desired
        except Exception:
            return False
        finally:
            pass

    def m_arm_loopback_target(self, endpoint_id: str, enabled: bool) -> ServiceResult[bool]:
        """Arm loopback endpoint without starting COM capture until engine is running."""
        try:
            with self.__m_lifecycle_lock:
                if self.m_is_running():
                    return self.m_set_loopback_target(endpoint_id=endpoint_id, enabled=enabled)
                clean_id = Audio_Clean_Endpoint_Id(endpoint_id)
                self.__m_loopback_endpoint = clean_id
                self.__m_loopback_desired = enabled
                if not enabled:
                    self.__m_loopback.m_stop()
                return ServiceResult.s_Ok(True, AudioEngineConstants.MSG_LOOPBACK_ARMED)
        except Exception as exc:
            return ServiceResult.s_Err(f"Arm loopback failed: {exc}", data=False)
        finally:
            pass

    def m_set_loopback_target(self, endpoint_id: str, enabled: bool) -> ServiceResult[bool]:
        """Switch or toggle speaker loopback capture target cleanly."""
        try:
            with self.__m_lifecycle_lock:
                clean_id = Audio_Clean_Endpoint_Id(endpoint_id)
                self.__m_loopback_endpoint = clean_id
                res = self.__m_loopback.m_set_target_device(endpoint_id=clean_id, enabled=enabled)
                self.__m_loopback_desired = enabled  # kept on failure: it is retried
                return res
        except Exception as exc:
            return ServiceResult.s_Err(f"Set loopback target failed: {exc}", data=False)
        finally:
            pass

    def m_get_ring_metrics(self) -> dict[str, RingBufferMetrics]:
        """Return input and browser monitor ring buffer diagnostics."""
        try:
            return {
                AudioEngineConstants.KEY_INPUT_RING: self.__m_in_ring.m_get_metrics(),
                AudioEngineConstants.KEY_BROWSER_RING: self.m_browser_stream.m_get_ring_metrics(),
            }
        except Exception:
            return {}
        finally:
            pass

    def m_set_monitoring_enabled(self, enabled: bool) -> ServiceResult[bool]:
        """Toggle live browser page monitoring without restarting mic stream."""
        try:
            with self.__m_lifecycle_lock:
                self.__m_config = self.__m_config.m_with_monitoring(enabled)
                if enabled:
                    self.m_browser_stream.m_flush_ring()
                else:
                    self.m_browser_stream.m_reset()
                return ServiceResult.s_Ok(enabled, AudioEngineConstants.MSG_MONITORING_UPDATED)
        except Exception as exc:
            return ServiceResult.s_Err(f"Toggle monitoring failed: {exc}", data=False)
        finally:
            pass

    def __m_on_input_callback(
        self,
        indata: np.ndarray,
        _frames: int,
        _time_info: object,
        _status: object,
    ) -> bool:
        """Hard real-time audio callback: converts to mono float32 lock-free."""
        try:
            if self.__m_negotiated_input_block_size == 0:
                self.__m_negotiated_input_block_size = int(indata.shape[0])
            mono = AudioFormatAdapter.s_ToFloat32Mono(indata, InputSampleType.FLOAT32)
            self.__m_in_ring.m_write(mono)
            return True
        except Exception:
            return True
        finally:
            pass

    def __m_reallocate_buffers(self, cfg: AudioEngineConfig) -> bool:
        """Re-initialize buffers, resampler and node rates, serialized with inline commands."""
        try:
            ring, s_in, s_ref = self.m_command_executor.m_run_exclusive(
                lambda: Audio_Reset_Engine_Buffers(
                    cfg, self.__m_in_ring, self.m_browser_stream, self.__m_loopback,
                    self.__m_resampler, self.__m_pipeline, self.m_telemetry, self.__m_recorder,
                )
            )
            self.__m_in_ring, self.__m_scratch_in, self.__m_scratch_ref = ring, s_in, s_ref
            return True
        except Exception:
            return False
        finally:
            pass

    def m_start(self) -> ServiceResult[bool]:
        """Open hardware mic input stream and start background DSP worker thread."""
        try:
            with self.__m_lifecycle_lock:
                if self.__m_status == AudioEngineStatus.RUNNING:
                    return ServiceResult.s_Ok(True, AudioEngineConstants.MSG_ALREADY_RUNNING)
                val_res = self.__m_config.m_validate()
                if val_res.m_is_err():
                    return val_res
                if Audio_Is_Worker_Alive(self.m_worker_thread):
                    return ServiceResult.s_Err(AudioEngineConstants.MSG_WORKER_STUCK, data=False)

                self.__m_status = AudioEngineStatus.STARTING
                self.__m_reallocate_buffers(self.__m_config)
                open_res = self.__m_stream_factory.m_open_input_stream(
                    device_index=self.__m_config.m_get_input_device_index(),
                    sample_rate=self.__m_config.m_get_input_sample_rate(),
                    block_size=self.__m_config.m_get_buffer_size_samples(),
                    callback=self.__m_on_input_callback,
                )
                stream_handle = open_res.m_get_data()
                if open_res.m_is_err() or stream_handle is None:
                    self.__m_status = AudioEngineStatus.ERROR
                    return ServiceResult.s_Err(open_res.m_get_message(), data=False)

                new_worker: threading.Thread | None = None
                try:
                    self.m_input_stream = stream_handle
                    self.__m_stop_event.clear()
                    new_worker = threading.Thread(
                        target=Audio_Run_At_Audio_Priority,
                        args=(self.__m_dsp_worker_loop,),
                        name=AudioEngineConstants.WORKER_THREAD_NAME,
                        daemon=True,
                    )
                    self.m_worker_thread = new_worker
                    self.m_command_executor.m_attach_worker(new_worker)
                    self.__m_pipeline.m_start_async_workers()
                    new_worker.start()
                    if not self.m_input_stream.m_start():
                        raise RuntimeError(AudioEngineConstants.MSG_INPUT_NOT_STARTED)
                    if self.__m_loopback_desired and not self.__m_loopback.m_is_enabled():
                        self.__m_loopback.m_set_target_device(
                            endpoint_id=self.__m_loopback_endpoint, enabled=True
                        )
                    self.__m_status = AudioEngineStatus.RUNNING
                    return ServiceResult.s_Ok(True, AudioEngineConstants.MSG_STARTED)
                except Exception as exc:
                    self.__m_stop_event.set()
                    if Audio_Retire_Worker(new_worker, self.m_command_executor, self.__m_pipeline):
                        self.m_worker_thread = None
                    Audio_Close_Stream_Handles(self.m_input_stream)
                    self.m_input_stream = None
                    self.__m_status = AudioEngineStatus.ERROR
                    return ServiceResult.s_Err(f"Audio stream start failed: {exc}", data=False)
        except Exception as exc:
            return ServiceResult.s_Err(f"Audio engine start failed: {exc}", data=False)
        finally:
            pass

    def m_stop(
        self, end_status: AudioEngineStatus = AudioEngineStatus.STOPPED
    ) -> ServiceResult[bool]:
        """Stop callbacks and the DSP worker; end in end_status (INPUT_LOST: mic died, KD-017)."""
        try:
            with self.__m_lifecycle_lock:
                if self.__m_status in (AudioEngineStatus.NOT_INITIATED, AudioEngineStatus.STOPPED):
                    self.__m_status = AudioEngineStatus.STOPPED
                    return ServiceResult.s_Ok(True, AudioEngineConstants.MSG_STOPPED)

                self.__m_status = AudioEngineStatus.STOPPING
                self.__m_stop_event.set()
                Audio_Close_Stream_Handles(self.m_input_stream)
                self.m_input_stream = None
                self.__m_negotiated_input_block_size = 0
                retired = Audio_Retire_Worker(
                    self.m_worker_thread, self.m_command_executor, self.__m_pipeline
                )
                self.__m_loopback.m_stop()
                if not retired:
                    self.__m_status = Audio_Stuck_Status(end_status)
                    return ServiceResult.s_Err(AudioEngineConstants.MSG_WORKER_STUCK, data=False)
                self.m_worker_thread = None
                self.__m_status = end_status
                return ServiceResult.s_Ok(True, AudioEngineConstants.MSG_STOPPED)
        except Exception as exc:
            self.__m_status = AudioEngineStatus.ERROR
            return ServiceResult.s_Err(f"Audio engine stop failed: {exc}", data=False)
        finally:
            pass

    def m_reconfigure(
        self, new_config: AudioEngineConfig, is_saved: bool = False
    ) -> ServiceResult[bool]:
        """Apply a config or roll back; a saved one is kept for a late restart (KD-047)."""
        try:
            with self.__m_lifecycle_lock:
                val_res = new_config.m_validate()
                if val_res.m_is_err():
                    return val_res
                prev_config = self.__m_config
                was_running = Audio_Owes_Audio(self.__m_status)  # a lost mic restarts here
                owed_config = new_config if is_saved else prev_config
                if not was_running and Audio_Is_Worker_Alive(self.m_worker_thread):
                    self.__m_config = owed_config
                    return ServiceResult.s_Err(AudioEngineConstants.MSG_WORKER_STUCK, data=False)
                self.__m_status = AudioEngineStatus.RECONFIGURING
                if was_running and (stop_res := self.m_stop()).m_is_err():
                    self.__m_status = AudioEngineStatus.INPUT_LOST  # restart still owed (KD-027)
                    self.__m_config = owed_config
                    return stop_res

                self.__m_config = new_config
                self.__m_reallocate_buffers(new_config)
                if not was_running:
                    self.__m_status = AudioEngineStatus.STOPPED
                    return ServiceResult.s_Ok(True, AudioEngineConstants.MSG_STAGED)

                start_res = self.m_start()
                if start_res.m_is_err():
                    self.__m_config = prev_config
                    self.__m_reallocate_buffers(prev_config)
                    reason = AudioEngineConstants.MSG_ROLLBACK
                    if self.m_start().m_is_err():
                        self.__m_status = AudioEngineStatus.INPUT_LOST  # still owed (KD-027)
                        reason = AudioEngineConstants.MSG_ROLLBACK_FAILED
                    return ServiceResult.s_Err(f"{reason}: {start_res.m_get_message()}", data=False)
                return ServiceResult.s_Ok(True, AudioEngineConstants.MSG_RECONFIGURED)
        except Exception as exc:
            return ServiceResult.s_Err(f"Reconfigure failed: {exc}", data=False)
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
                and self.m_command_executor.m_is_attached_worker(this_worker)
            ):
                self.m_command_executor.m_drain()
                if self.__m_in_ring.m_available_read() < block_size:
                    time.sleep(AudioEngineConstants.WORKER_IDLE_SLEEP_S)
                    continue
                try:
                    self.__m_scratch_ref = Audio_Process_Engine_Block(
                        self.__m_config,
                        self.__m_in_ring,
                        self.__m_scratch_in,
                        self.__m_scratch_ref,
                        self.__m_resampler,
                        self.__m_loopback,
                        self.__m_pipeline,
                        self.__m_recorder,
                        self.m_browser_stream,
                        self.m_output_bus,
                        self.m_telemetry,
                        self.m_get_ring_metrics(),
                    )
                    self.__m_blocks_processed += 1
                    self.__m_dsp_consecutive_errors = 0
                except Exception as exc:
                    self.m_record_dsp_error(exc)
                    time.sleep(AudioEngineConstants.WORKER_IDLE_SLEEP_S)
            return self.__m_blocks_processed
        except Exception:
            return self.__m_blocks_processed
        finally:
            DspLog.s_UnmarkRealtimeThread()
            self.m_command_executor.m_detach_worker(this_worker)
