"""Builds VadModelRunner backends; errors leave the caller's current runner in place."""

from typing import Any

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.speech_gate.enums import VadBackendId
from src.dsp_nodes.speech_gate.heuristic_vad_runner import HeuristicVadRunner
from src.dsp_nodes.speech_gate.resonant_cnn_runner import ResonantCnnRunner
from src.dsp_nodes.speech_gate.silero_vad_runner import SileroVadRunner
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants
from src.dsp_nodes.speech_gate.vad_model_runner import VadModelRunner


class VadRunnerFactory:
    """Backend id + model path -> ready runner."""

    @staticmethod
    def s_Create(backend: VadBackendId | None, model_path: str) -> ServiceResult[VadModelRunner]:
        """Return a ready runner, or an error (unknown backend, missing model, no ORT)."""
        try:
            if backend == VadBackendId.HEURISTIC:
                return ServiceResult.s_Ok(HeuristicVadRunner(), SpeechGateConstants.MSG_RUNNER_OK)
            if backend == VadBackendId.SILERO_ONNX:
                runner = SileroVadRunner()
                loaded = runner.m_load(model_path)
                if loaded.m_is_err():
                    return ServiceResult.s_Err(loaded.m_get_message(), loaded.m_get_code())
                return ServiceResult.s_Ok(runner, SpeechGateConstants.MSG_RUNNER_OK)
            if backend == VadBackendId.RESONANT_CNN:
                cnn = ResonantCnnRunner()
                cnn_loaded = cnn.m_load(model_path)
                if cnn_loaded.m_is_err():
                    return ServiceResult.s_Err(cnn_loaded.m_get_message(), cnn_loaded.m_get_code())
                return ServiceResult.s_Ok(cnn, SpeechGateConstants.MSG_RUNNER_OK)
            return ServiceResult.s_Err(
                f"{SpeechGateConstants.MSG_BACKEND_UNKNOWN}: {backend}",
                StatusCode.INVALID_PARAMETER,
            )
        except Exception as exc:
            failed = f"{SpeechGateConstants.MSG_RUNNER_FAILED}: {exc}"
            return ServiceResult.s_Err(failed, StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def s_BackendName(runner: Any) -> str:
        """Return the backend id of a runner as a string ('' when unknown)."""
        try:
            backend = runner.m_get_backend_id()
            return str(getattr(backend, "value", backend))
        except Exception:
            return ""
        finally:
            pass

    @staticmethod
    def s_CreateWithFallback(backend: VadBackendId | None, model_path: str) -> VadModelRunner:
        """Return the requested runner; ResonantCNN falls back to Silero, then the heuristic one."""
        try:
            res = VadRunnerFactory.s_Create(backend, model_path)
            runner = res.m_get_data()
            if res.m_is_ok() and runner is not None:
                return runner
            if backend == VadBackendId.RESONANT_CNN:
                silero = VadRunnerFactory.s_Create(VadBackendId.SILERO_ONNX, "")
                fallback = silero.m_get_data()
                if silero.m_is_ok() and fallback is not None:
                    return fallback
            return HeuristicVadRunner()
        except Exception:
            return HeuristicVadRunner()
        finally:
            pass
