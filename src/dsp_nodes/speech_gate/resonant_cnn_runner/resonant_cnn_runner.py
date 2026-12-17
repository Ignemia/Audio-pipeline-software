"""ResonantVAD-CNN ONNX runner: log-mel -> CMVN -> stateful causal CNN, two probability heads."""

import math
from pathlib import Path

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_math import MelFilterbank
from src.dsp_nodes.speech_gate.enums import VadBackendId
from src.dsp_nodes.speech_gate.model_asset_locator import ModelAssetLocator
from src.dsp_nodes.speech_gate.onnx_session_host import OnnxSessionHost
from src.dsp_nodes.speech_gate.resonant_cnn_constants import ResonantCnnConstants as R
from src.dsp_nodes.speech_gate.speech_gate_constants import SpeechGateConstants as C
from src.dsp_nodes.speech_gate.streaming_cmvn import StreamingCmvn
from src.dsp_nodes.speech_gate.vad_model_runner import VadModelRunner


class ResonantCnnRunner(VadModelRunner):
    """One 20 ms hop in (window 32 ms = 192 overlap + 320 new samples), P(speech), P(singing) out.

    ONNX contract (shared with tools/vad_training OnnxExporter): inputs features[1, 64] and
    state_in[1, S], outputs probs[1, 2] and state_out[1, S]; S is read from the model.
    """

    def __init__(self, host: OnnxSessionHost | None = None) -> None:
        """Pre-allocate the frame ring, feature vectors and the (injectable) session host."""
        try:
            self.__m_host: OnnxSessionHost = host if host is not None else OnnxSessionHost()
            self.__m_mel: MelFilterbank = MelFilterbank()
            self.__m_cmvn: StreamingCmvn = StreamingCmvn(R.N_MELS)
            self.__m_frame: np.ndarray = np.zeros(R.FRAME_SAMPLES, dtype=np.float32)
            self.__m_mel_vec: np.ndarray = np.zeros(R.N_MELS, dtype=np.float32)
            self.__m_features: np.ndarray = np.zeros((1, R.N_MELS), dtype=np.float32)
            self.__m_state: np.ndarray = np.zeros((1, 1), dtype=np.float32)
            self.__m_feeds: dict[str, np.ndarray] = {}
            self.__m_probs_index: int = 0
            self.__m_state_index: int = 1
        except Exception as exc:
            raise RuntimeError("Failed to initialize ResonantCnnRunner") from exc
        finally:
            pass

    @staticmethod
    def s_DefaultModelPath() -> str:
        """Return <repo>/assets/models/resonant_vad_cnn.onnx next to the Silero default."""
        try:
            return str(Path(ModelAssetLocator.s_DefaultModelPath()).parent / R.MODEL_FILE_NAME)
        except Exception:
            return R.MODEL_FILE_NAME
        finally:
            pass

    def m_load(self, model_path: str) -> ServiceResult[bool]:
        """Open the model ('' = default path), validate the streaming contract, size the state."""
        try:
            path = model_path.strip() if model_path else ""
            if not path or Path(path).name == C.SILERO_FILE_NAME:
                path = ResonantCnnRunner.s_DefaultModelPath()
            if not self.__m_host.m_is_loaded():
                if not Path(path).is_file():
                    missing = f"{R.MSG_MODEL_MISSING}: {path}"
                    return ServiceResult.s_Err(missing, StatusCode.ERROR, False)
                loaded = self.__m_host.m_load(path)
                if loaded.m_is_err():
                    return loaded
            if set(self.__m_host.m_get_input_names()) != {R.INPUT_FEATURES, R.INPUT_STATE}:
                self.__m_host.m_unload()
                return ServiceResult.s_Err(R.MSG_ONNX_IO, StatusCode.ERROR, False)
            outputs = self.__m_host.m_get_output_names()
            if set(outputs) != {R.OUTPUT_PROBS, R.OUTPUT_STATE}:
                self.__m_host.m_unload()
                return ServiceResult.s_Err(R.MSG_ONNX_IO, StatusCode.ERROR, False)
            self.__m_probs_index = outputs.index(R.OUTPUT_PROBS)
            self.__m_state_index = outputs.index(R.OUTPUT_STATE)
            shape = self.__m_host.m_get_input_shape(R.INPUT_STATE)
            if len(shape) != 2 or shape[1] <= 0:
                self.__m_host.m_unload()
                return ServiceResult.s_Err(R.MSG_ONNX_IO, StatusCode.ERROR, False)
            self.__m_state = np.zeros((1, shape[1]), dtype=np.float32)
            self.__m_feeds = {R.INPUT_FEATURES: self.__m_features, R.INPUT_STATE: self.__m_state}
            self.m_reset()
            return ServiceResult.s_Ok(True, R.MSG_MODEL_OK)
        except Exception as exc:
            failed = f"ResonantVAD-CNN load failed: {exc}"
            return ServiceResult.s_Err(failed, StatusCode.ERROR, False)
        finally:
            pass

    def m_get_backend_id(self) -> VadBackendId:
        """Return RESONANT_CNN."""
        try:
            return VadBackendId.RESONANT_CNN
        except Exception:
            return VadBackendId.RESONANT_CNN
        finally:
            pass

    def m_get_model_sample_rate(self) -> int:
        """Return 16000."""
        try:
            return R.SAMPLE_RATE
        except Exception:
            return 0
        finally:
            pass

    def m_get_hop_samples(self) -> int:
        """Return 320 (20 ms)."""
        try:
            return R.HOP_SAMPLES
        except Exception:
            return 0
        finally:
            pass

    def m_get_hop_ms(self) -> float:
        """Return 20 ms."""
        try:
            return C.MS_PER_S * R.HOP_SAMPLES / R.SAMPLE_RATE
        except Exception:
            return 0.0
        finally:
            pass

    def m_is_ready(self) -> bool:
        """Return True once a session satisfying the streaming contract is loaded."""
        try:
            return self.__m_host.m_is_loaded() and bool(self.__m_feeds)
        except Exception:
            return False
        finally:
            pass

    def m_supports_singing(self) -> bool:
        """Both heads are real: out[1] is P(singing)."""
        try:
            return True
        except Exception:
            return True
        finally:
            pass

    def m_infer_into(self, hop: np.ndarray, out: np.ndarray) -> bool:
        """Advance the 512-sample window by one hop and run the causal CNN once."""
        try:
            keep = R.FRAME_SAMPLES - R.HOP_SAMPLES
            frame = self.__m_frame
            frame[:keep] = frame[R.HOP_SAMPLES :]
            np.copyto(frame[keep:], hop[: R.HOP_SAMPLES], casting="unsafe")
            self.__m_mel.m_process_into(frame, self.__m_mel_vec)
            self.__m_cmvn.m_normalize_into(self.__m_mel_vec, self.__m_features[0])
            result = self.__m_host.m_run(self.__m_feeds)
            probs = np.asarray(result[self.__m_probs_index]).reshape(-1)
            state = np.asarray(result[self.__m_state_index]).reshape(self.__m_state.shape)
            np.copyto(self.__m_state, state)
            speech = float(probs[R.PROB_SPEECH_INDEX])
            singing = float(probs[R.PROB_SINGING_INDEX])
            out[0] = min(1.0, max(0.0, speech)) if math.isfinite(speech) else math.nan
            out[1] = min(1.0, max(0.0, singing)) if math.isfinite(singing) else math.nan
            return True
        except Exception as exc:
            raise RuntimeError(f"ResonantVAD-CNN inference failed: {exc}") from exc
        finally:
            pass

    def m_reset(self) -> bool:
        """Clear the window, the CMVN statistics and the recurrent state."""
        try:
            self.__m_frame.fill(0.0)
            self.__m_features.fill(0.0)
            self.__m_state.fill(0.0)
            self.__m_cmvn.m_reset()
            return True
        except Exception:
            return False
        finally:
            pass
