"""Contract of one denoise model on one device."""

from abc import ABC, abstractmethod

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import GpuSchedulingPriority, InferenceConstants
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants


class DenoiseEngine(ABC):
    """48 kHz mono, 480 samples per call.

    The loader's thread starts, times, resets and closes it; live audio comes from the worker.
    """

    @abstractmethod
    def m_start(self) -> ServiceResult[bool]:
        """Load and warm up."""

    @abstractmethod
    def m_process_hop(self, hop_in: np.ndarray, hop_out: np.ndarray) -> bool:
        """Fill hop_out; False means late or faulted."""

    @abstractmethod
    def m_get_core_latency_samples(self) -> int:
        """Samples between the input and output streams."""

    @abstractmethod
    def m_is_alive(self) -> bool:
        """False once the engine has died and needs a restart."""

    def m_has_forgotten_stream(self) -> bool:
        """True when the last hop made the engine start afresh by itself.

        Its next hops hold no voice until its delay has passed.
        """
        try:
            return False
        except Exception:
            return False
        finally:
            pass

    def m_run_silence(self) -> bool:
        """Run the warm-up hops, so that the speed has settled; False when one fails."""
        try:
            silence = np.zeros(InferenceConstants.HOP_SAMPLES, np.float32)
            ignored = np.zeros(InferenceConstants.HOP_SAMPLES, np.float32)
            return all(
                self.m_process_hop(silence, ignored) for _ in range(DenoiseConstants.WARMUP_HOPS)
            )
        except Exception:
            return False
        finally:
            pass

    def m_warm_up(self) -> ServiceResult[bool]:
        """Run a freshly loaded model on silence; it is closed again when that fails."""
        try:
            if not (self.m_reset() and self.m_run_silence() and self.m_reset()):
                self.m_close()
                return ServiceResult.s_Err(
                    DenoiseConstants.MSG_WARMUP_FAILED, StatusCode.ERROR, False
                )
            return ServiceResult.s_Ok(True, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass

    def m_get_process_handle(self) -> ServiceResult[int]:
        """Return the process doing the GPU work: the app itself, or an engine's own process."""
        try:
            return ServiceResult.s_Ok(GpuSchedulingPriority.THIS_PROCESS, "")
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    @abstractmethod
    def m_reset(self) -> bool:
        """Fresh recurrent state."""

    @abstractmethod
    def m_close(self) -> bool:
        """Release the session or process."""
