"""Inworld on a Mac: the MLX model on one thread of its own, one 20 ms block at a time."""

from concurrent.futures import Future, ThreadPoolExecutor

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import InferenceConstants as C
from src.dsp_inference import MlxHopHandler
from src.dsp_nodes.denoise.denoise_constants import DenoiseConstants
from src.dsp_nodes.denoise.denoise_engine import DenoiseEngine


class MlxInworldEngine(DenoiseEngine):
    """Pairs hops into 20 ms blocks like InworldEngine. Not tried on a Mac yet."""

    def __init__(
        self,
        handler: MlxHopHandler | None = None,
        block_timeout_ms: float = C.INWORLD_BLOCK_TIMEOUT_MS,
    ) -> None:
        """handler replaces the real model in tests."""
        try:
            self.__m_handler: MlxHopHandler = handler or MlxHopHandler()
            self.__m_timeout_s: float = block_timeout_ms / 1000.0
            self.__m_thread: ThreadPoolExecutor | None = None
            self.__m_pending: Future[np.ndarray | None] | None = None
            self.__m_block_in: np.ndarray = np.zeros(C.INWORLD_BLOCK_SAMPLES, np.float32)
            self.__m_block_out: np.ndarray = np.zeros(C.INWORLD_BLOCK_SAMPLES, np.float32)
            self.__m_second_half: bool = False
            self.__m_block_ok: bool = True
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
                timeout=C.INWORLD_START_TIMEOUT_S
            )
            if warmed.m_is_err():
                self.m_close()
            return warmed
        except Exception as exc:
            self.m_close()
            return ServiceResult.s_Err(
                f"{C.MSG_INWORLD_START_FAILED}: {exc}", StatusCode.ERROR, False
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

    def __m_exchange(self) -> bool:
        """Clean the collected block, or give silence when the model is late."""
        try:
            self.__m_block_out.fill(0.0)
            late = self.__m_pending is not None and not self.__m_pending.done()
            if self.__m_thread is None or late:
                return False
            self.__m_pending = self.__m_thread.submit(self.__m_clean, self.__m_block_in.copy())
            cleaned = self.__m_pending.result(timeout=self.__m_timeout_s)
            if cleaned is None:
                return False
            self.__m_block_out[:] = cleaned
            return True
        except TimeoutError:
            return False
        except Exception:
            self.m_close()
            return False
        finally:
            pass

    def m_process_hop(self, hop_in: np.ndarray, hop_out: np.ndarray) -> bool:
        """Collect two hops, clean them as one block, return the cleaned hops one by one."""
        try:
            hop = C.HOP_SAMPLES
            if not self.m_is_alive() or not np.isfinite(hop_in).all():
                hop_out.fill(0.0)
                return False
            if not self.__m_second_half:
                self.__m_block_in[:hop] = hop_in
                hop_out[:] = self.__m_block_out[hop:]
                self.__m_second_half = True
                return self.__m_block_ok
            self.__m_block_in[hop:] = hop_in
            self.__m_second_half = False
            self.__m_block_ok = self.__m_exchange()
            hop_out[:] = self.__m_block_out[:hop]
            return self.__m_block_ok
        except Exception:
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

    def m_get_period_ms(self) -> float:
        """Return 20 ms: two hops are cleaned together."""
        try:
            return DenoiseConstants.INWORLD_BLOCK_MS
        except Exception:
            return 0.0
        finally:
            pass

    def m_get_core_latency_samples(self) -> int:
        """Return the delay of the model plus the hop spent on pairing."""
        try:
            return self.__m_handler.m_get_delay_samples() + C.HOP_SAMPLES
        except Exception:
            return 0
        finally:
            pass

    def m_uses_gpu(self) -> bool:
        """Return True: it runs on the graphics part of the chip."""
        try:
            return True
        except Exception:
            return True
        finally:
            pass

    def m_reset(self) -> bool:
        """Start a fresh stream."""
        try:
            self.__m_second_half = False
            self.__m_block_ok = True
            self.__m_block_out.fill(0.0)
            if self.__m_thread is None:
                return False
            return self.__m_thread.submit(self.__m_handler.m_reset).result(
                timeout=C.INWORLD_START_TIMEOUT_S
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
