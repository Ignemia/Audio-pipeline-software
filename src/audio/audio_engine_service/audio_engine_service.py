"""Real-time audio engine routing mic capture through DSP to browser monitor and recorder."""

from __future__ import annotations

import threading
from dataclasses import replace

from src.audio.audio_engine_config import AudioEngineConfig
from src.audio.audio_engine_constants import AudioEngineConstants
from src.audio.audio_engine_service.enums import ReconfigureOutcome
from src.audio.audio_engine_service.utils import Audio_Log_Error_Result
from src.audio.browser_audio_stream_service import BrowserAudioStreamService
from src.audio.dsp_error_tracker import DspErrorTracker
from src.audio.dsp_worker_thread import DspWorkerThread
from src.audio.dual_track_recorder_service import DualTrackRecorderService
from src.audio.engine_block_processor import EngineBlockProcessor
from src.audio.enums import AudioEngineStatus
from src.audio.hardware_output_bus import HardwareOutputBus
from src.audio.i_audio_stream_factory import IAudioStreamFactory
from src.audio.i_node_command_executor import INodeCommandExecutor
from src.audio.loopback_reference_service import LoopbackReferenceService
from src.audio.loopback_target import LoopbackTarget
from src.audio.loopback_target_controller import LoopbackTargetController
from src.audio.microphone_link import MicrophoneLink
from src.audio.sound_device_stream_factory import SoundDeviceStreamFactory
from src.audio.take_finisher import TakeFinisher
from src.audio.worker_command_executor import WorkerCommandExecutor
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_graph import AudioPipelineService
from src.dsp_math import RingBufferMetrics
from src.visualizer import TelemetryCollectorService


class AudioEngineService:
    """Lifecycle of the audio engine: opens and closes its parts in order and keeps its status.

    The parts do the work: MicrophoneLink, EngineBlockProcessor, DspWorkerThread,
    LoopbackTargetController, DspErrorTracker and TakeFinisher.
    """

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
        """Build the parts of the engine; nothing is opened yet."""
        try:
            factory = stream_factory or SoundDeviceStreamFactory()
            self.__m_browser_stream: BrowserAudioStreamService = browser_stream
            self.__m_config: AudioEngineConfig = config or AudioEngineConfig()
            self.__m_output_bus: HardwareOutputBus = HardwareOutputBus(factory)
            block_size = self.__m_config.m_get_buffer_size_samples()
            self.__m_loopback: LoopbackReferenceService = (
                loopback_service
                or LoopbackReferenceService(None, self.__m_config.m_sample_rate, block_size)
            )
            self.__m_loopback_target: LoopbackTargetController = LoopbackTargetController(
                self.__m_loopback
            )
            self.__m_take_finisher: TakeFinisher = TakeFinisher(
                recorder, pipeline, self.__m_loopback
            )
            self.__m_status: AudioEngineStatus = AudioEngineStatus.NOT_INITIATED
            self.__m_is_start_owed: bool = False
            self.__m_lifecycle_lock: threading.RLock = threading.RLock()
            self.__m_microphone: MicrophoneLink = MicrophoneLink(factory, block_size)
            self.__m_processor: EngineBlockProcessor = EngineBlockProcessor(
                read_config=self.m_get_config,
                microphone=self.__m_microphone,
                pipeline=pipeline,
                telemetry=telemetry,
                reference=self.__m_loopback,
                monitor=browser_stream,
                outputs=self.__m_output_bus,
                recorder=recorder,
            )
            self.__m_command_executor: WorkerCommandExecutor = WorkerCommandExecutor()
            self.__m_errors: DspErrorTracker = DspErrorTracker(pipeline)
            self.__m_worker: DspWorkerThread = DspWorkerThread(
                self.__m_command_executor, pipeline, self.__m_processor, self.__m_errors
            )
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

    def m_is_start_owed(self) -> bool:
        """Return True after a start that failed, until one works or the engine is stopped."""
        try:
            return self.__m_is_start_owed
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
            return self.__m_worker.m_get_blocks_processed()
        except Exception:
            return 0
        finally:
            pass

    @property
    def m_worker_thread(self) -> threading.Thread | None:
        """Return the DSP worker, also one that is stuck; None while there is none."""
        try:
            return self.__m_worker.m_get_thread()
        except Exception:
            return None
        finally:
            pass

    def m_get_input_latency_ms(self) -> float:
        """Return the delay the open microphone stream reports; 0.0 without a stream."""
        try:
            return self.__m_microphone.m_get_latency_ms()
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

    def m_get_output_bus(self) -> HardwareOutputBus:
        """Return the bus that feeds the hardware outputs."""
        try:
            return self.__m_output_bus
        except Exception as exc:
            raise RuntimeError(f"Output bus unavailable: {exc}") from exc
        finally:
            pass

    def m_get_dsp_error_count(self) -> int:
        """Return contained node failures plus whole blocks dropped by escaped exceptions."""
        try:
            return self.__m_errors.m_get_count()
        except Exception as exc:
            raise RuntimeError(f"DSP error count unavailable: {exc}") from exc
        finally:
            pass

    def m_get_last_dsp_error(self) -> str:
        """Return most recent DSP error (node or worker) as one bounded line."""
        try:
            return self.__m_errors.m_get_last()
        except Exception as exc:
            raise RuntimeError(f"Last DSP error unavailable: {exc}") from exc
        finally:
            pass

    def m_get_dsp_health(self) -> dict[str, object]:
        """Return GET /api/state dsp_health payload."""
        try:
            return self.__m_errors.m_get_health()
        except Exception as exc:
            raise RuntimeError(f"DSP health unavailable: {exc}") from exc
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
            return self.__m_loopback_target.m_is_wanted()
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
                return self.__m_loopback_target.m_set_target(target, self.m_is_running())
        except Exception:
            raise
        finally:
            pass

    def m_get_ring_metrics(self) -> dict[str, RingBufferMetrics]:
        """Return the counters of both rings, and what Windows lost before the input ring."""
        try:
            return self.__m_processor.m_get_ring_metrics()
        except Exception:
            return {}
        finally:
            pass

    def m_set_monitoring_enabled(self, enabled: bool) -> ServiceResult[bool]:
        """Toggle live browser page monitoring without restarting mic stream."""
        try:
            with self.__m_lifecycle_lock:
                self.__m_switch_monitor(replace(self.__m_config, m_monitor_enabled=enabled))
                return ServiceResult.s_Ok(enabled, AudioEngineConstants.MSG_MONITORING_UPDATED)
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.ENGINE,
                AudioEngineConstants.MSG_MONITORING_FAILED, data=False,
            )
        finally:
            pass

    def __m_switch_monitor(self, config: AudioEngineConfig) -> bool:
        """Take a config with another monitor; the next block follows it (lock held)."""
        try:
            self.__m_config = config
            if config.m_monitor_enabled:
                return self.__m_browser_stream.m_flush_ring()
            return self.__m_browser_stream.m_reset()
        except Exception:
            raise
        finally:
            pass

    def __m_reallocate_buffers(self, cfg: AudioEngineConfig) -> ServiceResult[bool]:
        """Prepare buffers, resampler and node rates for cfg, serialized with inline commands."""
        try:
            self.__m_command_executor.m_run_exclusive(lambda: self.__m_processor.m_prepare(cfg))
            return ServiceResult.s_Ok(True)
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.ENGINE,
                AudioEngineConstants.MSG_PREPARE_FAILED, data=False,
            )
        finally:
            pass

    @Audio_Log_Error_Result
    def m_start(self) -> ServiceResult[bool]:
        """Open hardware mic input stream and start background DSP worker thread.

        Refused while the microphone is lost: its index may be that of another one by now.
        """
        try:
            with self.__m_lifecycle_lock:
                if self.__m_status == AudioEngineStatus.INPUT_LOST:
                    return ServiceResult.s_Err(
                        AudioEngineConstants.MSG_WAITING_FOR_INPUT, StatusCode.CONFLICT, data=False
                    )
                if self.__m_status == AudioEngineStatus.RUNNING:
                    return ServiceResult.s_Ok(True, AudioEngineConstants.MSG_ALREADY_RUNNING)
                self.__m_is_start_owed = True
                config = self.__m_config
                if (valid := config.m_validate()).m_is_err():
                    return valid
                if self.__m_worker.m_is_alive():
                    return ServiceResult.s_Err(AudioEngineConstants.MSG_WORKER_STUCK, data=False)
                self.__m_status = AudioEngineStatus.STARTING
                prepared = self.__m_reallocate_buffers(config)
                if prepared.m_is_err():
                    self.__m_status = AudioEngineStatus.ERROR
                    return prepared
                opened = self.__m_microphone.m_open(config)
                if opened.m_is_err():
                    self.__m_status = AudioEngineStatus.ERROR
                    return opened

                try:
                    self.__m_worker.m_start()
                    if not self.__m_microphone.m_start():
                        raise RuntimeError(AudioEngineConstants.MSG_INPUT_NOT_STARTED)
                    self.__m_loopback_target.m_start_wanted()
                    self.__m_status = AudioEngineStatus.RUNNING
                    self.__m_is_start_owed = False
                    return ServiceResult.s_Ok(True, AudioEngineConstants.MSG_STARTED)
                except Exception as exc:
                    self.__m_worker.m_request_stop()
                    self.__m_worker.m_retire()
                    self.__m_microphone.m_close()
                    self.__m_status = AudioEngineStatus.ERROR
                    return LoggedFailure.s_Unexpected(
                        exc, RuntimeEventCategory.ENGINE,
                        AudioEngineConstants.MSG_STREAM_START_FAILED, data=False,
                    )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.ENGINE, AudioEngineConstants.MSG_START_FAILED, data=False
            )
        finally:
            pass

    @Audio_Log_Error_Result
    def m_stop(
        self, end_status: AudioEngineStatus = AudioEngineStatus.STOPPED
    ) -> ServiceResult[bool]:
        """Stop callbacks and the DSP worker; end in end_status (INPUT_LOST: mic died, KD-017).

        A running recording ends here and is saved: it cannot go on across the break.
        """
        try:
            with self.__m_lifecycle_lock:
                self.__m_is_start_owed = False
                if self.__m_status in (AudioEngineStatus.NOT_INITIATED, AudioEngineStatus.STOPPED):
                    self.__m_loopback_target.m_stop()
                    self.__m_status = AudioEngineStatus.STOPPED
                    return ServiceResult.s_Ok(True, AudioEngineConstants.MSG_STOPPED)

                self.__m_status = AudioEngineStatus.STOPPING
                self.__m_worker.m_request_stop()
                self.__m_microphone.m_close()
                retired = self.__m_worker.m_retire()
                self.__m_take_finisher.m_end_with_microphone(end_status)
                self.__m_loopback_target.m_stop()
                if not retired:
                    self.__m_status = end_status.m_after_stuck_stop()
                    return ServiceResult.s_Err(AudioEngineConstants.MSG_WORKER_STUCK, data=False)
                self.__m_status = end_status
                return ServiceResult.s_Ok(True, AudioEngineConstants.MSG_STOPPED)
        except Exception as exc:
            self.__m_status = AudioEngineStatus.ERROR
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.ENGINE, AudioEngineConstants.MSG_STOP_FAILED, data=False
            )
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

    def m_forget_input_device(self) -> bool:
        """Drop the number of a microphone that is gone, so no start opens its successor.

        Without a number the default microphone counts. False while the audio runs or is lost.
        """
        try:
            with self.__m_lifecycle_lock:
                if self.__m_status.m_owes_audio():
                    return False
                self.__m_config = replace(self.__m_config, m_input_device_index=None)
                return True
        except Exception:
            return False
        finally:
            pass

    def m_reopen_input(self, config: AudioEngineConfig) -> ServiceResult[ReconfigureOutcome]:
        """Start again on a lost microphone; config has the index it was just found at."""
        try:
            with self.__m_lifecycle_lock:
                return self.__m_change_config(config, self.__m_config, is_input_found=True)
        except Exception:
            raise
        finally:
            pass

    @Audio_Log_Error_Result
    def __m_change_config(
        self,
        new_config: AudioEngineConfig,
        late_config: AudioEngineConfig,
        is_input_found: bool = False,
    ) -> ServiceResult[ReconfigureOutcome]:
        """Restart with new_config, or with the present one when that fails (lock held).

        Another monitor alone needs no restart: the sent voice and a recording go on.
        While the microphone is lost, the index it had may belong to another one. Then only a
        microphone that was just found, or another one the user chose, is opened.
        """
        try:
            if (valid := new_config.m_validate()).m_is_err():
                return valid.m_as_error(ReconfigureOutcome.REFUSED)
            prev_config = self.__m_config
            if self.m_is_running() and new_config.m_differs_only_in_monitor(prev_config):
                self.__m_switch_monitor(new_config)
                return ServiceResult.s_Ok(
                    ReconfigureOutcome.APPLIED, AudioEngineConstants.MSG_MONITORING_UPDATED
                )
            was_lost = self.__m_status == AudioEngineStatus.INPUT_LOST
            old_indices = (None, prev_config.m_input_device_index)
            if was_lost and not is_input_found and new_config.m_input_device_index in old_indices:
                self.__m_config = new_config
                return ServiceResult.s_Ok(
                    ReconfigureOutcome.WAITING, AudioEngineConstants.MSG_WAITING_FOR_INPUT
                )
            was_running = self.__m_status.m_owes_audio()  # a lost mic restarts here
            if not was_running and self.__m_worker.m_is_alive():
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
            outcome, reason = ReconfigureOutcome.STOPPED, AudioEngineConstants.MSG_FOUND_NOT_OPENED
            if not was_lost:
                is_back = self.m_start().m_is_ok()
                outcome = ReconfigureOutcome.ROLLED_BACK if is_back else ReconfigureOutcome.STOPPED
                reason = (
                    AudioEngineConstants.MSG_ROLLBACK
                    if is_back
                    else AudioEngineConstants.MSG_ROLLBACK_FAILED
                )
            if outcome == ReconfigureOutcome.STOPPED:
                self.__m_status = AudioEngineStatus.INPUT_LOST  # still owed (KD-027)
            return ServiceResult.s_Err(f"{reason}: {started.m_get_message()}", data=outcome)
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.ENGINE,
                AudioEngineConstants.MSG_RECONFIGURE_FAILED, data=ReconfigureOutcome.STOPPED,
            )
        finally:
            pass

    def m_record_dsp_error(self, exc: Exception) -> bool:
        """Count a block dropped by an exception no node contained."""
        try:
            return self.__m_errors.m_record(exc)
        except Exception:
            return False
        finally:
            pass
