"""Builds VadModelRunner backends; errors leave the caller's current runner in place (G6)."""

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.speech_gate.enums import VadBackendId
from src.dsp_nodes.speech_gate.heuristic_vad_runner import HeuristicVadRunner
from src.dsp_nodes.speech_gate.silero_vad_runner import SileroVadRunner
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants as C
from src.dsp_nodes.speech_gate.vad_model_runner import VadModelRunner


class VadRunnerFactory:
    """Backend id + model path -> ready runner."""

    @staticmethod
    def s_Create(backend: VadBackendId | None, model_path: str) -> ServiceResult[VadModelRunner]:
        """Return a ready runner, or an error (unknown backend, missing model, no ORT)."""
        try:
            if backend == VadBackendId.HEURISTIC:
                return ServiceResult.s_Ok(HeuristicVadRunner(), C.MSG_RUNNER_OK)
            if backend == VadBackendId.SILERO_ONNX:
                runner = SileroVadRunner()
                loaded = runner.m_load(model_path)
                if loaded.m_is_err():
                    return ServiceResult.s_Err(loaded.m_get_message(), loaded.m_get_code())
                return ServiceResult.s_Ok(runner, C.MSG_RUNNER_OK)
            return ServiceResult.s_Err(
                f"{C.MSG_BACKEND_UNKNOWN}: {backend}", StatusCode.INVALID_PARAMETER
            )
        except Exception as exc:
            return ServiceResult.s_Err(f"VAD runner creation failed: {exc}", StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def s_CreateWithFallback(backend: VadBackendId | None, model_path: str) -> VadModelRunner:
        """Return the requested runner, or the always-available heuristic one."""
        try:
            res = VadRunnerFactory.s_Create(backend, model_path)
            runner = res.m_get_data()
            if res.m_is_ok() and runner is not None:
                return runner
            return HeuristicVadRunner()
        except Exception:
            return HeuristicVadRunner()
        finally:
            pass
