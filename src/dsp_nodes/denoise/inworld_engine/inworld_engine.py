"""Inworld as a denoise engine: a child process exchanging one 20 ms block at a time."""

import numpy as np

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference import InferenceConstants, InworldChildProcess, InworldRuntimeLocator
from src.dsp_nodes.denoise.paired_hop_engine import PairedHopEngine


class InworldEngine(PairedHopEngine):
    """Drives the Inworld process that runs on an NVIDIA card."""

    def __init__(
        self,
        locator: InworldRuntimeLocator | None = None,
        child_script: str | None = None,
        python_path: str | None = None,
        block_timeout_ms: float = InferenceConstants.INWORLD_BLOCK_TIMEOUT_MS,
        start_timeout_s: float = InferenceConstants.INWORLD_START_TIMEOUT_S,
        cuda_index: int = InferenceConstants.CUDA_INDEX_UNKNOWN,
    ) -> None:
        """child_script and python_path replace the real process in tests.

        cuda_index is the NVIDIA card to use, counted in bus order; -1 is NVIDIA's own choice.
        """
        try:
            super().__init__()
            self.__m_block_timeout_ms: float = block_timeout_ms
            self.__m_child: InworldChildProcess = InworldChildProcess(
                locator, child_script, python_path, start_timeout_s, cuda_index
            )
        except Exception as exc:
            raise RuntimeError("Failed to initialize InworldEngine") from exc
        finally:
            pass

    def m_start(self) -> ServiceResult[bool]:
        """Start the process and begin a fresh stream."""
        try:
            started = self.__m_child.m_start()
            if started.m_is_ok() and not self.m_reset():
                self.m_close()
                return ServiceResult.s_Err(
                    InferenceConstants.MSG_INWORLD_START_FAILED, StatusCode.ERROR, False
                )
            return started
        except Exception as exc:
            self.m_close()
            return ServiceResult.s_Err(
                f"{InferenceConstants.MSG_INWORLD_START_FAILED}: {exc}", StatusCode.ERROR, False
            )
        finally:
            pass

    def m_is_alive(self) -> bool:
        """Return True while the child runs."""
        try:
            return self.__m_child.m_is_alive()
        except Exception:
            return False
        finally:
            pass

    def m_exchange_block(self, block_in: np.ndarray, block_out: np.ndarray) -> bool:
        """Send one block to the child and wait for the clean one."""
        try:
            return self.__m_child.m_exchange(block_in, block_out, self.__m_block_timeout_ms)
        except Exception:
            return False
        finally:
            pass

    def m_reset_stream(self) -> bool:
        """Worker thread: get a fresh stream from the child and wait until it is ready."""
        try:
            return self.__m_child.m_reset_stream()
        except Exception:
            return False
        finally:
            pass

    def m_get_block_delay_samples(self) -> int:
        """Return the child's stream delay."""
        try:
            return self.__m_child.m_get_delay_samples()
        except Exception:
            return 0
        finally:
            pass

    def m_get_process_handle(self) -> int | None:
        """Return the process that uses the card (None while it does not run)."""
        try:
            return self.__m_child.m_get_process_handle()
        except Exception:
            return None
        finally:
            pass

    def m_close(self) -> bool:
        """Stop the process and release its channel."""
        try:
            return self.__m_child.m_close()
        except Exception:
            return False
        finally:
            pass
