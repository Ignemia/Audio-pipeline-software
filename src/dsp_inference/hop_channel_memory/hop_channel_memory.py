"""The shared memory of one hop channel: header words, then the input hop, then the output hop."""

from multiprocessing import shared_memory

import numpy as np

from src.dsp_inference.enums import HopChannelStatus, HopChannelWord


class HopChannelMemory:
    """Layout and lifetime only; who may write which word is up to the two ends."""

    HEADER_BYTES: int = len(HopChannelWord) * np.dtype(np.int64).itemsize
    SAMPLE_BYTES: int = np.dtype(np.float32).itemsize

    def __init__(self, hop_size: int) -> None:
        """Start unopened, with private arrays in place of the shared ones."""
        try:
            self.__m_hop: int = hop_size
            self.__m_memory: shared_memory.SharedMemory | None = None
            self.__m_owner: bool = False
            self.m_words: np.ndarray = np.zeros(len(HopChannelWord), np.int64)
            self.m_input: np.ndarray = np.zeros(hop_size, np.float32)
            self.m_output: np.ndarray = np.zeros(hop_size, np.float32)
        except Exception as exc:
            raise RuntimeError("Failed to initialize HopChannelMemory") from exc
        finally:
            pass

    def __m_map(self, memory: shared_memory.SharedMemory) -> bool:
        """Point the views at the shared block; False when it is too small for the hops."""
        try:
            header = self.HEADER_BYTES
            size = self.__m_hop * self.SAMPLE_BYTES
            self.__m_memory = memory
            self.m_words = np.ndarray(len(HopChannelWord), np.int64, memory.buf, 0)
            self.m_input = np.ndarray(self.__m_hop, np.float32, memory.buf, header)
            self.m_output = np.ndarray(self.__m_hop, np.float32, memory.buf, header + size)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_create(self, name: str) -> bool:
        """Parent: make the block, cleared; m_close removes it again."""
        try:
            size = self.HEADER_BYTES + 2 * self.__m_hop * self.SAMPLE_BYTES
            memory = shared_memory.SharedMemory(name, create=True, size=size)
            self.__m_owner = True
            if not self.__m_map(memory):
                return False
            self.m_words.fill(0)
            return True
        except Exception as exc:
            raise RuntimeError(f"No shared memory: {exc}") from exc
        finally:
            pass

    def m_attach(self, name: str) -> bool:
        """Child: open the parent's block."""
        try:
            return self.__m_map(shared_memory.SharedMemory(name))
        except Exception as exc:
            raise RuntimeError(f"No shared memory: {exc}") from exc
        finally:
            pass

    def m_get_status(self) -> HopChannelStatus:
        """Return the child's state."""
        try:
            return HopChannelStatus(int(self.m_words[HopChannelWord.STATUS]))
        except Exception:
            return HopChannelStatus.FAILED
        finally:
            pass

    def m_close(self) -> bool:
        """Release the block (the owner unlinks it); from now on the status is FAILED."""
        try:
            self.m_words = np.full(len(HopChannelWord), HopChannelStatus.FAILED, np.int64)
            self.m_input = np.zeros(self.__m_hop, np.float32)
            self.m_output = np.zeros(self.__m_hop, np.float32)
            if self.__m_memory is not None:
                self.__m_memory.close()
                if self.__m_owner:
                    self.__m_memory.unlink()
                self.__m_memory = None
            return True
        except Exception:
            return False
        finally:
            pass
