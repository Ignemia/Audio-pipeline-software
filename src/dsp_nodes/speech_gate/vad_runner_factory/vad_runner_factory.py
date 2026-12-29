"""Builds VadModelRunner backends; errors leave the caller's current runner in place."""

from typing import ClassVar

from src.dsp_core import DspLog, ServiceResult, StatusCode
from src.dsp_nodes.speech_gate.enums import VadBackendId
from src.dsp_nodes.speech_gate.heuristic_vad_runner import HeuristicVadRunner
from src.dsp_nodes.speech_gate.i_vad_runner_factory import IVadRunnerFactory
from src.dsp_nodes.speech_gate.resonant_cnn_runner import ResonantCnnRunner
from src.dsp_nodes.speech_gate.silero_vad_runner import SileroVadRunner
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants
from src.dsp_nodes.speech_gate.vad_model_runner import VadModelRunner


class VadRunnerFactory(IVadRunnerFactory):
    """Backend id + model path -> ready runner."""

    RUNNERS: ClassVar[dict[VadBackendId | None, type[VadModelRunner]]] = {
        VadBackendId.HEURISTIC: HeuristicVadRunner,
        VadBackendId.SILERO_ONNX: SileroVadRunner,
        VadBackendId.RESONANT_CNN: ResonantCnnRunner,
    }

    def m_create(
        self, backend: VadBackendId | None, model_path: str
    ) -> ServiceResult[VadModelRunner]:
        """Return a ready runner, or an error (IVadRunnerFactory)."""
        try:
            return VadRunnerFactory.s_Create(backend, model_path)
        except Exception as exc:
            failed = f"{SpeechGateConstants.MSG_RUNNER_FAILED}: {exc}"
            return ServiceResult.s_Err(failed, StatusCode.ERROR)
        finally:
            pass

    def m_create_with_fallback(
        self, backend: VadBackendId | None, model_path: str
    ) -> VadModelRunner:
        """Return the requested runner or its stand-in (IVadRunnerFactory)."""
        try:
            return VadRunnerFactory.s_CreateWithFallback(backend, model_path)
        except Exception:
            return HeuristicVadRunner()
        finally:
            pass

    @staticmethod
    def s_Create(backend: VadBackendId | None, model_path: str) -> ServiceResult[VadModelRunner]:
        """Return a ready runner, or an error (unknown backend, missing model, no ORT)."""
        try:
            runner_class = VadRunnerFactory.RUNNERS.get(backend)
            if runner_class is None:
                return ServiceResult.s_Err(
                    f"{SpeechGateConstants.MSG_BACKEND_UNKNOWN}: {backend}",
                    StatusCode.INVALID_PARAMETER,
                )
            runner = runner_class()
            loaded = runner.m_load(model_path)
            if loaded.m_is_err():
                return ServiceResult.s_Err(loaded.m_get_message(), loaded.m_get_code())
            return ServiceResult.s_Ok(runner, SpeechGateConstants.MSG_RUNNER_OK)
        except Exception as exc:
            failed = f"{SpeechGateConstants.MSG_RUNNER_FAILED}: {exc}"
            return ServiceResult.s_Err(failed, StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def s_CreateWithFallback(backend: VadBackendId | None, model_path: str) -> VadModelRunner:
        """Return the requested runner, or the first stand-in that loads.

        A file that is not for this backend gives way to its default model, ResonantCNN then to
        Silero; the heuristic one always works.
        """
        try:
            choices = [(backend, model_path)]
            if model_path:
                choices.append((backend, SpeechGateConstants.DEFAULT_MODEL_PATH))
            if backend == VadBackendId.RESONANT_CNN:
                choices.append((VadBackendId.SILERO_ONNX, SpeechGateConstants.DEFAULT_MODEL_PATH))
            for wanted, path in choices:
                res = VadRunnerFactory.s_Create(wanted, path)
                runner = res.m_get_data()
                if res.m_is_ok() and runner is not None:
                    return runner
                DspLog.s_Warning(
                    SpeechGateConstants.MSG_DETECTOR_REPLACED,
                    SpeechGateConstants.LOG_COMPONENT,
                    backend=str(wanted),
                    reason=res.m_get_message(),
                )
            return HeuristicVadRunner()
        except Exception:
            return HeuristicVadRunner()
        finally:
            pass
