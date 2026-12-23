"""AI Denoise: one model per session on a worker thread, mixed with the delayed microphone."""

import threading
from typing import Any

import numpy as np

from src.dsp_core import (
    AudioNode,
    DspBaseConstants,
    IAsyncWorkerNode,
    IFixedModelNode,
    IUpstreamGateAware,
    NodeIds,
    NodeImplementationStatus,
    ServiceResult,
    StatusCode,
)
from src.dsp_inference import GpuSchedulingPriority
from src.dsp_math import (
    BypassCrossfader,
    CircularDelayLine,
    DryWetMixer,
    DspUnitConverter,
    SilenceSleepController,
    SleepState,
)
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants as C
from src.dsp_nodes.denoise.denoise_engine_factory import DenoiseEngineFactory
from src.dsp_nodes.denoise.denoise_engine_loader import DenoiseEngineLoader
from src.dsp_nodes.denoise.denoise_inference_worker import DenoiseInferenceWorker
from src.dsp_nodes.denoise.denoise_node.utils import (
    Denoise_Apply_Mix,
    Denoise_Build_Status,
    Denoise_Get_Health,
    Denoise_Play_Without_Engine,
    Denoise_Publish_Status,
    Denoise_Reduction_Db,
)
from src.dsp_nodes.denoise.denoise_param_keys import DenoiseParamKeys as P
from src.dsp_nodes.denoise.denoise_parameter_config import DenoiseParameterConfig
from src.dsp_nodes.denoise.denoise_preview_copies import DenoisePreviewCopies
from src.dsp_nodes.denoise.denoise_telemetry_keys import DenoiseTelemetryKeys as T
from src.dsp_nodes.denoise.enums import DenoiseEngineId, DenoiseFailPolicy, DenoiseHealth


class DenoiseNode(AudioNode, IAsyncWorkerNode, IFixedModelNode, IUpstreamGateAware):
    """Without a loaded model the microphone passes through unchanged and undelayed.

    m_load_engine loads at once (offline use, tests). In the running app the first block that
    reaches the node starts loading in the background, so an unused node costs nothing.
    """

    def __init__(
        self,
        node_id: str = NodeIds.DENOISE,
        name: str = C.DEFAULT_NAME,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        implementation_status: NodeImplementationStatus = NodeImplementationStatus.IMPLEMENTED,
        engine_factory: Any = None,
        gpu_priority: GpuSchedulingPriority | None = None,
    ) -> None:
        """engine_factory and gpu_priority replace the real ones in tests."""
        try:
            super().__init__(node_id, name, sample_rate, implementation_status)
            self.m_install_bypass_transition(BypassCrossfader(sample_rate))
            self.__m_config: DenoiseParameterConfig = DenoiseParameterConfig()
            self.m_parameters.update(self.__m_config.m_get_defaults())
            self.__m_factory: Any = engine_factory or DenoiseEngineFactory()
            self.__m_priority: GpuSchedulingPriority = gpu_priority or GpuSchedulingPriority()
            self.__m_worker: DenoiseInferenceWorker = DenoiseInferenceWorker()
            self.__m_loader: DenoiseEngineLoader = DenoiseEngineLoader(
                self.__m_factory, self.__m_worker, self.__m_priority
            )
            self.__m_mixer: DryWetMixer = DryWetMixer(sample_rate, C.MAX_BLOCK_SAMPLES)
            self.__m_delay_line: CircularDelayLine = CircularDelayLine(1)
            self.__m_scratch: np.ndarray = np.zeros((4, C.MAX_BLOCK_SAMPLES), np.float32)
            self.__m_sleep: SilenceSleepController = SilenceSleepController()
            self.__m_upstream: tuple[bool, bool, int] = (False, False, 0)
            self.__m_ready: bool = False
            self.__m_async: bool = False
            self.__m_switch: threading.Lock = threading.Lock()  # guards ready against async
            self.__m_previews: DenoisePreviewCopies = DenoisePreviewCopies(self.__m_build_preview)
            self.__m_is_shadow: bool = False
            self.__m_block: int = 0
            self.__m_lag: int = 0
            self.__m_delay: int = 0
            self.__m_new_geometry: bool = True
            self.__m_reduction_db: float = 0.0
            Denoise_Apply_Mix(self.__m_mixer, self.m_parameters, True)
        except Exception as exc:
            raise RuntimeError(f"Failed initializing DenoiseNode: {exc}") from exc
        finally:
            pass

    def __m_asked(self) -> tuple[str, str]:
        """Return the model and device the settings ask for."""
        try:
            text = DenoiseParameterConfig.s_Text
            return text(self.m_parameters, P.MODEL), text(self.m_parameters, P.DEVICE)
        except Exception:
            return "", ""
        finally:
            pass

    def m_validate_parameter(self, param_name: str, value: object) -> ServiceResult[bool]:
        """Side-effect-free check."""
        try:
            check = self.__m_config.m_validate(param_name, value)
            if check.m_is_err():
                return ServiceResult.s_Err(check.m_get_message(), check.m_get_code(), False)
            return ServiceResult.s_Ok(True, "")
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
            self.__m_config.m_commit(param_name, value, self.m_parameters)
            changed = self.m_parameters.get(param_name) != before
            Denoise_Apply_Mix(self.__m_mixer, self.m_parameters, self.__m_block == 0)
            if changed and param_name == P.STABILITY_MS:
                self.__m_new_geometry = True
            elif changed and param_name == P.GPU_PRIORITY:
                self.__m_apply_priority()
            elif changed and param_name in (P.MODEL, P.DEVICE):
                self.__m_loader.m_forget_failure()
            self.m_bump_param_version()
            return ServiceResult.s_Ok(True, f"Parameter '{param_name}' updated")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_clear_parameters(self) -> bool:
        """Restore every default."""
        try:
            super().m_clear_parameters()
            self.m_parameters.update(self.__m_config.m_get_defaults())
            self.__m_new_geometry = True
            self.__m_apply_priority()
            return Denoise_Apply_Mix(self.__m_mixer, self.m_parameters, self.__m_block == 0)
        except Exception:
            return False
        finally:
            pass

    def m_set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Rebuild the resamplers and fades; the engine stays loaded."""
        try:
            stopped = self.__m_worker.m_stop() if self.__m_ready else ServiceResult.s_Ok(True, "")
            result = super().m_set_sample_rate(sample_rate) if stopped.m_is_ok() else stopped
            if result.m_is_err():
                return result
            self.__m_mixer.m_configure(sample_rate)
            Denoise_Apply_Mix(self.__m_mixer, self.m_parameters, True)
            if self.__m_ready:
                self.__m_ready = False
                self.m_on_engine_loaded()
            return result
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_load_engine(self) -> ServiceResult[bool]:
        """Choose and load the engine now; blocks until it is warm."""
        try:
            if self.__m_ready:
                return ServiceResult.s_Ok(True, "")
            loaded = self.__m_loader.m_load(*self.__m_asked(), self.m_sample_rate)
            if loaded.m_is_ok():
                self.m_on_engine_loaded()
            return loaded
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_on_engine_loaded(self) -> bool:
        """Size the delay line, start the worker when audio runs, then switch the engine in."""
        try:
            self.__m_worker.m_set_host_rate(self.m_sample_rate)
            lag = self.__m_worker.m_get_lag(C.MAX_BLOCK_SAMPLES, C.MAX_STABILITY_MS)
            self.__m_delay_line.m_configure(
                self.__m_worker.m_get_core_delay() + lag, C.MAX_BLOCK_SAMPLES
            )
            self.__m_block = 0
            self.__m_new_geometry = True
            self.__m_sleep.m_reset()
            self.__m_apply_priority()
            with self.__m_switch:
                if self.__m_async:
                    self.__m_worker.m_start()
                self.__m_ready = True
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_apply_priority(self) -> bool:
        """Set the GPU priority; previews leave it alone."""
        try:
            return not self.__m_is_shadow and self.__m_loader.m_apply_priority(
                DenoiseParameterConfig.s_Text(self.m_parameters, P.GPU_PRIORITY)
            )
        except Exception:
            return False
        finally:
            pass

    def m_is_restart_required(self, model: str = "", device: str = "") -> bool:
        """Return True when this choice (default: the current one) is not what runs."""
        try:
            asked = self.__m_asked()
            return self.__m_loader.m_is_restart_required(model or asked[0], device or asked[1])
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
            with self.__m_switch:
                self.__m_async = True
                ready = self.__m_ready
                started = self.__m_worker.m_start() if ready else ServiceResult.s_Ok(True, "")
            self.__m_loader.m_arm()
            if not self.__m_is_shadow:
                self.__m_previews.m_start(self.m_sample_rate)
            return started
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_stop_async_worker(self) -> ServiceResult[bool]:
        """Audio stops: join the threads. The model stays loaded, except in a preview copy."""
        try:
            with self.__m_switch:
                self.__m_async = False
                stopped = self.__m_worker.m_stop()
            self.__m_loader.m_disarm()
            self.__m_previews.m_stop()
            if self.__m_is_shadow and stopped.m_is_ok():
                self.__m_ready = False
                self.__m_loader.m_unload()
            return stopped
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_is_async_worker_running(self) -> bool:
        """Return True between start and stop, also while the model is still loading."""
        try:
            return self.__m_async
        except Exception:
            return False
        finally:
            pass

    def __m_build_preview(self) -> AudioNode:
        """Build one preview copy with its own engine and state."""
        try:
            clone = DenoiseNode(
                self.m_node_id,
                self.m_name,
                self.m_sample_rate,
                self.m_implementation_status,
                self.__m_factory,
                self.__m_priority,
            )
            clone.m_configure_as_shadow(self.m_get_engine_id())
            clone.m_sync_from(self)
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
            self.__m_is_shadow = True
            self.__m_loader.m_use_processor(original)
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_restart_stream(self, clear_model: bool = True) -> bool:
        """Forget all queued and delayed audio."""
        try:
            self.__m_worker.m_restart_stream(clear_model)
            self.__m_delay_line.m_reset()
            self.__m_mixer.m_reset()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Fresh stream; the engine stays loaded."""
        try:
            super().m_reset()
            self.__m_block = 0
            self.__m_new_geometry = True
            self.__m_reduction_db = 0.0
            self.__m_sleep.m_reset()
            return self.__m_restart_stream()
        except Exception:
            return False
        finally:
            pass

    def m_prepare_resume(self) -> int:
        """Switched on again: start afresh and stay hidden until the voice is through."""
        try:
            if not self.__m_ready:
                return 0
            self.__m_sleep.m_reset()
            self.__m_restart_stream()
            return self.m_get_latency_samples()
        except Exception:
            return 0
        finally:
            pass

    def m_get_latency_samples(self) -> int:
        """Return engine delay + hop + block + stability; 0 while nothing is loaded."""
        try:
            if not self.__m_ready:
                return 0
            if self.__m_new_geometry:
                stability = DenoiseParameterConfig.s_Number(self.m_parameters, P.STABILITY_MS)
                lag = self.__m_worker.m_get_lag(self.__m_block, stability)
                return self.__m_worker.m_get_core_delay() + lag
            return self.__m_delay
        except Exception:
            return 0
        finally:
            pass

    def __m_set_geometry(self, n: int) -> bool:
        """First block, a larger block or a new stability buffer: the delay changes."""
        try:
            if self.__m_block > 0:
                self.__m_worker.m_restart_stream()
                self.__m_mixer.m_request_declick()
            self.__m_block = max(self.__m_block, n)
            self.__m_lag = self.__m_worker.m_get_lag(
                self.__m_block, DenoiseParameterConfig.s_Number(self.m_parameters, P.STABILITY_MS)
            )
            self.__m_delay = self.__m_worker.m_get_core_delay() + self.__m_lag
            self.__m_new_geometry = False
            return True
        except Exception:
            return False
        finally:
            pass

    def m_set_upstream_gate(self, is_present: bool, is_silent: bool, delay_samples: int) -> bool:
        """Audio thread, before each block: what the speech gate earlier in the chain does."""
        try:
            self.__m_upstream = (is_present, is_silent, delay_samples)
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_is_resting(self, n: int) -> bool:
        """Advance the sleep state; everything is cleared once, on falling asleep."""
        try:
            is_present, is_silent, between = self.__m_upstream
            margin = DspUnitConverter.s_MsToSamples(C.SLEEP_MARGIN_MS, self.m_sample_rate)
            drain = self.__m_delay + between + margin
            before = self.__m_sleep.m_get_state()
            state = self.__m_sleep.m_update(is_present, is_silent, n, drain)
            if state == SleepState.ASLEEP and before != state:
                self.__m_restart_stream(C.CLEAR_MODEL_MEMORY)
            return state == SleepState.ASLEEP
        except Exception:
            return False
        finally:
            pass

    def __m_play_without_engine(self, audio_buffer: np.ndarray, n: int) -> np.ndarray:
        """Nothing loaded: ask for the engine, then play what the fail policy says."""
        try:
            if self.__m_async:
                self.__m_loader.m_request(
                    *self.__m_asked(), self.m_sample_rate, self.m_on_engine_loaded
                )
            policy = DenoiseParameterConfig.s_Text(self.m_parameters, P.FAIL_POLICY)
            mute = policy == DenoiseFailPolicy.MUTE.value
            silent = mute and self.__m_loader.m_is_loading()
            return Denoise_Play_Without_Engine(
                audio_buffer, self.__m_scratch[0, :n], self.__m_mixer, silent
            )
        except Exception:
            return audio_buffer
        finally:
            pass

    def m_process_core(self, audio_buffer: np.ndarray) -> np.ndarray:
        """Queue the block, take what is clean, mix. Never waits for the engine."""
        try:
            n = int(audio_buffer.shape[0])
            if n <= 0 or n > C.MAX_BLOCK_SAMPLES:
                return audio_buffer
            if not self.__m_ready:
                return self.__m_play_without_engine(audio_buffer, n)
            if self.__m_new_geometry or n > self.__m_block:
                self.__m_set_geometry(n)
            source, dry, wet, out = self.__m_scratch[:, :n]
            if self.__m_is_resting(n):
                out.fill(0.0)
                return out
            DspUnitConverter.s_SanitizeInto(audio_buffer, source)
            self.__m_delay_line.m_write_and_read(source, dry, self.__m_delay)
            if self.__m_async:
                self.__m_worker.m_push(source, n)
            else:
                self.__m_worker.m_step_sync(source, n)
            valid = self.__m_worker.m_pull(wet, n, self.__m_lag)
            self.__m_mixer.m_mix_into(dry, wet, valid, out, n)
            self.__m_reduction_db = Denoise_Reduction_Db(dry, out, self.__m_reduction_db)
            self.m_telemetry.m_set_custom_metric(T.HEALTH, self.__m_worker.m_get_health().value)
            self.m_telemetry.m_set_custom_metric(T.REDUCTION_DB, self.__m_reduction_db)
            return out
        except Exception as exc:
            raise RuntimeError(f"DenoiseNode processing failed: {exc}") from exc
        finally:
            pass

    def m_get_denoise_status(self) -> dict[str, object]:
        """Status request: what runs, how hard it works, and whether a restart is needed."""
        try:
            self.__m_loader.m_retry_when_installed(*self.__m_asked())
            health = Denoise_Get_Health(
                self.m_enabled, self.__m_ready, self.__m_worker, self.__m_loader
            )
            status = Denoise_Build_Status(
                self.__m_worker,
                self.__m_loader,
                health,
                1000.0 * self.m_get_latency_samples() / self.m_sample_rate,
                self.__m_reduction_db,
            )
            status["restart_required"] = self.m_is_restart_required()
            status["asleep"] = self.__m_sleep.m_get_state() == SleepState.ASLEEP
            status["speech_gate_first"] = self.__m_upstream[0]
            return Denoise_Publish_Status(self.m_telemetry, status)
        except Exception:
            return {"health": DenoiseHealth.FAULT.value, "message": ""}
        finally:
            pass
