"""DPDFNet-8 or DPDFNet-2: Vorbis STFT, one ONNX call and one state tensor per 10 ms hop."""

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import InferenceConstants, InferenceDevice, OnnxSessionHost
from src.dsp_math import StftFrameProcessor, WindowFactory
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants as C
from src.dsp_nodes.denoise.denoise_engine import DenoiseEngine


class DpdfNetEngine(DenoiseEngine):
    """The model file carries its own initial state in its metadata."""

    HOP: int = InferenceConstants.HOP_SAMPLES
    WINDOW: int = 2 * InferenceConstants.HOP_SAMPLES
    BINS: int = InferenceConstants.HOP_SAMPLES + 1

    def __init__(
        self,
        model_path: str,
        device: InferenceDevice,
        adapter_index: int = 0,
        session_host: OnnxSessionHost | None = None,
        headroom_samples: int = 0,
    ) -> None:
        """session_host replaces onnxruntime in tests."""
        try:
            self.__m_path: str = model_path
            self.__m_device: InferenceDevice = device
            self.__m_adapter: int = adapter_index
            self.__m_host: OnnxSessionHost = session_host or OnnxSessionHost()
            self.__m_stft: StftFrameProcessor = StftFrameProcessor(self.WINDOW, self.HOP)
            self.__m_stft.m_configure(
                self.WINDOW, self.HOP, WindowFactory.s_VorbisPower(self.WINDOW)
            )
            self.__m_tensor: np.ndarray = np.zeros((1, 1, self.BINS, 2), np.float32)
            self.__m_first_state: np.ndarray = np.zeros(0, np.float32)
            self.__m_state: np.ndarray = np.zeros(0, np.float32)
            self.__m_spec_name: str = ""
            self.__m_state_name: str = ""
            self.__m_alive: bool = False
            self.__m_headroom: int = headroom_samples
        except Exception as exc:
            raise RuntimeError("Failed to initialize DpdfNetEngine") from exc
        finally:
            pass

    def __m_load_first_state(self) -> bool:
        """Build the starting state from the metadata; False when the file is not DPDFNet."""
        try:
            names = self.__m_host.m_get_input_names()
            meta = self.__m_host.m_get_metadata()
            state = np.zeros(int(meta["state_size"]), np.float32)
            erb = np.array([float(x) for x in meta["erb_norm_init"].split(",")], np.float32)
            spec = np.array([float(x) for x in meta["spec_norm_init"].split(",")], np.float32)
            state[: erb.size] = erb
            state[erb.size : erb.size + spec.size] = spec
            self.__m_spec_name, self.__m_state_name = names[0], names[1]
            self.__m_first_state = state
            return True
        except Exception:
            return False
        finally:
            pass

    def m_start(self) -> ServiceResult[bool]:
        """Load the model and run it on silence until its speed has settled."""
        try:
            self.__m_alive = False
            loaded = self.__m_host.m_load(self.__m_path, self.__m_device, self.__m_adapter)
            if loaded.m_is_err():
                return loaded
            if not self.__m_load_first_state():
                return ServiceResult.s_Err(C.MSG_WRONG_MODEL, StatusCode.ERROR, False)
            self.__m_alive = True
            self.m_reset()
            silence = np.zeros(self.HOP, np.float32)
            ignored = np.zeros(self.HOP, np.float32)
            for _ in range(C.WARMUP_HOPS):
                if not self.m_process_hop(silence, ignored):
                    self.m_close()
                    return ServiceResult.s_Err(C.MSG_WARMUP_FAILED, StatusCode.ERROR, False)
            self.m_reset()
            return ServiceResult.s_Ok(True, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_process_hop(self, hop_in: np.ndarray, hop_out: np.ndarray) -> bool:
        """Clean one hop. A bad frame gives silence and a fresh state, never NaN."""
        try:
            if not self.__m_alive or not np.isfinite(hop_in).all():
                hop_out.fill(0.0)
                return False
            spectrum = self.__m_stft.m_analyze_block(hop_in)
            self.__m_tensor[0, 0, :, 0] = spectrum.real
            self.__m_tensor[0, 0, :, 1] = spectrum.imag
            cleaned, state = self.__m_host.m_run(
                {self.__m_spec_name: self.__m_tensor, self.__m_state_name: self.__m_state}
            )
            if not np.isfinite(cleaned).all() or not np.isfinite(state).all():
                self.m_reset()
                hop_out.fill(0.0)
                return False
            self.__m_state = state
            self.__m_stft.m_synthesize_block(
                cleaned[0, 0, :, 0] + 1j * cleaned[0, 0, :, 1], hop_out
            )
            return True
        except Exception:
            return self.__m_fail(hop_out)
        finally:
            pass

    def __m_fail(self, hop_out: np.ndarray) -> bool:
        """The session raised (driver reset, card removed): ask for a restart."""
        try:
            self.__m_alive = False
            hop_out.fill(0.0)
            return False
        except Exception:
            return False
        finally:
            pass

    def m_get_headroom_samples(self) -> int:
        """Return the extra delay asked for by the factory."""
        try:
            return self.__m_headroom
        except Exception:
            return 0
        finally:
            pass

    def m_get_core_latency_samples(self) -> int:
        """Return the overlap hop plus the model's look-ahead."""
        try:
            return C.DPDFNET_CORE_LATENCY_SAMPLES
        except Exception:
            return 0
        finally:
            pass

    def m_is_alive(self) -> bool:
        """Return True while the session works."""
        try:
            return self.__m_alive
        except Exception:
            return False
        finally:
            pass

    def m_uses_gpu(self) -> bool:
        """Return True on DirectML."""
        try:
            return self.__m_device == InferenceDevice.DIRECTML
        except Exception:
            return False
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

    def m_close(self) -> bool:
        """Drop the session."""
        try:
            self.__m_alive = False
            return self.__m_host.m_unload()
        except Exception:
            return False
        finally:
            pass
