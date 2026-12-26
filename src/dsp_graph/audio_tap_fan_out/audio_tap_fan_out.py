"""One audio tap shared by several listeners."""

import threading

import numpy as np

from src.dsp_core import IAudioTapSink


class AudioTapFanOut(IAudioTapSink):
    """Offers every block to the listeners that were armed when the block began.

    The set is fixed per block: a listener armed halfway would miss the first nodes of that block.
    A listener that raises is skipped and disturbs neither the audio nor the others.
    """

    def __init__(self) -> None:
        """Start without listeners."""
        try:
            self.__m_edit_lock: threading.Lock = threading.Lock()  # never taken by the audio thread
            self.__m_sinks: tuple[IAudioTapSink, ...] = ()
            self.__m_block_sinks: tuple[IAudioTapSink, ...] = ()
            self.__m_armed_mask: int = 0
        except Exception as exc:
            raise RuntimeError(f"Failed initializing AudioTapFanOut: {exc}") from exc
        finally:
            pass

    def m_add_sink(self, sink: IAudioTapSink) -> bool:
        """Add a listener; False when it is already there."""
        try:
            with self.__m_edit_lock:
                if any(known is sink for known in self.__m_sinks):
                    return False
                self.__m_sinks = (*self.__m_sinks, sink)
                return True
        except Exception:
            return False
        finally:
            pass

    def m_remove_sink(self, sink: IAudioTapSink) -> bool:
        """Remove a listener; False when it is not there."""
        try:
            with self.__m_edit_lock:
                kept = tuple(known for known in self.__m_sinks if known is not sink)
                removed = len(kept) < len(self.__m_sinks)
                self.__m_sinks = kept
                return removed
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_IsArmed(sink: IAudioTapSink) -> bool:
        """Ask one listener; one that raises counts as not armed."""
        try:
            return sink.m_is_armed()
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_Offer(sink: IAudioTapSink, tap_id: str, block: np.ndarray) -> bool:
        """Offer the block to one listener."""
        try:
            return sink.m_offer(tap_id, block)
        except Exception:
            return False
        finally:
            pass

    def m_is_armed(self) -> bool:
        """Return True when at least one listener is armed now; changes nothing."""
        try:
            return any(map(self.c_IsArmed, self.__m_sinks))
        except Exception:
            return False
        finally:
            pass

    def m_begin_block(self) -> bool:
        """Audio thread: fix the listeners of the coming block; True when there is at least one."""
        try:
            sinks = self.__m_sinks
            mask = 0
            bit = 1
            for sink in sinks:
                if self.c_IsArmed(sink):
                    mask |= bit
                bit <<= 1
            self.__m_block_sinks = sinks
            self.__m_armed_mask = mask
            return mask != 0
        except Exception:
            self.__m_armed_mask = 0
            return False
        finally:
            pass

    def m_offer(self, tap_id: str, block: np.ndarray) -> bool:
        """Pass the block on; True when at least one listener took it."""
        try:
            taken = False
            bit = 1
            for sink in self.__m_block_sinks:
                if self.__m_armed_mask & bit and self.c_Offer(sink, tap_id, block):
                    taken = True
                bit <<= 1
            return taken
        except Exception:
            return False
        finally:
            pass
