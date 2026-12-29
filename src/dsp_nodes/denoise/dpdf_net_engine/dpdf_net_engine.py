"""DPDFNet-8 or DPDFNet-2 on the processor: one ONNX call and one state tensor per 10 ms hop."""

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import InferenceConstants, OnnxSessionHost
from src.dsp_math import StftFrameProcessor, WindowFactory
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.onnx_hop_engine import OnnxHopEngine


class DpdfNetEngine(OnnxHopEngine):
    """The model file carries its own initial state in its metadata."""

    HOP: int = InferenceConstants.HOP_SAMPLES
    WINDOW: int = 2 * InferenceConstants.HOP_SAMPLES
    BINS: int = InferenceConstants.HOP_SAMPLES + 1
    STATE_KEYS: tuple[str, ...] = ("state_size", "erb_norm_init", "spec_norm_init")

    def __init__(
        self,
        model_path: str,
        session_host: OnnxSessionHost | None = None,
    ) -> None:
        """session_host replaces onnxruntime in tests."""
        try:
            super().__init__(session_host, (1, 1, self.BINS, 2))
            self.__m_path: str = model_path
            self.__m_stft: StftFrameProcessor = StftFrameProcessor(self.WINDOW, self.HOP)
            self.__m_stft.m_configure(
                self.WINDOW, self.HOP, WindowFactory.s_VorbisPower(self.WINDOW)
            )
            self.__m_first_state: np.ndarray = np.zeros(0, np.float32)
            self.__m_state: np.ndarray = np.zeros(0, np.float32)
            self.__m_spec_name: str = ""
            self.__m_state_name: str = ""
        except Exception as exc:
            raise RuntimeError("Failed to initialize DpdfNetEngine") from exc
        finally:
            pass

    def __m_is_dpdfnet(self) -> bool:
        """Return True for two inputs and the metadata of the start state."""
        try:
            meta = self.m_host.m_get_metadata()
            has_inputs = len(self.m_host.m_get_input_names()) > 1
            return has_inputs and all(key in meta for key in self.STATE_KEYS)
        except Exception:
            return False
        finally:
            pass

    def __m_load_first_state(self) -> ServiceResult[bool]:
        """Build the starting state from the metadata and note the tensor names."""
        try:
            names = self.m_host.m_get_input_names()
            meta = self.m_host.m_get_metadata()
            state = np.zeros(int(meta["state_size"]), np.float32)
            erb = np.array(
                [float(value_text) for value_text in meta["erb_norm_init"].split(",")], np.float32
            )
            spec = np.array(
                [float(value_text) for value_text in meta["spec_norm_init"].split(",")], np.float32
            )
            state[: erb.size] = erb
            state[erb.size : erb.size + spec.size] = spec
            self.__m_spec_name, self.__m_state_name, *_ = names
            self.__m_first_state = state
            return ServiceResult.s_Ok(True, "")
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{DenoiseConstants.MSG_BAD_START_STATE}: {exc}", StatusCode.ERROR, False
            )
        finally:
            pass

    def m_load_model(self) -> ServiceResult[bool]:
        """Load the session and the starting state."""
        try:
            loaded = self.m_host.m_load_checked(
                self.__m_path, self.__m_is_dpdfnet, DenoiseConstants.MSG_WRONG_MODEL
            )
            if loaded.m_is_err():
                return loaded
            built = self.__m_load_first_state()
            if built.m_is_err():
                self.m_host.m_unload()
            return built
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_clean_hop(self, hop_in: np.ndarray, hop_out: np.ndarray) -> bool:
        """Run the model once; False when it gives NaN."""
        try:
            self.m_put_spectrum(self.__m_stft.m_analyze_block(hop_in))
            cleaned, state = self.m_host.m_run(
                {self.__m_spec_name: self.m_tensor, self.__m_state_name: self.__m_state}
            )
            if not np.isfinite(cleaned).all() or not np.isfinite(state).all():
                return False
            self.__m_state = state
            self.__m_stft.m_synthesize_block(self.s_JoinSpectrum(cleaned), hop_out)
            return True
        except Exception as exc:
            raise RuntimeError("DPDFNet step failed") from exc
        finally:
            pass

    def m_get_core_latency_samples(self) -> int:
        """Return the overlap hop plus the model's look-ahead."""
        try:
            return DenoiseConstants.DPDFNET_CORE_LATENCY_SAMPLES
        except Exception:
            return 0
        finally:
            pass

    def m_reset(self) -> bool:
        """Start a fresh stream."""
        try:
            self.__m_state = self.__m_first_state.copy()
            return self.__m_stft.m_reset()
        except Exception:
            return False
        finally:
            pass
