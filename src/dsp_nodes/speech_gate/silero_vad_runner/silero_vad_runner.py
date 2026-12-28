"""Silero VAD v5 ONNX runner mirroring silero_vad/utils_vad.py OnnxWrapper (plan section 5)."""

import math

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import (
    InferenceConstants,
    ModelAssetCatalog,
    ModelAssetId,
    ModelAssetLocator,
    OnnxSessionHost,
)
from src.dsp_nodes.speech_gate.enums import VadBackendId
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants
from src.dsp_nodes.speech_gate.vad_model_runner import VadModelRunner


class SileroVadRunner(VadModelRunner):
    """x = [context64 | hop512] -> run(input, state[2,1,128], sr) -> p; state carried."""

    def __init__(self) -> None:
        """Pre-allocate input, state and context buffers; the model loads in m_load."""
        try:
            hop = SpeechGateConstants.SILERO_HOP_SAMPLES
            ctx = SpeechGateConstants.SILERO_CONTEXT_SAMPLES
            self.__m_host: OnnxSessionHost = OnnxSessionHost()
            self.__m_x: np.ndarray = np.zeros((1, ctx + hop), dtype=np.float32)
            self.__m_state: np.ndarray = np.zeros(
                SpeechGateConstants.SILERO_STATE_SHAPE, dtype=np.float32
            )
            self.__m_sr: np.ndarray = np.array(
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
            resolved = ModelAssetLocator().m_resolve(spec, model_path)
            path = resolved.m_get_data()
            if resolved.m_is_err() or not path:
                return ServiceResult.s_Err(resolved.m_get_message(), StatusCode.ERROR, False)
            loaded = self.__m_host.m_load_checked(
                path,
                lambda: set(self.__m_host.m_get_input_names())
                == set(SpeechGateConstants.SILERO_INPUT_NAMES),
                SpeechGateConstants.MSG_ONNX_IO,
            )
            if loaded.m_is_err():
                return loaded
            name_in, name_state, name_sr = SpeechGateConstants.SILERO_INPUT_NAMES
            self.__m_feeds = {name_in: self.__m_x, name_state: self.__m_state, name_sr: self.__m_sr}
            self.m_reset()
            return ServiceResult.s_Ok(True, InferenceConstants.MSG_MODEL_OK)
        except Exception as exc:
            return ServiceResult.s_Err(f"Silero load failed: {exc}", StatusCode.ERROR, False)
        finally:
            pass

    def m_get_backend_id(self) -> VadBackendId:
        """Return SILERO_ONNX."""
        try:
            return VadBackendId.SILERO_ONNX
        except Exception:
            return VadBackendId.SILERO_ONNX
        finally:
            pass

    def m_get_model_sample_rate(self) -> int:
        """Return 16000."""
        try:
            return SpeechGateConstants.MODEL_SAMPLE_RATE
        except Exception:
            return 0
        finally:
            pass

    def m_get_hop_samples(self) -> int:
        """Return 512."""
        try:
            return SpeechGateConstants.SILERO_HOP_SAMPLES
        except Exception:
            return 0
        finally:
            pass

    def m_get_hop_ms(self) -> float:
        """Return 32 ms."""
        try:
            return (
                SpeechGateConstants.MS_PER_S
                * SpeechGateConstants.SILERO_HOP_SAMPLES
                / SpeechGateConstants.MODEL_SAMPLE_RATE
            )
        except Exception:
            return 0.0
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

    def m_supports_singing(self) -> bool:
        """Silero has a single speech head (it tends to treat singing as speech)."""
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    def m_infer_into(self, hop: np.ndarray, out: np.ndarray) -> bool:
        """Run one 512-sample hop; raises on session failure (the worker records a fault)."""
        try:
            ctx = SpeechGateConstants.SILERO_CONTEXT_SAMPLES
            x = self.__m_x
            np.copyto(x[0, ctx:], hop[: SpeechGateConstants.SILERO_HOP_SAMPLES], casting="unsafe")
            result = self.__m_host.m_run(self.__m_feeds)
            p = float(np.asarray(result[0]).reshape(-1)[0])
            np.copyto(self.__m_state, np.asarray(result[1]), casting="unsafe")
            x[0, :ctx] = x[0, -ctx:]
            out[0] = min(1.0, max(0.0, p)) if math.isfinite(p) else math.nan
            out[1] = math.nan
            return True
        except Exception as exc:
            raise RuntimeError(f"Silero inference failed: {exc}") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Zero the recurrent state and the 64-sample context."""
        try:
            self.__m_x.fill(0.0)
            self.__m_state.fill(0.0)
            return True
        except Exception:
            return False
        finally:
            pass
