"""Owns the detector of one speech gate: which runner is loaded and the worker that runs it."""

from collections.abc import Callable, Mapping

from src.dsp_core import DspLog, IPreparedVoiceDetector, ServiceResult, StatusCode
from src.dsp_nodes.speech_gate.detector_supply import DetectorSupply
from src.dsp_nodes.speech_gate.enums import VadBackendId
from src.dsp_nodes.speech_gate.i_vad_runner_factory import IVadRunnerFactory
from src.dsp_nodes.speech_gate.prepared_detector_runner import PreparedDetectorRunner
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants
from src.dsp_nodes.speech_gate.speech_gate_param_keys import SpeechGateParamKeys
from src.dsp_nodes.speech_gate.speech_gate_parameter_config import SpeechGateParameterConfig
from src.dsp_nodes.speech_gate.vad_inference_worker import VadInferenceWorker
from src.dsp_nodes.speech_gate.vad_model_runner import VadModelRunner
from src.dsp_nodes.speech_gate.vad_runner_factory import VadRunnerFactory


class DetectorRunnerHost:
    """Creates, switches, reloads and restores the VAD runner; decides nothing about speech.

    An injected runner (tests, offline tools) is pinned: backend/modelPath edits are still
    validated by building the backend, but the injected runner keeps running.
    While the worker thread runs, a change takes only what m_load_ahead loaded before.
    """

    def __init__(
        self,
        runner: VadModelRunner | None,
        config: SpeechGateParameterConfig,
        runner_factory: IVadRunnerFactory | None,
        restart_decision: Callable[[], bool],
        configure_decision: Callable[[SpeechGateParameterConfig], bool],
    ) -> None:
        """Bind (or build) the runner and create its worker.

        A new runner starts the decision over: restart_decision runs before the worker goes on,
        configure_decision after it, because the hop length may have changed.
        """
        try:
            self.__m_factory: IVadRunnerFactory = runner_factory or VadRunnerFactory()
            self.__m_pinned: bool = runner is not None
            self.__m_runner: VadModelRunner = (
                runner
                if runner is not None
                else self.__m_factory.m_create_with_fallback(config.m_backend, config.m_model_path)
            )
            self.__m_worker: VadInferenceWorker = VadInferenceWorker()
            self.__m_supply: DetectorSupply = DetectorSupply(
                self.__m_factory, lambda: self.__m_worker.m_is_running()
            )
            self.__m_sample_rate: int = 0
            self.__m_restart_decision: Callable[[], bool] = restart_decision
            self.__m_configure_decision: Callable[[SpeechGateParameterConfig], bool] = (
                configure_decision
            )
            self.__m_used_choices: set[tuple[VadBackendId, str]] = {
                (config.m_backend, config.m_model_path)
            }
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize DetectorRunnerHost: {exc}") from exc
        finally:
            pass

    def m_configure_rate(self, sample_rate: int, config: SpeechGateParameterConfig) -> bool:
        """Audio starts: point the worker at sample_rate; a running thread is restarted.

        A thread too busy to stop keeps its worker and runner until it ends; new ones take over.
        """
        try:
            self.__m_sample_rate = sample_rate
            if not self.__m_worker.m_is_running():
                return self.m_install_runner(self.__m_runner, config)
            if self.__m_worker.m_stop().m_is_err():
                if self.__m_pinned:
                    self.__m_worker.m_start()  # takes the stop back
                    return False
                self.__m_runner = self.__m_factory.m_create_with_fallback(
                    config.m_backend, config.m_model_path
                )
                self.__m_worker = VadInferenceWorker.s_ReplaceBusy()
            is_installed = self.m_install_runner(self.__m_runner, config)
            self.__m_worker.m_start()
            return is_installed
        except Exception:
            return False
        finally:
            pass

    def m_has_fault(self) -> bool:
        """Return True after a runner exception or while the runner is not ready."""
        try:
            return self.__m_worker.m_has_fault() or not self.__m_runner.m_is_ready()
        except Exception:
            return True
        finally:
            pass

    def m_install_runner(
        self, runner: VadModelRunner, config: SpeechGateParameterConfig
    ) -> bool:
        """Swap the backend only when the worker accepts it; the detector restarts (warm-up).

        A running worker thread takes the runner over by itself: nobody waits for it.
        """
        try:
            if self.__m_worker.m_is_running():
                is_accepted = self.__m_worker.m_request_change(runner)
            else:
                rate = self.__m_sample_rate
                is_accepted = self.__m_worker.m_configure(rate, runner).m_is_ok()
                if not is_accepted:
                    self.__m_worker.m_configure(rate, self.__m_runner)
            if is_accepted:
                self.__m_runner = runner
            self.__m_restart_decision()
            return is_accepted and self.__m_configure_decision(config)
        except Exception:
            return False
        finally:
            pass

    def m_switch_backend(
        self, changes: Mapping[str, object], config: SpeechGateParameterConfig
    ) -> ServiceResult[bool]:
        """Build the detector for new backend/modelPath values; errors keep the old runner.

        A choice that was configured since the settings were loaded stays selectable without
        its model, so Cancel and rollback can always return to it (KD-046, KD-050).
        """
        try:
            backend = VadBackendId(changes.get(SpeechGateParamKeys.BACKEND, config.m_backend))
            path = str(changes.get(SpeechGateParamKeys.MODEL_PATH, config.m_model_path))
            if backend == config.m_backend and path == config.m_model_path:
                return ServiceResult.s_Ok(True, "")
            runner_result = self.__m_supply.m_create(backend, path)
            if runner_result.m_is_err() and path and path == config.m_model_path:
                # that file was chosen for the other detector
                default_path = SpeechGateConstants.DEFAULT_MODEL_PATH
                runner_result = self.__m_supply.m_create(backend, default_path)
            runner = runner_result.m_get_data()
            if runner_result.m_is_err() or runner is None:
                kept = f"{SpeechGateConstants.MSG_DETECTOR_KEPT}: {runner_result.m_get_message()}"
                if (backend, path) not in self.__m_used_choices:
                    return ServiceResult.s_Err(kept, runner_result.m_get_code(), False)
                if self.__m_is_running(backend):
                    return ServiceResult.s_Ok(True, kept)
                runner = self.__m_supply.m_create_with_fallback(backend, path)
            if runner is None:
                return runner_result.m_as_error(False)
            if not self.__m_pinned and not self.m_install_runner(runner, config):
                return ServiceResult.s_Err(
                    SpeechGateConstants.MSG_BACKEND_SWITCH_FAILED, StatusCode.ERROR, False
                )
            self.__m_used_choices.add((backend, path))
            return ServiceResult.s_Ok(True, SpeechGateConstants.MSG_RUNNER_OK)
        except Exception as exc:
            failed = f"{SpeechGateConstants.MSG_BACKEND_SWITCH_FAILED}: {exc}"
            return ServiceResult.s_Err(failed, StatusCode.ERROR, False)
        finally:
            pass

    def m_rebuild_if_changed(
        self, previous: tuple[VadBackendId, str], config: SpeechGateParameterConfig
    ) -> bool:
        """After a defaults restore, rebuild an unpinned runner whose backend/path changed."""
        try:
            self.__m_used_choices = {(config.m_backend, config.m_model_path)}
            if (config.m_backend, config.m_model_path) == previous or self.__m_pinned:
                return True
            return self.__m_rebuild(config)
        except Exception:
            return False
        finally:
            pass

    def m_restore_backend(self, config: SpeechGateParameterConfig) -> bool:
        """Saved choice whose model is missing: keep it, run what runs or a fallback (KD-039)."""
        try:
            self.__m_used_choices.add((config.m_backend, config.m_model_path))
            return self.__m_pinned or self.__m_rebuild(config)
        except Exception:
            return False
        finally:
            pass

    def m_repair_runner(self, config: SpeechGateParameterConfig) -> bool:
        """Install the chosen detector where another one runs, once it was loaded ahead.

        Nothing is loaded here: a stand-in stays, and no warm-up starts over for nothing.
        """
        try:
            if self.__m_pinned or self.m_is_model_loaded(config):
                return True
            loaded = self.__m_supply.m_take_loaded(config.m_backend, config.m_model_path)
            return loaded is None or self.m_install_runner(loaded, config)
        except Exception:
            return False
        finally:
            pass

    def __m_rebuild(self, config: SpeechGateParameterConfig) -> bool:
        """Install the runner for the current backend/path.

        One that does not load never replaces a running detector of the same backend.
        """
        try:
            if self.__m_is_running(config.m_backend):
                wanted = self.__m_supply.m_create(config.m_backend, config.m_model_path)
                present = wanted.m_get_data()
                if wanted.m_is_ok() and present is not None:
                    return self.m_install_runner(present, config)
                DspLog.s_Warning(
                    SpeechGateConstants.MSG_DETECTOR_KEPT,
                    SpeechGateConstants.LOG_COMPONENT,
                    backend=str(config.m_backend),
                    reason=wanted.m_get_message(),
                )
                return True
            runner = self.__m_supply.m_create_with_fallback(config.m_backend, config.m_model_path)
            if runner is None:
                return self.m_is_model_loaded(config)
            return self.m_install_runner(runner, config)
        except Exception:
            return False
        finally:
            pass

    def __m_is_running(self, backend: VadBackendId) -> bool:
        """Return True while the model of this backend is loaded and answers."""
        try:
            return self.__m_runner.m_is_ready() and self.__m_runner.m_get_backend_id() == backend
        except Exception:
            return False
        finally:
            pass

    def m_load_ahead(
        self, config: SpeechGateParameterConfig, wanted: Mapping[str, object], from_defaults: bool
    ) -> bool:
        """Control thread: load what taking over wanted needs, for this gate and its solo copies.

        from_defaults: the settings go back to their defaults first, as when a file is loaded.
        False when the detector that wanted asks for did not load.
        """
        try:
            present = (config.m_backend, config.m_model_path)
            defaults = SpeechGateParameterConfig()
            first = (defaults.m_backend, defaults.m_model_path) if from_defaults else present
            target = DetectorRunnerHost.c_ReadChoice(config, wanted, first)
            if present == first == target:
                return self.__m_supply.m_stock_missed()  # for a solo copy that missed a change
            choices = [first] if first != present else []
            if target != first:
                choices += [target, (target[0], SpeechGateConstants.DEFAULT_MODEL_PATH)]
            is_stocked = self.__m_supply.m_stock(choices)
            return is_stocked and not self.__m_supply.m_has_failed(target)
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_ReadChoice(
        config: SpeechGateParameterConfig,
        wanted: Mapping[str, object],
        first: tuple[VadBackendId, str],
    ) -> tuple[VadBackendId, str]:
        """Return backend and model path as they will be; a value that is refused stays as first."""
        try:
            keys = SpeechGateParamKeys
            backend, path = first
            asked_backend = config.m_validate(keys.BACKEND, wanted.get(keys.BACKEND, backend))
            if asked_backend.m_is_ok():
                backend = VadBackendId(asked_backend.m_get_data())
            asked_path = config.m_validate(keys.MODEL_PATH, wanted.get(keys.MODEL_PATH, path))
            if asked_path.m_is_ok():
                path = str(asked_path.m_get_data())
            return backend, path
        except Exception as exc:
            raise RuntimeError(f"Reading the wanted detector failed: {exc}") from exc
        finally:
            pass

    def m_add_copy(self, copy: "DetectorRunnerHost") -> bool:
        """Load detectors for the gate of a solo copy too, whenever this one prepares a change."""
        try:
            return self.__m_supply.m_add_copy(copy.__m_supply)
        except Exception:
            return False
        finally:
            pass

    def m_prepare_runner(
        self, config: SpeechGateParameterConfig, backend: str
    ) -> PreparedDetectorRunner | None:
        """Off the DSP thread: build the runner for backend (runner None = already running).

        Returns None for a pinned runner or when another detector is configured. The result is
        handed to m_reload_runner by the caller, so no state is shared.
        """
        try:
            self.__m_supply.m_retry_failed()
            asked = VadBackendId.s_TryFromStr(backend)
            current = self.__m_runner
            running = current.m_get_backend_id() if current.m_is_ready() else None
            if self.__m_pinned or config.m_backend != asked:
                return None
            if running is not None and running == asked:
                return PreparedDetectorRunner(config.m_backend, config.m_model_path, None)
            runner = self.__m_factory.m_create_with_fallback(config.m_backend, config.m_model_path)
            return PreparedDetectorRunner(config.m_backend, config.m_model_path, runner)
        except Exception:
            return None
        finally:
            pass

    def m_reload_runner(
        self, config: SpeechGateParameterConfig, prepared: IPreparedVoiceDetector | None
    ) -> ServiceResult[bool]:
        """DSP thread: install a prepared runner, never build one; OK when a model runs.

        The heuristic stand-in for a missing model does not count.
        A missing or stale preparation (settings changed meanwhile) keeps the current runner.
        The error says which of these it was.
        """
        try:
            refused = SpeechGateConstants.MSG_RELOAD_REFUSED
            if not isinstance(prepared, PreparedDetectorRunner):
                missing = SpeechGateConstants.MSG_RELOAD_NOT_PREPARED
                return ServiceResult.s_Err(missing, StatusCode.ERROR, False)
            built_for = (prepared.m_backend, prepared.m_model_path)
            if built_for != (config.m_backend, config.m_model_path):
                stale = SpeechGateConstants.MSG_RELOAD_STALE
                return ServiceResult.s_Err(stale, StatusCode.ERROR, False)
            runner = prepared.m_runner
            if runner is not None and not self.m_install_runner(runner, config):
                return ServiceResult.s_Err(refused, StatusCode.ERROR, False)
            if self.m_is_model_loaded(config):
                return ServiceResult.s_Ok(True, SpeechGateConstants.MSG_RUNNER_OK)
            fallback = SpeechGateConstants.MSG_RELOAD_FALLBACK
            return ServiceResult.s_Err(fallback, StatusCode.ERROR, False)
        except Exception as exc:
            failed = f"{SpeechGateConstants.MSG_RELOAD_REFUSED}: {exc}"
            return ServiceResult.s_Err(failed, StatusCode.ERROR, False)
        finally:
            pass

    def m_is_model_loaded(self, config: SpeechGateParameterConfig) -> bool:
        """Ready runner of the requested backend (or the pinned runner)."""
        try:
            ready = self.__m_runner.m_is_ready()
            return ready and (
                self.__m_pinned or self.__m_runner.m_get_backend_id() == config.m_backend
            )
        except Exception:
            return False
        finally:
            pass

    def m_get_hop_ms(self) -> float:
        """Return the runner hop duration in milliseconds."""
        try:
            return float(self.__m_runner.m_get_hop_ms())
        except Exception:
            return 0.0
        finally:
            pass

    def m_get_runner(self) -> VadModelRunner:
        """Return the active runner."""
        try:
            return self.__m_runner
        except Exception as exc:
            raise RuntimeError("VAD runner unavailable") from exc
        finally:
            pass

    def m_get_worker(self) -> VadInferenceWorker:
        """Return the inference worker (telemetry: drops, inference time, delay)."""
        try:
            return self.__m_worker
        except Exception as exc:
            raise RuntimeError("VAD worker unavailable") from exc
        finally:
            pass
