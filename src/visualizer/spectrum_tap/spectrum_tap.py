"""Collects the audio before and after the equalizer."""

import numpy as np

from src.dsp_core import IAudioTapSink, NodeIds
from src.dsp_math import SpscRingBuffer
from src.visualizer.i_spectrum_audio_reader import ISpectrumAudioReader
from src.visualizer.spectrum_constants import SpectrumConstants


class SpectrumTap(IAudioTapSink, ISpectrumAudioReader):
    """Copies the block that entered and the block that left one node into two ring buffers.

    Nodes are offered in processing order, so the block offered just before the watched node is
    its input. Both sides are written together or not at all: they always end at the same sample.
    """

    def __init__(self, node_id: str = NodeIds.EQ) -> None:
        """Allocate both buffers; nothing is copied until m_arm(True)."""
        try:
            self.__m_node_id: str = node_id
            self.__m_before: SpscRingBuffer = SpscRingBuffer(SpectrumConstants.RING_CAPACITY)
            self.__m_after: SpscRingBuffer = SpscRingBuffer(SpectrumConstants.RING_CAPACITY)
            self.__m_armed: bool = False
            self.__m_previous_block: np.ndarray | None = None
            self.__m_block_length: int = 0
            self.__m_dropped_blocks: int = 0
        except Exception as exc:
            raise RuntimeError(f"Failed initializing SpectrumTap: {exc}") from exc
        finally:
            pass

    def m_is_armed(self) -> bool:
        """Return True while somebody watches."""
        try:
            return self.__m_armed
        except Exception:
            return False
        finally:
            pass

    def m_offer(self, tap_id: str, block: np.ndarray) -> bool:
        """Audio thread: remember the block, and store the pair when the watched node is offered."""
        try:
            if not self.__m_armed:
                return False
            if tap_id != self.__m_node_id:
                self.__m_previous_block = block
                return False
            entered = self.__m_previous_block
            if entered is None or entered.shape != block.shape:
                return False
            length = block.shape[0]
            self.__m_block_length = length
            free = min(self.__m_before.m_available_write(), self.__m_after.m_available_write())
            if free < length:
                self.__m_dropped_blocks += 1
                return False
            self.__m_before.m_write(entered)
            self.__m_after.m_write(block)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_arm(self, armed: bool) -> bool:
        """Start (from now, without old audio) or stop copying."""
        try:
            if armed:
                self.m_flush()
            self.__m_armed = armed
            return True
        except Exception:
            return False
        finally:
            pass

    def m_flush(self) -> int:
        """Reader: throw away everything collected so far; return the dropped samples."""
        try:
            # The after side is written last, so its position is complete on both sides.
            position = self.__m_after.m_get_write_position()
            self.__m_before.m_skip_to(position)
            return self.__m_after.m_skip_to(position)
        except Exception:
            return 0
        finally:
            pass

    def m_skip_to_newest(self, keep: int) -> int:
        """Reader: drop old samples until at most keep are left; return the dropped samples."""
        try:
            excess = self.__m_after.m_available_read() - max(0, keep)
            if excess <= 0:
                return 0
            self.__m_before.m_skip(excess)
            return self.__m_after.m_skip(excess)
        except Exception:
            return 0
        finally:
            pass

    def m_read_into(self, before: np.ndarray, after: np.ndarray) -> int:
        """Reader: move the same number of samples of both sides out; return that number."""
        try:
            count = min(self.__m_after.m_available_read(), before.shape[0], after.shape[0])
            if count <= 0:
                return 0
            self.__m_before.m_read_into(before[:count])
            return self.__m_after.m_read_into(after[:count])
        except Exception:
            return 0
        finally:
            pass

    def m_get_block_length(self) -> int:
        """Return the length of the newest block in samples."""
        try:
            return self.__m_block_length
        except Exception:
            return 0
        finally:
            pass

    def m_get_dropped_blocks(self) -> int:
        """Return how many blocks were lost because the reader was too slow."""
        try:
            return self.__m_dropped_blocks
        except Exception:
            return 0
        finally:
            pass
