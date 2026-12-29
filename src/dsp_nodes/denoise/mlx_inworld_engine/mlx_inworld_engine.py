"""Inworld on a Mac: the MLX model on one thread of its own, one 20 ms block at a time."""

from concurrent.futures import Future, ThreadPoolExecutor

import numpy as np

from src.dsp_core import ServiceResult, StatusCode, TimeUnitConstants
from src.dsp_inference import DelayedHopHandler, InferenceConstants, MlxHopHandler
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.paired_hop_engine import PairedHopEngine


class MlxInworldEngine(PairedHopEngine):
    """Runs the model on a thread that never blocks the worker. Not tried on a Mac yet."""

    def __init__(
        self,
        handler: DelayedHopHandler | None = None,
        block_timeout_ms: float = InferenceConstants.INWORLD_BLOCK_TIMEOUT_MS,
    ) -> None:
        """handler replaces the real model in tests."""
        try:
            super().__init__()
            self.__m_handler: DelayedHopHandler = handler or MlxHopHandler()
            self.__m_timeout_s: float = block_timeout_ms / TimeUnitConstants.MS_PER_SEC
            self.__m_thread: ThreadPoolExecutor | None = None
            self.__m_pending: Future[np.ndarray | None] | None = None
        except Exception as exc:
            raise RuntimeError("Failed to initialize MlxInworldEngine") from exc
        finally:
            pass

    def m_start(self) -> ServiceResult[bool]:
        """Load and warm up the model on its thread."""
        try:
            self.m_close()
            self.__m_thread = ThreadPoolExecutor(1, DenoiseConstants.MLX_THREAD_NAME)
            warmed = self.__m_thread.submit(self.__m_handler.m_warm_up).result(
                timeout=InferenceConstants.INWORLD_START_TIMEOUT_S
            )
            if warmed.m_is_err():
                self.m_close()
            return warmed
        except Exception as exc:
            self.m_close()
            return ServiceResult.s_Err(
                f"{InferenceConstants.MSG_INWORLD_START_FAILED}: {exc}", StatusCode.ERROR, False
            )
        finally:
            pass

    def __m_clean(self, block: np.ndarray) -> np.ndarray | None:
        """Model thread: clean one block; None when it failed."""
        try:
            result = np.zeros_like(block)
            return result if self.__m_handler.m_handle(block, result) else None
        except Exception:
            return None
        finally:
            pass

    def m_exchange_block(self, block_in: np.ndarray, block_out: np.ndarray) -> bool:
        """Clean one block; one that comes while the model is still busy is dropped."""
        try:
            late = self.__m_pending is not None and not self.__m_pending.done()
            if self.__m_thread is None or late:
                return False
            self.__m_pending = self.__m_thread.submit(self.__m_clean, block_in.copy())
            cleaned = self.__m_pending.result(timeout=self.__m_timeout_s)
            if cleaned is None:
                return False
            block_out[:] = cleaned
            return True
        except TimeoutError:
            return False
        except Exception:
            self.m_close()
            return False
        finally:
            pass

    def m_is_alive(self) -> bool:
        """Return True between start and close."""
        try:
            return self.__m_thread is not None
        except Exception:
            return False
        finally:
            pass

    def m_get_block_delay_samples(self) -> int:
        """Return the delay of the model."""
        try:
            return self.__m_handler.m_get_delay_samples()
        except Exception:
            return 0
        finally:
            pass

    def m_reset_stream(self) -> bool:
        """Start a fresh stream on the model's thread."""
        try:
            if self.__m_thread is None:
                return False
            return self.__m_thread.submit(self.__m_handler.m_reset).result(
                timeout=InferenceConstants.INWORLD_START_TIMEOUT_S
            )
        except Exception:
            return False
        finally:
            pass

    def m_close(self) -> bool:
        """End the thread; a block that is still being cleaned finishes in the background."""
        try:
            if self.__m_thread is not None:
                self.__m_thread.shutdown(wait=False, cancel_futures=True)
            self.__m_thread = None
            self.__m_pending = None
            return True
        except Exception:
            return False
        finally:
            pass
