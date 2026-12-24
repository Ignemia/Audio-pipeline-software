"""Common part of the Inworld engines: two hops are cleaned together as one 20 ms block."""

from abc import abstractmethod

import numpy as np

from src.dsp_inference import InferenceConstants
from src.dsp_nodes.denoise.denoise_engine import DenoiseEngine


class PairedHopEngine(DenoiseEngine):
    """Pairing adds one hop of delay.

    A late or failed block returns False; the caller plays its fail policy and keeps this engine.
    """

    def __init__(self) -> None:
        """Start with an empty pair."""
        try:
            self.__m_block_in: np.ndarray = np.zeros(
                InferenceConstants.INWORLD_BLOCK_SAMPLES, np.float32
            )
            self.__m_block_out: np.ndarray = np.zeros(
                InferenceConstants.INWORLD_BLOCK_SAMPLES, np.float32
            )
            self.__m_second_half: bool = False
            self.__m_block_ok: bool = True
        except Exception as exc:
            raise RuntimeError("Failed to initialize PairedHopEngine") from exc
        finally:
            pass

    @abstractmethod
    def m_exchange_block(self, block_in: np.ndarray, block_out: np.ndarray) -> bool:
        """Clean one block; False when it is late or failed."""

    @abstractmethod
    def m_reset_stream(self) -> bool:
        """Get a fresh stream from the model and wait until it is ready."""

    @abstractmethod
    def m_get_block_delay_samples(self) -> int:
        """Return the delay of the model itself."""

    def m_process_hop(self, hop_in: np.ndarray, hop_out: np.ndarray) -> bool:
        """Collect two hops, clean them as one block, return the cleaned hops one by one."""
        try:
            if not self.m_is_alive():
                hop_out.fill(0.0)
                return False
            hop = InferenceConstants.HOP_SAMPLES
            if not self.__m_second_half:
                self.__m_block_in[:hop] = hop_in
                hop_out[:] = self.__m_block_out[hop:]
                self.__m_second_half = True
                return self.__m_block_ok
            self.__m_block_in[hop:] = hop_in
            self.__m_second_half = False
            self.__m_block_ok = self.m_exchange_block(self.__m_block_in, self.__m_block_out)
            if not self.__m_block_ok:
                self.__m_block_out.fill(0.0)
            hop_out[:] = self.__m_block_out[:hop]
            return self.__m_block_ok
        except Exception:
            return False
        finally:
            pass

    def m_get_core_latency_samples(self) -> int:
        """Return the delay of the model plus the hop spent on pairing."""
        try:
            return self.m_get_block_delay_samples() + InferenceConstants.HOP_SAMPLES
        except Exception:
            return 0
        finally:
            pass

    def m_reset(self) -> bool:
        """Start a fresh stream with an empty pair."""
        try:
            self.__m_second_half = False
            self.__m_block_ok = True
            self.__m_block_out.fill(0.0)
            return self.m_reset_stream()
        except Exception:
            return False
        finally:
            pass
