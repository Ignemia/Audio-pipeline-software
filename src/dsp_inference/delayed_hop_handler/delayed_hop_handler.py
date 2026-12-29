"""Common part of the Inworld handlers: a model that returns samples only when they are final."""

import time
from abc import abstractmethod

import numpy as np

from src.dsp_core import ServiceResult, StatusCode, TimeUnitConstants
from src.dsp_inference.i_hop_handler import IHopHandler
from src.dsp_inference.inference_constants import InferenceConstants


class DelayedHopHandler(IHopHandler):
    """One 20 ms block in, one block out, a fixed number of samples later.

    Final samples queue behind a fixed run of zeros that is long enough for every call to have a
    full block to give back.
    """

    RESET_BLOCKS: int = 0

    def __init__(self) -> None:
        """The delay is unknown until m_measure."""
        try:
            self.__m_queue: np.ndarray = np.zeros(0, np.float32)
            self.__m_delay: int = 0
        except Exception as exc:
            raise RuntimeError("Failed to initialize DelayedHopHandler") from exc
        finally:
            pass

    @abstractmethod
    def m_open_stream(self) -> bool:
        """Open a fresh stream of the loaded model."""

    @abstractmethod
    def m_push(self, block: np.ndarray) -> np.ndarray:
        """Feed one block and return the samples that became final."""

    @abstractmethod
    def m_warm_up(self) -> ServiceResult[bool]:
        """Load the model, measure the delay and leave a fresh stream."""

    def m_get_delay_samples(self) -> int:
        """Return the fixed stream delay measured at warm-up."""
        try:
            return self.__m_delay
        except Exception:
            return 0
        finally:
            pass

    def m_measure(self, blocks: int) -> ServiceResult[list[float]]:
        """Warm up on noise, learn the delay, and leave a fresh stream; data is ms per block."""
        try:
            if not self.m_open_stream():
                return ServiceResult.s_Err(
                    InferenceConstants.MSG_INWORLD_START_FAILED, StatusCode.ERROR
                )
            noise = np.random.default_rng(InferenceConstants.INWORLD_WARMUP_NOISE_SEED)
            produced = 0
            shortfall = 0
            times: list[float] = []
            for index in range(blocks):
                block = (
                    noise.standard_normal(InferenceConstants.INWORLD_BLOCK_SAMPLES)
                    * InferenceConstants.INWORLD_WARMUP_NOISE_LEVEL
                ).astype(np.float32)
                began = time.perf_counter()
                out = self.m_push(block)
                times.append((time.perf_counter() - began) * TimeUnitConstants.MS_PER_SEC)
                if not np.isfinite(out).all():
                    return ServiceResult.s_Err(
                        InferenceConstants.MSG_INWORLD_NOT_FINITE, StatusCode.ERROR
                    )
                produced += out.size
                shortfall = max(
                    shortfall, (index + 1) * InferenceConstants.INWORLD_BLOCK_SAMPLES - produced
                )
            self.__m_delay = shortfall
            if not self.m_reset():
                return ServiceResult.s_Err(
                    InferenceConstants.MSG_INWORLD_START_FAILED, StatusCode.ERROR
                )
            return ServiceResult.s_Ok(times, InferenceConstants.MSG_INWORLD_READY)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{InferenceConstants.MSG_INWORLD_START_FAILED}: {exc}", StatusCode.ERROR
            )
        finally:
            pass

    def m_reset(self) -> bool:
        """Start a fresh stream and get its slow first blocks over with, on silence."""
        try:
            if not self.m_open_stream():
                return False
            self.__m_queue = np.zeros(self.__m_delay, np.float32)
            silence = np.zeros(InferenceConstants.INWORLD_BLOCK_SAMPLES, np.float32)
            ignored = np.zeros(InferenceConstants.INWORLD_BLOCK_SAMPLES, np.float32)
            return all(self.m_handle(silence, ignored) for _ in range(self.RESET_BLOCKS))
        except Exception:
            return False
        finally:
            pass

    def m_handle(self, hop_in: np.ndarray, hop_out: np.ndarray) -> bool:
        """Return the block that left the delay queue."""
        try:
            out = self.m_push(hop_in)
            if not np.isfinite(out).all():
                return False
            self.__m_queue = np.concatenate((self.__m_queue, out))
            if self.__m_queue.size < InferenceConstants.INWORLD_BLOCK_SAMPLES:
                return False
            hop_out[:] = self.__m_queue[: InferenceConstants.INWORLD_BLOCK_SAMPLES]
            self.__m_queue = self.__m_queue[InferenceConstants.INWORLD_BLOCK_SAMPLES :]
            return True
        except Exception:
            return False
        finally:
            pass
