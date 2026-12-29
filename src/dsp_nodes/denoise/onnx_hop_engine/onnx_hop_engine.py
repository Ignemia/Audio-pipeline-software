"""Common part of the engines that run a spectrum model in an ONNX session of this process."""

from abc import abstractmethod

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import OnnxSessionHost
from src.dsp_nodes.denoise.denoise_engine import DenoiseEngine


class OnnxHopEngine(DenoiseEngine):
    """Start, stop and what happens to a bad hop.

    A bad frame gives silence and a fresh state, never NaN. When the session itself fails (driver
    reset, card removed) the engine is dead and asks for a restart.
    """

    def __init__(
        self, session_host: OnnxSessionHost | None, spectrum_shape: tuple[int, ...]
    ) -> None:
        """spectrum_shape is the model's input: one (real, imaginary) pair per bin."""
        try:
            self.m_host: OnnxSessionHost = session_host or OnnxSessionHost()
            self.m_tensor: np.ndarray = np.zeros(spectrum_shape, np.float32)
            self.__m_pairs: np.ndarray = self.m_tensor.reshape(-1, 2)  # the same memory
            self.__m_alive: bool = False
            self.__m_forgotten: bool = False
        except Exception as exc:
            raise RuntimeError("Failed to initialize OnnxHopEngine") from exc
        finally:
            pass

    @abstractmethod
    def m_load_model(self) -> ServiceResult[bool]:
        """Load the session and what the model needs to start; nothing stays loaded on an error."""

    @abstractmethod
    def m_clean_hop(self, hop_in: np.ndarray, hop_out: np.ndarray) -> bool:
        """Clean one hop; False for a bad frame, an exception for a dead session."""

    def m_put_spectrum(self, spectrum: np.ndarray) -> bool:
        """Write a complex spectrum into the model's input tensor."""
        try:
            self.__m_pairs[:, 0] = spectrum.real
            self.__m_pairs[:, 1] = spectrum.imag
            return True
        except Exception as exc:
            raise RuntimeError("The spectrum does not fit the model") from exc
        finally:
            pass

    @staticmethod
    def s_JoinSpectrum(cleaned: np.ndarray) -> np.ndarray:
        """Return the model's output tensor as a complex spectrum."""
        try:
            pairs = cleaned.reshape(-1, 2)
            return pairs[:, 0] + 1j * pairs[:, 1]
        except Exception as exc:
            raise RuntimeError("The model returned no spectrum") from exc
        finally:
            pass

    def m_start(self) -> ServiceResult[bool]:
        """Load the model and run it on silence until its speed has settled."""
        try:
            self.__m_alive = False
            loaded = self.m_load_model()
            if loaded.m_is_err():
                return loaded
            self.__m_alive = True
            return self.m_warm_up()
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_process_hop(self, hop_in: np.ndarray, hop_out: np.ndarray) -> bool:
        """Clean one hop; silence and False when it cannot be used."""
        try:
            self.__m_forgotten = False
            if self.__m_alive and np.isfinite(hop_in).all():
                if self.m_clean_hop(hop_in, hop_out):
                    return True
                self.__m_forgotten = True
                self.m_reset()
            hop_out.fill(0.0)
            return False
        except Exception:
            self.__m_alive = False
            hop_out.fill(0.0)
            return False
        finally:
            pass

    def m_has_forgotten_stream(self) -> bool:
        """Return True when the last hop was a bad frame and the state is fresh."""
        try:
            return self.__m_forgotten
        except Exception:
            return False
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

    def m_close(self) -> bool:
        """Drop the session."""
        try:
            self.__m_alive = False
            return self.m_host.m_unload()
        except Exception:
            return False
        finally:
            pass
