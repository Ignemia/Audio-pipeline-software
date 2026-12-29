"""Detectors that are loaded before the audio thread changes to them."""

import threading
import weakref
from collections.abc import Callable, Iterable

from src.dsp_core import DspLog, ServiceResult, StatusCode
from src.dsp_nodes.speech_gate.enums import VadBackendId
from src.dsp_nodes.speech_gate.heuristic_vad_runner import HeuristicVadRunner
from src.dsp_nodes.speech_gate.i_vad_runner_factory import IVadRunnerFactory
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants
from src.dsp_nodes.speech_gate.vad_model_runner import VadModelRunner


class DetectorSupply:
    """Hands out what m_stock loaded; one runner serves one gate, so each is given once.

    While audio runs nothing else is handed out, because loading a model would stop the sound.
    Without audio a detector is built when it is asked for.
    """

    def __init__(self, factory: IVadRunnerFactory, is_audio_running: Callable[[], bool]) -> None:
        """Nothing is loaded yet."""
        try:
            self.__m_factory: IVadRunnerFactory = factory
            self.__m_is_audio_running: Callable[[], bool] = is_audio_running
            self.__m_lock: threading.Lock = threading.Lock()  # not for the DSP thread
            self.__m_loaded: dict[tuple[VadBackendId, str], ServiceResult[VadModelRunner]] = {}
            self.__m_copies: weakref.WeakSet[DetectorSupply] = weakref.WeakSet()
            self.__m_missed: tuple[VadBackendId, str] | None = None  # asked for in vain
        except Exception as exc:
            raise RuntimeError(f"Failed to initialize DetectorSupply: {exc}") from exc
        finally:
            pass

    def m_add_copy(self, supply: "DetectorSupply") -> bool:
        """Load for this solo copy too: it follows the original on the DSP thread."""
        try:
            with self.__m_lock:
                self.__m_copies.add(supply)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_stock(self, choices: Iterable[tuple[VadBackendId, str]]) -> bool:
        """Control thread: load one detector per choice, here and for every solo copy.

        A choice that does not load is remembered with its reason. Earlier stock is let go.
        """
        try:
            wanted = list(dict.fromkeys(choices))
            with self.__m_lock:
                loaded: dict[tuple[VadBackendId, str], ServiceResult[VadModelRunner]] = {}
                for choice in wanted:
                    present = self.__m_loaded.get(choice)
                    if present is None or present.m_is_err():
                        present = self.__m_factory.m_create(*choice)
                    loaded[choice] = present
                self.__m_loaded = loaded
                copies = list(self.__m_copies)
            for copy in copies:
                copy.m_stock(wanted)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_stock_missed(self) -> bool:
        """Control thread: load what was asked for in vain while audio ran, copies included."""
        try:
            with self.__m_lock:
                choice, self.__m_missed = self.__m_missed, None
                if choice is not None and choice not in self.__m_loaded:
                    self.__m_loaded[choice] = self.__m_factory.m_create(*choice)
                copies = list(self.__m_copies)
            for copy in copies:
                copy.m_stock_missed()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_has_failed(self, choice: tuple[VadBackendId, str]) -> bool:
        """Return True when this choice was stocked and did not load."""
        try:
            with self.__m_lock:
                present = self.__m_loaded.get(choice)
                return present is not None and present.m_is_err()
        except Exception:
            return True
        finally:
            pass

    def m_retry_failed(self) -> bool:
        """Control thread: a model was downloaded, so load again what was missing before."""
        try:
            with self.__m_lock:
                for choice, present in list(self.__m_loaded.items()):
                    if present.m_is_err():
                        self.__m_loaded[choice] = self.__m_factory.m_create(*choice)
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_take(self, choice: tuple[VadBackendId, str]) -> VadModelRunner | None:
        """Give away the loaded detector of this choice, None when there is none."""
        try:
            present = self.__m_loaded.get(choice)
            if present is None or present.m_is_err():
                return None
            self.__m_loaded.pop(choice, None)
            return present.m_get_data()
        except Exception:
            return None
        finally:
            pass

    def m_take_loaded(self, backend: VadBackendId, model_path: str) -> VadModelRunner | None:
        """Give away the detector loaded ahead for this choice, None when there is none."""
        try:
            return self.__m_take((backend, model_path))
        except Exception:
            return None
        finally:
            pass

    def m_create(self, backend: VadBackendId, model_path: str) -> ServiceResult[VadModelRunner]:
        """Return the detector of an edit, or why there is none."""
        try:
            runner = self.__m_take((backend, model_path))
            if runner is not None:
                return ServiceResult.s_Ok(runner, SpeechGateConstants.MSG_RUNNER_OK)
            if not self.__m_is_audio_running():
                return self.__m_factory.m_create(backend, model_path)
            refused = self.__m_loaded.get((backend, model_path))
            if refused is not None:
                return refused
            self.__m_missed = (backend, model_path)
            return ServiceResult.s_Err(SpeechGateConstants.MSG_NOT_LOADED_AHEAD, StatusCode.ERROR)
        except Exception as exc:
            failed = f"{SpeechGateConstants.MSG_RUNNER_FAILED}: {exc}"
            return ServiceResult.s_Err(failed, StatusCode.ERROR)
        finally:
            pass

    def m_create_with_fallback(
        self, backend: VadBackendId, model_path: str
    ) -> VadModelRunner | None:
        """Return the detector or its stand-in; None: not loaded ahead, keep the running one."""
        try:
            default_choice = (backend, SpeechGateConstants.DEFAULT_MODEL_PATH)
            runner = self.__m_take((backend, model_path))
            if runner is None and not self.__m_is_audio_running():
                return self.__m_factory.m_create_with_fallback(backend, model_path)
            if runner is None:
                runner = self.__m_take(default_choice)
            refused = self.__m_loaded.get(default_choice)
            if runner is None and refused is None:
                self.__m_missed = (backend, model_path)
            if runner is not None or refused is None:
                return runner
            DspLog.s_Warning(
                SpeechGateConstants.MSG_DETECTOR_REPLACED,
                SpeechGateConstants.LOG_COMPONENT,
                backend=str(backend),
                reason=refused.m_get_message(),
            )
            return HeuristicVadRunner()
        except Exception:
            return None
        finally:
            pass
