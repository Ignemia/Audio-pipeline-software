"""Silero VAD v5 ONNX runner mirroring silero_vad/utils_vad.py OnnxWrapper."""

import math
from typing import ClassVar

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import (
    InferenceConstants,
    ModelAssetCatalog,
    ModelAssetId,
    ModelAssetLocator,
    OnnxSessionHost,
)
from src.dsp_nodes.speech_gate.enums import VadBackendId, VadOutputColumn
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants
from src.dsp_nodes.speech_gate.vad_model_runner import VadModelRunner


class SileroVadRunner(VadModelRunner):
    """x = [context64 | hop512] -> run(input, state[2,1,128], sr) -> p; state carried."""

    BACKEND_ID: ClassVar[VadBackendId] = VadBackendId.SILERO_ONNX
    HOP_SAMPLES: ClassVar[int] = SpeechGateConstants.SILERO_HOP_SAMPLES
    # One speech head only; it tends to treat singing as speech.

    def __init__(self) -> None:
        """Pre-allocate input, state and context buffers; the model loads in m_load."""
        try:
            hop = SpeechGateConstants.SILERO_HOP_SAMPLES
            context_samples = SpeechGateConstants.SILERO_CONTEXT_SAMPLES
            self.__m_host: OnnxSessionHost = OnnxSessionHost()
            self.__m_model_input: np.ndarray = np.zeros(
                (1, context_samples + hop), dtype=np.float32
            )
            self.__m_state: np.ndarray = np.zeros(
                SpeechGateConstants.SILERO_STATE_SHAPE, dtype=np.float32
            )
            self.__m_sample_rate: np.ndarray = np.array(
                SpeechGateConstants.MODEL_SAMPLE_RATE, dtype=np.int64
            )
            self.__m_feeds: dict[str, np.ndarray] = {}
        except Exception as exc:
            raise RuntimeError("Failed to initialize SileroVadRunner") from exc
        finally:
            pass

    def m_load(self, model_path: str) -> ServiceResult[bool]:
        """Verify the pinned model, open the session and validate the I/O names."""
        try:
            spec = ModelAssetCatalog.s_Get(ModelAssetId.SILERO.value).m_get_data()
            if spec is None:
                return ServiceResult.s_Err(
                    SpeechGateConstants.MSG_MODEL_UNKNOWN, StatusCode.ERROR, False
                )
            chosen = ModelAssetLocator.s_InModelDir(model_path) if model_path else ""
            if model_path and not chosen:
                return ServiceResult.s_Err(
                    SpeechGateConstants.MSG_PATH_OUTSIDE, StatusCode.INVALID_PARAMETER, False
                )
            resolved = ModelAssetLocator().m_resolve(spec, chosen)
            path = resolved.m_get_data()
            if resolved.m_is_err() or not path:
                return resolved.m_as_error(False)
            loaded = self.__m_host.m_load_checked(
                path,
                lambda: set(self.__m_host.m_get_input_names())
                == set(SpeechGateConstants.SILERO_INPUT_NAMES),
                SpeechGateConstants.MSG_ONNX_IO,
            )
            if loaded.m_is_err():
                return loaded
            name_in, name_state, name_sr = SpeechGateConstants.SILERO_INPUT_NAMES
            self.__m_feeds = {
                name_in: self.__m_model_input,
                name_state: self.__m_state,
                name_sr: self.__m_sample_rate,
            }
            self.m_reset()
            return ServiceResult.s_Ok(True, InferenceConstants.MSG_MODEL_OK)
        except Exception as exc:
            failed = f"{SpeechGateConstants.MSG_SILERO_LOAD_FAILED}: {exc}"
            return ServiceResult.s_Err(failed, StatusCode.ERROR, False)
        finally:
            pass

    def m_is_ready(self) -> bool:
        """Return True once the verified model session is loaded."""
        try:
            return self.__m_host.m_is_loaded()
        except Exception:
            return False
        finally:
            pass

    def m_infer_into(self, hop: np.ndarray, out: np.ndarray) -> bool:
        """Run one 512-sample hop; raises on session failure (the worker records a fault)."""
        try:
            context_samples = SpeechGateConstants.SILERO_CONTEXT_SAMPLES
            model_input = self.__m_model_input
            new_samples = hop[: SpeechGateConstants.SILERO_HOP_SAMPLES]
            np.copyto(model_input[0, context_samples:], new_samples, casting="unsafe")
            result = self.__m_host.m_run(self.__m_feeds)
            probability = float(np.asarray(result[0]).reshape(-1)[0])
            state = np.asarray(result[1])
            if not math.isfinite(probability) or not np.isfinite(state).all():
                return self.m_reject_hop(out)
            np.copyto(self.__m_state, state, casting="unsafe")
            model_input[0, :context_samples] = model_input[0, -context_samples:]
            out[VadOutputColumn.SPEECH] = self.s_LimitProbability(probability)
            out[VadOutputColumn.SINGING] = math.nan
            return True
        except Exception as exc:
            raise RuntimeError(f"Silero inference failed: {exc}") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Zero the recurrent state and the 64-sample context."""
        try:
            self.__m_model_input.fill(0.0)
            self.__m_state.fill(0.0)
            return True
        except Exception:
            return False
        finally:
            pass
