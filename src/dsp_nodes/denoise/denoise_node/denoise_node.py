"""AI Denoise: one model per session on a worker thread, mixed with the delayed microphone."""

import numpy as np

from src.dsp_core import (
    AudioNode,
    AudioNodeConstants,
    DenoiseStatus,
    DspBaseConstants,
    DspLog,
    IAsyncWorkerNode,
    IDenoiseStatusSource,
    IFixedModelNode,
    ILatencyReportingNode,
    IUpstreamGateAware,
    NodeIds,
    NodeImplementationStatus,
    ServiceResult,
    StatusCode,
)
from src.dsp_inference import GpuSchedulingPriority
from src.dsp_math import DspUnitConverter, FaultCoverCrossfader, SleepState
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.denoise_engine_factory import DenoiseEngineFactory
from src.dsp_nodes.denoise.denoise_engine_loader import DenoiseEngineLoader
from src.dsp_nodes.denoise.denoise_engine_planner import DenoiseEnginePlanner
from src.dsp_nodes.denoise.denoise_engine_switch import DenoiseEngineSwitch
from src.dsp_nodes.denoise.denoise_inference_worker import DenoiseInferenceWorker
from src.dsp_nodes.denoise.denoise_param_keys import DenoiseParamKeys
from src.dsp_nodes.denoise.denoise_parameter_config import DenoiseParameterConfig
from src.dsp_nodes.denoise.denoise_preview_copies import DenoisePreviewCopies
from src.dsp_nodes.denoise.denoise_priority_controller import DenoisePriorityController
from src.dsp_nodes.denoise.denoise_rate_change import DenoiseRateChange
from src.dsp_nodes.denoise.denoise_rest_controller import DenoiseRestController
from src.dsp_nodes.denoise.denoise_speed_check import DenoiseSpeedCheck
from src.dsp_nodes.denoise.denoise_status_reporter import DenoiseStatusReporter
from src.dsp_nodes.denoise.denoise_stream_aligner import DenoiseStreamAligner
from src.dsp_nodes.denoise.enums import DenoiseEngineId, DenoiseHealth
from src.dsp_nodes.denoise.i_denoise_engine_factory import IDenoiseEngineFactory
from src.dsp_nodes.denoise.i_denoise_engine_planner import IDenoiseEnginePlanner


class DenoiseNode(
    AudioNode,
    IAsyncWorkerNode,
    IDenoiseStatusSource,
    IFixedModelNode,
    ILatencyReportingNode,
    IUpstreamGateAware,
):
    """Without a loaded model the microphone passes through unchanged and undelayed.

    m_load_engine loads at once (offline use, tests). In the running app the first block that
    reaches the node starts loading in the background, so an unused node costs nothing.
    """

    def __init__(
        self,
        node_id: str = NodeIds.DENOISE,
        name: str = DenoiseConstants.DEFAULT_NAME,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
        engine_factory: IDenoiseEngineFactory | None = None,
        gpu_priority: GpuSchedulingPriority | None = None,
        engine_planner: IDenoiseEnginePlanner | None = None,
        speed_check: DenoiseSpeedCheck | None = None,
    ) -> None:
        """engine_factory, gpu_priority, engine_planner and speed_check are replaced in tests."""
        try:
            super().__init__(node_id, name, sample_rate, implementation_status)
            largest = DenoiseConstants.MAX_BLOCK_SAMPLES
            if not self.m_install_bypass_transition(FaultCoverCrossfader(sample_rate, largest)):
                raise RuntimeError(AudioNodeConstants.MSG_BYPASS_REFUSED)
            self.__m_config: DenoiseParameterConfig = DenoiseParameterConfig()
            self.m_parameters.update(self.__m_config.m_get_defaults())
            planner = engine_planner or DenoiseEnginePlanner()
            factory = engine_factory or DenoiseEngineFactory()
            self.__m_parts: tuple[IDenoiseEngineFactory, IDenoiseEnginePlanner] = (
                factory,
                planner,
            )
            self.__m_speed_check: DenoiseSpeedCheck | None = speed_check
            self.__m_priority: GpuSchedulingPriority = gpu_priority or GpuSchedulingPriority()
            self.__m_worker: DenoiseInferenceWorker = DenoiseInferenceWorker()
            self.__m_loader: DenoiseEngineLoader = DenoiseEngineLoader(
                factory, planner, self.__m_worker, speed_check
            )
            self.__m_boost: DenoisePriorityController = DenoisePriorityController(
                self.__m_worker, self.__m_priority, self.__m_loader.m_get_choice
            )
            self.__m_stream: DenoiseStreamAligner = DenoiseStreamAligner(
                self.__m_worker, sample_rate
            )
            self.__m_reporter: DenoiseStatusReporter = DenoiseStatusReporter(
                self.__m_worker, self.__m_loader, self.__m_boost
            )
            self.__m_rest: DenoiseRestController = DenoiseRestController(self.__m_stream)
            self.__m_switch: DenoiseEngineSwitch = DenoiseEngineSwitch(
                self.__m_worker, self.__m_loader, self.m_parameters, self.__m_size_for_engine
            )
            self.__m_rate_change: DenoiseRateChange = DenoiseRateChange(
                self.__m_worker, self.__m_loader, self.__m_take_rate, self.__m_switch
            )
            self.__m_previews: DenoisePreviewCopies = DenoisePreviewCopies(self.__m_build_preview)
            self.__m_stream.m_apply_mix(self.m_parameters)
        except Exception as exc:
            raise RuntimeError(f"Failed initializing DenoiseNode: {exc}") from exc
        finally:
            pass

    def m_get_macro_keys(self) -> tuple[str, ...]:
        """The preset chooses the limit."""
        try:
            return DenoiseParamKeys.MACRO_KEYS
        except Exception:
            return ()
        finally:
            pass

    def m_validate_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Side-effect-free check."""
        try:
            check = self.__m_config.m_validate(param_name, value)
            return check.m_as_error(False) if check.m_is_err() else ServiceResult.s_Ok(True, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_set_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Store and apply. Model and card never change a running engine (see restart)."""
        try:
            check = self.m_validate_parameter(param_name, value)
            if check.m_is_err():
                return check
            before = self.m_parameters.get(param_name)
            if not self.__m_config.m_commit(param_name, value, self.m_parameters):
                return ServiceResult.s_Err(DenoiseConstants.MSG_NOT_STORED, StatusCode.ERROR, False)
            changed = self.m_parameters.get(param_name) != before
            self.__m_stream.m_apply_mix(self.m_parameters)
            if changed and param_name == DenoiseParamKeys.STABILITY_MS:
                self.__m_stream.m_request_geometry()
            elif changed and param_name == DenoiseParamKeys.GPU_PRIORITY:
                self.__m_boost.m_apply_parameters(self.m_parameters, self.__m_switch.m_is_preview())
            elif changed and param_name in (DenoiseParamKeys.MODEL, DenoiseParamKeys.DEVICE):
                self.__m_loader.m_forget_failure()
            self.m_bump_param_version()
            updated = AudioNodeConstants.MSG_PARAMETER_UPDATED.format(name=param_name)
            return ServiceResult.s_Ok(True, updated)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_clear_parameters(self) -> bool:
        """Restore every default."""
        try:
            choice_keys = (DenoiseParamKeys.MODEL, DenoiseParamKeys.DEVICE)
            before = [self.m_parameters.get(key) for key in choice_keys]
            super().m_clear_parameters()
            self.m_parameters.update(self.__m_config.m_get_defaults())
            if before != [self.m_parameters.get(key) for key in choice_keys]:
                self.__m_loader.m_forget_failure()
            self.__m_stream.m_request_geometry()
            self.__m_boost.m_apply_parameters(self.m_parameters, self.__m_switch.m_is_preview())
            return self.__m_stream.m_apply_mix(self.m_parameters)
        except Exception:
            return False
        finally:
            pass

    def m_set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Rebuild the resamplers and fades; the engine stays loaded."""
        try:
            return self.__m_rate_change.m_change(sample_rate)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def __m_take_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Run at this rate from now on, without the engine until it is switched in again."""
        try:
            result = super().m_set_sample_rate(sample_rate)
            if result.m_is_ok():
                self.__m_stream.m_set_sample_rate(sample_rate, self.m_parameters)
                self.__m_switch.m_set_aside()
            return result
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_load_engine(self) -> ServiceResult[bool]:
        """Choose and load the engine now; blocks until it is warm."""
        try:
            return self.__m_switch.m_load(self.m_sample_rate)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def __m_size_for_engine(self) -> bool:
        """An engine is loaded: size the delay line and take the settings over."""
        try:
            if not self.__m_stream.m_size(self.m_sample_rate):
                return False
            self.__m_rest.m_reset()
            self.__m_boost.m_apply_parameters(self.m_parameters, self.__m_switch.m_is_preview())
            return True
        except Exception:
            return False
        finally:
            pass

    def m_is_restart_required(self, model: str = "", device: str = "") -> bool:
        """Return True when this choice (default: the current one) is not what runs."""
        try:
            return self.__m_switch.m_is_restart_required(model, device)
        except Exception:
            return False
        finally:
            pass

    def m_is_on_game_card(self) -> bool:
        """Return True while the model shares the graphics card with games."""
        try:
            return self.__m_loader.m_is_on_game_card()
        except Exception:
            return False
        finally:
            pass

    def m_is_demanding(self) -> bool:
        """Return True while the loaded model is heavy enough to cost a game performance."""
        try:
            return self.__m_loader.m_get_engine_id() in DenoiseConstants.DEMANDING_ENGINES
        except Exception:
            return False
        finally:
            pass

    def m_get_engine_id(self) -> DenoiseEngineId | None:
        """Return the engine of this session, or None."""
        try:
            return self.__m_loader.m_get_engine_id()
        except Exception:
            return None
        finally:
            pass

    def m_start_async_worker(self) -> ServiceResult[bool]:
        """Audio starts: run on the worker thread from now on, and so do the previews."""
        try:
            prepared = self.__m_rate_change.m_prepare_start()
            if prepared.m_is_err():
                DspLog.s_Warning(
                    DenoiseConstants.MSG_RATE_REFUSED,
                    DenoiseConstants.LOG_COMPONENT,
                    reason=prepared.m_get_message(),
                )
            started = self.__m_switch.m_start()
            armed = self.__m_loader.m_arm()
            if armed and prepared.m_is_ok():
                armed = self.__m_rate_change.m_finish_start()
            is_original = not self.__m_switch.m_is_preview()  # previews have none of their own
            if is_original and not self.__m_previews.m_start(self.m_sample_rate):
                DspLog.s_Warning(
                    DenoiseConstants.MSG_PREVIEWS_NOT_STARTED, DenoiseConstants.LOG_COMPONENT
                )
            if not armed:
                message = DenoiseConstants.MSG_LOADER_NOT_STARTED
                DspLog.s_Warning(message, DenoiseConstants.LOG_COMPONENT)
                if not self.__m_switch.m_is_ready():  # without it nothing is loaded
                    return ServiceResult.s_Err(message, StatusCode.ERROR, False)
            return started
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_stop_async_worker(self) -> ServiceResult[bool]:
        """Audio stops: join the threads. The model stays loaded, except in a preview copy."""
        try:
            stopped = self.__m_switch.m_stop()
            self.__m_loader.m_disarm()
            if not self.__m_previews.m_stop():
                DspLog.s_Warning(
                    DenoiseConstants.MSG_PREVIEWS_NOT_STOPPED, DenoiseConstants.LOG_COMPONENT
                )
            if self.__m_switch.m_is_preview() and stopped.m_is_ok():
                self.__m_switch.m_set_aside()
                self.__m_rate_change.m_forget()
                self.__m_loader.m_unload()
            return stopped
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_is_async_worker_running(self) -> bool:
        """Return True between start and stop, also while the model is still loading."""
        try:
            return self.__m_switch.m_is_async()
        except Exception:
            return False
        finally:
            pass

    def __m_build_preview(self) -> AudioNode:
        """Build one preview copy with its own engine; it gets the settings at the hand-out."""
        try:
            factory, planner = self.__m_parts
            clone = DenoiseNode(
                self.m_node_id,
                self.m_name,
                self.m_sample_rate,
                self.m_implementation_status,
                factory,
                self.__m_priority,
                planner,
                self.__m_speed_check,
            )
            clone.m_configure_as_shadow(self.m_get_engine_id())
            return clone
        except Exception as exc:
            raise RuntimeError(f"Failed cloning DenoiseNode: {exc}") from exc
        finally:
            pass

    def m_create_audition_clone(self) -> AudioNode:
        """Audio thread: hand out a preview copy that was built when audio started."""
        try:
            clone = self.__m_previews.m_take()
            if isinstance(clone, DenoiseNode):
                clone.m_configure_as_shadow(self.m_get_engine_id())
            clone.m_sync_from(self)
            return clone
        except Exception as exc:
            raise RuntimeError(f"Failed cloning DenoiseNode: {exc}") from exc
        finally:
            pass

    def m_configure_as_shadow(self, original: DenoiseEngineId | None) -> bool:
        """Mark this node as a preview of a node running original; it runs on the processor."""
        try:
            keep = original == DenoiseEngineId.DPDFNET_2
            model = DenoiseEngineId.DPDFNET_2 if keep else DenoiseEngineId.DPDFNET_8
            self.__m_switch.m_set_preview_model(model.value)
            return self.__m_loader.m_skip_timing()
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Fresh stream; the engine stays loaded."""
        try:
            super().m_reset()
            self.__m_stream.m_forget_geometry()
            self.__m_rest.m_reset()
            return self.__m_stream.m_restart_stream()
        except Exception:
            return False
        finally:
            pass

    def m_prepare_resume(self) -> int:
        """Switched on again: forget old audio, stay hidden until the voice is through."""
        try:
            if not self.__m_switch.m_is_ready():
                return 0
            self.__m_rest.m_reset()
            self.__m_stream.m_restart_stream(clear_model=False)
            return self.m_get_latency_samples()
        except Exception:
            return 0
        finally:
            pass

    def m_get_latency_samples(self) -> int:
        """Return engine delay + hop + block + stability; 0 while nothing is loaded."""
        try:
            if not self.__m_switch.m_is_ready():
                return 0
            stability_ms = DenoiseParameterConfig.s_StabilityMs(self.m_parameters)
            return self.__m_stream.m_get_latency_samples(stability_ms)
        except Exception:
            return 0
        finally:
            pass

    def m_get_waiting_samples(self) -> int:
        """Return the hop and the block of that delay; 0 while nothing is loaded."""
        try:
            is_ready = self.__m_switch.m_is_ready()
            return self.__m_stream.m_get_waiting_samples() if is_ready else 0
        except Exception:
            return 0
        finally:
            pass

    def m_set_upstream_gate(self, is_present: bool, is_silent: bool, delay_samples: int) -> bool:
        """Audio thread, before each block: what the speech gate earlier in the chain does."""
        try:
            return self.__m_rest.m_set_upstream_gate(is_present, is_silent, delay_samples)
        except Exception:
            return False
        finally:
            pass

    def __m_play_without_engine(self, audio_buffer: np.ndarray, sample_count: int) -> np.ndarray:
        """Nothing loaded: play what the fail policy says."""
        try:
            mute = DenoiseParameterConfig.s_IsMuteWanted(self.m_parameters)
            silent = mute and self.__m_loader.m_is_loading()
            return self.__m_stream.m_play_without_engine(audio_buffer, sample_count, silent)
        except Exception:
            return audio_buffer
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Queue the block, take what is clean, mix. Never waits for the engine."""
        try:
            sample_count = int(audio_buffer.shape[0])
            if sample_count <= 0 or sample_count > DenoiseConstants.MAX_BLOCK_SAMPLES:
                return audio_buffer
            if not self.__m_switch.m_is_ready():
                self.__m_switch.m_request(self.m_sample_rate, sample_count)
                return self.__m_play_without_engine(audio_buffer, sample_count)
            if self.__m_stream.m_needs_geometry(sample_count):
                stability_ms = DenoiseParameterConfig.s_StabilityMs(self.m_parameters)
                self.__m_stream.m_set_geometry(sample_count, stability_ms)
            if self.__m_stream.m_take_over_from_input() and self.m_resume_after_gap():
                return audio_buffer  # from the next block on: hidden until the voice is through
            before = self.__m_rest.m_get_state()
            if self.__m_rest.m_update(sample_count, self.m_sample_rate) == SleepState.ASLEEP:
                if before != SleepState.ASLEEP:  # clear everything once, on falling asleep
                    self.__m_stream.m_restart_stream(DenoiseConstants.CLEAR_MODEL_MEMORY)
                return self.__m_stream.m_get_silence(sample_count)
            run_async = self.__m_switch.m_is_async()
            out = self.__m_stream.m_process(audio_buffer, sample_count, run_async)
            self.__m_reporter.m_publish_block(
                self.m_telemetry, self.__m_stream.m_get_reduction_db()
            )
            return out
        except Exception as exc:
            raise RuntimeError(f"DenoiseNode processing failed: {exc}") from exc
        finally:
            pass

    def m_retry_load_after_download(self) -> bool:
        """Status thread: after a finished download, let the next audio block load the model."""
        try:
            return self.__m_switch.m_retry_after_download()
        except Exception:
            return False
        finally:
            pass

    def m_set_restart_problem(self, message: str) -> bool:
        """Say why a needed restart did not happen; an empty message clears it."""
        try:
            return self.__m_reporter.m_set_restart_problem(message)
        except Exception:
            return False
        finally:
            pass

    def m_get_denoise_status(self) -> DenoiseStatus:
        """Return what runs, how hard it works and whether a restart is needed."""
        try:
            status = self.__m_reporter.m_build(
                self.__m_reporter.m_get_health(self.m_enabled, self.__m_switch.m_is_ready()),
                DspUnitConverter.s_SamplesToMs(self.m_get_latency_samples(), self.m_sample_rate),
                self.__m_stream.m_get_reduction_db(),
            )
            status.m_restart_required = self.m_is_restart_required()
            self.__m_rest.m_describe(status)
            if not self.m_enabled:  # the loader's message is about a node in use
                status.m_message = DenoiseConstants.MSG_OFF
            return status
        except Exception:
            return DenoiseStatus(DenoiseHealth.FAULT.value)
        finally:
            pass
