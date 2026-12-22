"""FastEnhancer S or M: a small streaming network for graphics cards and NPUs."""

import math

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import InferenceConstants, InferenceDeviceInfo, OnnxSessionHost
from src.dsp_math import StftFrameProcessor, WindowFactory
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants as C
from src.dsp_nodes.denoise.denoise_engine import DenoiseEngine


class FastEnhancerEngine(DenoiseEngine):
    """The model steps by its own hop (512 or 320 samples), the worker by 480.

    Both sides meet in two short queues. The output queue starts with just enough silence that
    every call has 480 samples to give back, so the delay is fixed.
    """

    HOP: int = InferenceConstants.HOP_SAMPLES
    WINDOW: int = C.FASTENHANCER_WINDOW
    BINS: int = C.FASTENHANCER_WINDOW // 2 + 1
    SPEC_NAME: str = "spec_in"

    def __init__(
        self,
        model_path: str,
        model_hop: int,
        device: InferenceDeviceInfo,
        session_host: OnnxSessionHost | None = None,
    ) -> None:
        """session_host replaces onnxruntime in tests."""
        try:
            self.__m_path: str = model_path
            self.__m_device: InferenceDeviceInfo = device
            self.__m_host: OnnxSessionHost = session_host or OnnxSessionHost()
            self.__m_model_hop: int = model_hop
            self.__m_fill: int = model_hop - math.gcd(self.HOP, model_hop)
            self.__m_stft: StftFrameProcessor = StftFrameProcessor(self.WINDOW, self.WINDOW // 2)
            self.__m_stft.m_configure(
                self.WINDOW, model_hop, WindowFactory.s_HannPeriodic(self.WINDOW), True
            )
            self.__m_tensor: np.ndarray = np.zeros((1, self.BINS, 1, 2), np.float32)
            self.__m_memory: dict[str, np.ndarray] = {}
            self.__m_in: np.ndarray = np.zeros(self.HOP + model_hop, np.float32)
            self.__m_out: np.ndarray = np.zeros(2 * (self.HOP + model_hop), np.float32)
            self.__m_in_count: int = 0
            self.__m_out_count: int = 0
            self.__m_alive: bool = False
        except Exception as exc:
            raise RuntimeError("Failed to initialize FastEnhancerEngine") from exc
        finally:
            pass

    def m_start(self) -> ServiceResult[bool]:
        """Load the model and run it on silence until its speed has settled."""
        try:
            self.__m_alive = False
            loaded = self.__m_host.m_load(self.__m_path, self.__m_device)
            if loaded.m_is_err():
                return loaded
            shape = self.__m_host.m_get_input_shape(self.SPEC_NAME)
            if shape != self.__m_tensor.shape or len(self.__m_host.m_get_input_names()) < 2:
                self.m_close()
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

    def __m_step(self) -> bool:
        """Clean model_hop samples from the front of the input queue."""
        try:
            hop = self.__m_model_hop
            spectrum = self.__m_stft.m_analyze_block(self.__m_in[:hop])
            left = self.__m_in_count - hop
            self.__m_in[:left] = self.__m_in[hop : self.__m_in_count].copy()
            self.__m_in_count = left
            self.__m_tensor[0, :, 0, 0] = spectrum.real
            self.__m_tensor[0, :, 0, 1] = spectrum.imag
            results = self.__m_host.m_run({self.SPEC_NAME: self.__m_tensor, **self.__m_memory})
            if not all(np.isfinite(item).all() for item in results):
                return False
            for name, value in zip(self.__m_memory, results[1:], strict=True):
                self.__m_memory[name] = value
            cleaned = results[0][0, :, 0, 0] + 1j * results[0][0, :, 0, 1]
            end = self.__m_out_count + hop
            self.__m_stft.m_synthesize_block(cleaned, self.__m_out[self.__m_out_count : end])
            self.__m_out_count = end
            return True
        except Exception as exc:
            raise RuntimeError("FastEnhancer step failed") from exc
        finally:
            pass

    def m_process_hop(self, hop_in: np.ndarray, hop_out: np.ndarray) -> bool:
        """Clean 480 samples. A bad frame gives silence and a fresh state, never NaN."""
        try:
            if not self.__m_alive or not np.isfinite(hop_in).all():
                hop_out.fill(0.0)
                return False
            end = self.__m_in_count + self.HOP
            self.__m_in[self.__m_in_count : end] = hop_in
            self.__m_in_count = end
            while self.__m_in_count >= self.__m_model_hop:
                if not self.__m_step():
                    self.m_reset()
                    hop_out.fill(0.0)
                    return False
            hop_out[:] = self.__m_out[: self.HOP]
            left = self.__m_out_count - self.HOP
            self.__m_out[:left] = self.__m_out[self.HOP : self.__m_out_count].copy()
            self.__m_out_count = left
            return True
        except Exception:
            self.__m_alive = False  # driver reset or card removed: ask for a restart
            hop_out.fill(0.0)
            return False
        finally:
            pass

    def m_get_core_latency_samples(self) -> int:
        """Return the overlap of the transform plus the silence that bridges the two hops."""
        try:
            return self.WINDOW - self.__m_model_hop + self.__m_fill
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
        """Return True on a graphics card."""
        try:
            return self.__m_device.m_is_graphics()
        except Exception:
            return False
        finally:
            pass

    def m_reset(self) -> bool:
        """Start a fresh stream."""
        try:
            self.__m_memory = {
                name: np.zeros(self.__m_host.m_get_input_shape(name), np.float32)
                for name in self.__m_host.m_get_input_names()
                if name != self.SPEC_NAME
            }
            self.__m_in_count = 0
            self.__m_out.fill(0.0)
            self.__m_out_count = self.__m_fill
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
