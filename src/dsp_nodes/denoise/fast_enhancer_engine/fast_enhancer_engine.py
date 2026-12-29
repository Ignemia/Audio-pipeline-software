"""FastEnhancer S or M: a small streaming network for graphics cards and NPUs."""

import math
from collections.abc import Callable

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import (
    InferenceConstants,
    InferenceDevice,
    InferenceDeviceCatalog,
    InferenceDeviceInfo,
    OnnxSessionHost,
)
from src.dsp_math import MonoHopFramer, SpscRingBuffer, StftFrameProcessor, WindowFactory
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.denoise_engine import DenoiseEngine


class FastEnhancerEngine(DenoiseEngine):
    """The model steps by its own hop (512 or 320 samples), the worker by 480.

    Both sides meet in two short queues. The output queue starts with just enough silence that
    every call has 480 samples to give back, so the delay is fixed.
    """

    HOP: int = InferenceConstants.HOP_SAMPLES
    WINDOW: int = DenoiseConstants.FASTENHANCER_WINDOW
    BINS: int = DenoiseConstants.FASTENHANCER_WINDOW // 2 + 1
    SPEC_NAME: str = "spec_in"

    def __init__(
        self,
        model_path: str,
        model_hop: int,
        device: InferenceDeviceInfo,
        session_host: OnnxSessionHost | None = None,
        find_device: Callable[[str], InferenceDeviceInfo | None] | None = None,
    ) -> None:
        """session_host replaces onnxruntime in tests, find_device the look at this computer."""
        try:
            self.__m_find_device: Callable[[str], InferenceDeviceInfo | None] = (
                find_device or InferenceDeviceCatalog().m_find
            )
            self.__m_was_loaded: bool = False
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
            self.__m_input: MonoHopFramer = MonoHopFramer(model_hop)
            self.__m_output: SpscRingBuffer = SpscRingBuffer(2 * (self.HOP + model_hop))
            self.__m_dirty: np.ndarray = np.zeros(model_hop, np.float32)
            self.__m_clean: np.ndarray = np.zeros(model_hop, np.float32)
            self.__m_alive: bool = False
        except Exception as exc:
            raise RuntimeError("Failed to initialize FastEnhancerEngine") from exc
        finally:
            pass

    def __m_has_expected_inputs(self) -> bool:
        """One spectrum of the right shape and at least one memory tensor."""
        try:
            shape = self.__m_host.m_get_input_shape(self.SPEC_NAME)
            return shape == self.__m_tensor.shape and len(self.__m_host.m_get_input_names()) > 1
        except Exception:
            return False
        finally:
            pass

    def __m_find_again(self) -> bool:
        """A restart follows a driver reset or a removed card: DirectML's numbers may have
        moved, so take the card's number of today. False when the card is gone.
        """
        try:
            if not self.__m_was_loaded or self.__m_device.m_kind != InferenceDevice.DIRECTML:
                return True
            found = self.__m_find_device(self.__m_device.m_key)
            if found is None:
                return False
            self.__m_device = found
            return True
        except Exception:
            return False
        finally:
            pass

    def m_start(self) -> ServiceResult[bool]:
        """Load the model and run it on silence until its speed has settled."""
        try:
            self.__m_alive = False
            if not self.__m_find_again():
                return ServiceResult.s_Err(
                    DenoiseConstants.MSG_DEVICE_GONE, StatusCode.ERROR, False
                )
            loaded = self.__m_host.m_load_checked(
                self.__m_path,
                self.__m_has_expected_inputs,
                DenoiseConstants.MSG_WRONG_MODEL,
                self.__m_device,
            )
            if loaded.m_is_err():
                return loaded
            self.__m_was_loaded = True
            self.__m_alive = True
            return self.m_warm_up()
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def __m_step(self) -> bool:
        """Clean the block that was taken from the input queue."""
        try:
            spectrum = self.__m_stft.m_analyze_block(self.__m_dirty)
            self.__m_tensor[0, :, 0, 0] = spectrum.real
            self.__m_tensor[0, :, 0, 1] = spectrum.imag
            results = self.__m_host.m_run({self.SPEC_NAME: self.__m_tensor, **self.__m_memory})
            if not all(np.isfinite(item).all() for item in results):
                return False
            for name, value in zip(self.__m_memory, results[1:], strict=True):
                self.__m_memory[name] = value
            cleaned = results[0][0, :, 0, 0] + 1j * results[0][0, :, 0, 1]
            self.__m_stft.m_synthesize_block(cleaned, self.__m_clean)
            return self.__m_output.m_write(self.__m_clean) == self.__m_model_hop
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
            self.__m_input.m_push(hop_in, self.HOP)
            while self.__m_input.m_pop_hop(self.__m_dirty):
                if not self.__m_step():
                    self.m_reset()
                    hop_out.fill(0.0)
                    return False
            return self.__m_output.m_read_into(hop_out) == self.HOP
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

    def m_reset(self) -> bool:
        """Start a fresh stream."""
        try:
            self.__m_memory = {
                name: np.zeros(self.__m_host.m_get_input_shape(name), np.float32)
                for name in self.__m_host.m_get_input_names()
                if name != self.SPEC_NAME
            }
            self.__m_input.m_reset()
            self.__m_output.m_reset()
            self.__m_output.m_write(np.zeros(self.__m_fill, np.float32))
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
