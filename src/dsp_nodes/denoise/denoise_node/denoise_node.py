"""AI Denoise: one model per session on a worker thread, mixed with the delayed microphone."""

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
from src.dsp_math import BypassCrossfader, CircularDelayLine, DspUnitConverter
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants as C
from src.dsp_nodes.denoise.denoise_engine_factory import DenoiseEngineFactory
from src.dsp_nodes.denoise.denoise_engine_loader import DenoiseEngineLoader
from src.dsp_nodes.denoise.denoise_inference_worker import DenoiseInferenceWorker
from src.dsp_nodes.denoise.denoise_node.utils import (
    Denoise_Build_Status,
    Denoise_Get_Health,
    Denoise_Publish_Status,
    Denoise_Reduction_Db,
)
from src.dsp_nodes.denoise.denoise_param_keys import DenoiseParamKeys as P
from src.dsp_nodes.denoise.denoise_parameter_config import DenoiseParameterConfig
from src.dsp_nodes.denoise.denoise_sleep_controller import DenoiseSleepController
from src.dsp_nodes.denoise.denoise_telemetry_keys import DenoiseTelemetryKeys as T
from src.dsp_nodes.denoise.dry_wet_mixer import DryWetMixer
from src.dsp_nodes.denoise.enums import (
    DenoiseEngineId,
    DenoiseFailPolicy,
    DenoiseHealth,
    DenoiseSleepState,
)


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
            self.__m_worker: DenoiseInferenceWorker = DenoiseInferenceWorker(self.__m_factory)
            self.__m_loader: DenoiseEngineLoader = DenoiseEngineLoader(
                self.__m_factory, self.__m_worker, self.__m_priority
            )
            capacity = C.INITIAL_BLOCK_SAMPLES
            self.__m_mixer: DryWetMixer = DryWetMixer(sample_rate, capacity)
            self.__m_delay_line: CircularDelayLine = CircularDelayLine(1)
            self.__m_scratch: np.ndarray = np.zeros((4, capacity), np.float32)
            self.__m_sleep: DenoiseSleepController = DenoiseSleepController()
            self.__m_upstream: tuple[bool, bool, int] = (False, False, 0)
            self.__m_ready: bool = False
            self.__m_async: bool = False
            self.__m_is_shadow: bool = False
            self.__m_block: int = 0
            self.__m_lag: int = 0
            self.__m_delay: int = 0
            self.__m_new_geometry: bool = True
            self.__m_reduction_db: float = 0.0
            self.__m_apply_parameters(True)
        except Exception as exc:
            raise RuntimeError(f"Failed initializing DenoiseNode: {exc}") from exc
        finally:
            pass

    # ------------------------------------------------------------------ parameters

    def __m_text(self, key: str) -> str:
        """Return a parameter as text."""
        try:
            return str(self.m_parameters.get(key, ""))
        except Exception:
            return ""
        finally:
            pass

    def __m_number(self, key: str) -> float:
        """Return a parameter as a number."""
        try:
            return float(self.__m_text(key))
        except Exception:
            return 0.0
        finally:
            pass

    def __m_apply_parameters(self, immediate: bool) -> bool:
        """Hand the mix settings to the mixer."""
        try:
            self.__m_mixer.m_set_limit_db(self.__m_number(P.LIMIT), immediate)
            return self.__m_mixer.m_set_mute(
                self.__m_text(P.FAIL_POLICY) == DenoiseFailPolicy.MUTE.value
            )
        except Exception:
            return False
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
            self.__m_apply_parameters(self.__m_block == 0)
            if changed and param_name == P.STABILITY_MS:
                self.__m_new_geometry = True
            elif changed and param_name == P.GPU_PRIORITY:
                self.__m_apply_priority()
            elif changed and param_name in (P.MODEL, P.ADAPTER):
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
            return self.__m_apply_parameters(self.__m_block == 0)
        except Exception:
            return False
        finally:
            pass

    def m_set_sample_rate(self, sample_rate: int) -> ServiceResult[bool]:
        """Rebuild the resamplers and fades; the engine stays loaded."""
        try:
            result = super().m_set_sample_rate(sample_rate)
            if result.m_is_err():
                return result
            self.__m_mixer.m_configure(sample_rate)
            self.__m_apply_parameters(True)
            if self.__m_ready:
                self.__m_ready = False
                self.__m_worker.m_stop()
                self.m_on_engine_loaded()
            return result
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    # ------------------------------------------------------------------ engine

    def m_load_engine(self) -> ServiceResult[bool]:
        """Choose and load the engine now; blocks until it is warm."""
        try:
            if self.__m_ready:
                return ServiceResult.s_Ok(True, "")
            loaded = self.__m_loader.m_load(
                self.__m_text(P.MODEL), self.__m_text(P.ADAPTER), self.m_sample_rate
            )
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
            self.__m_delay_line.m_configure(self.__m_worker.m_get_core_delay() + lag)
            self.__m_block = 0
            self.__m_new_geometry = True
            self.__m_sleep.m_reset()
            self.__m_apply_priority()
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
                self.__m_text(P.GPU_PRIORITY)
            )
        except Exception:
            return False
        finally:
            pass

    def m_is_restart_required(self, model: str = "", adapter: str = "") -> bool:
        """Return True when this choice (default: the current one) is not what runs."""
        try:
            return self.__m_loader.m_is_restart_required(
                model or self.__m_text(P.MODEL), adapter or self.__m_text(P.ADAPTER)
            )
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
        """Audio starts: run on the worker thread from now on."""
        try:
            self.__m_async = True
            return self.__m_worker.m_start() if self.__m_ready else ServiceResult.s_Ok(True, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_stop_async_worker(self) -> ServiceResult[bool]:
        """Audio stops: join the thread. The model stays loaded, except in a preview copy."""
        try:
            self.__m_async = False
            stopped = self.__m_worker.m_stop()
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

    # ------------------------------------------------------------------ copies and resets

    def m_create_audition_clone(self) -> AudioNode:
        """Preview copy with its own engine and state."""
        try:
            clone = DenoiseNode(
                self.m_node_id,
                self.m_name,
                self.m_sample_rate,
                self.m_implementation_status,
                self.__m_factory,
                self.__m_priority,
            )
            clone.m_configure_as_shadow(self.__m_async, self.m_get_engine_id())
            clone.m_sync_from(self)
            return clone
        except Exception as exc:
            raise RuntimeError(f"Failed cloning DenoiseNode: {exc}") from exc
        finally:
            pass

    def m_configure_as_shadow(self, run_async: bool, original: DenoiseEngineId | None) -> bool:
        """Mark this node as a preview of a node running original; it runs on the processor."""
        try:
            self.__m_is_shadow = True
            self.__m_loader.m_use_processor(original)
            self.__m_async = run_async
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
                lag = self.__m_worker.m_get_lag(self.__m_block, self.__m_number(P.STABILITY_MS))
                return self.__m_worker.m_get_core_delay() + lag
            return self.__m_delay
        except Exception:
            return 0
        finally:
            pass

    # ------------------------------------------------------------------ audio thread

    def __m_set_geometry(self, n: int) -> bool:
        """First block, a larger block or a new stability buffer: the delay changes."""
        try:
            if self.__m_block > 0:
                self.__m_worker.m_restart_stream()
                self.__m_mixer.m_request_declick()
            self.__m_block = max(self.__m_block, n)
            self.__m_lag = self.__m_worker.m_get_lag(
                self.__m_block, self.__m_number(P.STABILITY_MS)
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
            drain = self.__m_delay + between + int(C.SLEEP_MARGIN_MS * self.m_sample_rate / 1000.0)
            before = self.__m_sleep.m_get_state()
            state = self.__m_sleep.m_update(is_present, is_silent, n, drain)
            if state == DenoiseSleepState.ASLEEP and before != state:
                self.__m_restart_stream(C.CLEAR_MODEL_MEMORY)
            return state == DenoiseSleepState.ASLEEP
        except Exception:
            return False
        finally:
            pass

    def __m_play_without_engine(self, audio_buffer: np.ndarray, n: int) -> np.ndarray:
        """Nothing loaded: pass the microphone, or stay silent while loading under "mute"."""
        try:
            if self.__m_async:
                self.__m_loader.m_request(
                    self.__m_text(P.MODEL),
                    self.__m_text(P.ADAPTER),
                    self.m_sample_rate,
                    self.m_on_engine_loaded,
                )
            mute = self.__m_text(P.FAIL_POLICY) == DenoiseFailPolicy.MUTE.value
            if mute and self.__m_loader.m_is_loading():
                self.__m_scratch[0, :n].fill(0.0)
                self.__m_mixer.m_hold(0.0)
                return self.__m_scratch[0, :n]
            self.__m_mixer.m_hold(float(audio_buffer[n - 1]))
            return audio_buffer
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
            if self.__m_scratch.shape[1] < n:  # only for a block larger than ever before
                self.__m_scratch = np.zeros((4, n), np.float32)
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

    # ------------------------------------------------------------------ status

    def m_get_denoise_status(self) -> dict[str, object]:
        """Status request: what runs, how hard it works, and whether a restart is needed."""
        try:
            self.__m_loader.m_retry_when_installed(self.__m_text(P.MODEL), self.__m_text(P.ADAPTER))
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
            status["asleep"] = self.__m_sleep.m_get_state() == DenoiseSleepState.ASLEEP
            status["speech_gate_first"] = self.__m_upstream[0]
            return Denoise_Publish_Status(self.m_telemetry, status)
        except Exception:
            return {"health": DenoiseHealth.FAULT.value, "message": ""}
        finally:
            pass
