"""Single-producer / single-consumer ring of fixed-size numeric real-time events."""

import numpy as np


class DspEventRing:
    """Preallocated NumPy storage; the producer (DSP thread) never locks, formats or allocates.

    The producer writes the payload first and publishes it by advancing the write index; the
    consumer (a host thread) reads up to the write index. A full ring drops and counts the event.
    """

    DEFAULT_CAPACITY: int = 4096

    def __init__(self, capacity: int = DEFAULT_CAPACITY) -> None:
        """Allocate all storage up front (capacity is rounded up to a power of two)."""
        try:
            cap = 1
            while cap < max(2, capacity):
                cap <<= 1
            self.__m_capacity: int = cap
            self.__m_mask: int = cap - 1
            self.__m_codes: np.ndarray = np.zeros(cap, dtype=np.int16)
            self.__m_slots: np.ndarray = np.zeros(cap, dtype=np.int16)
            self.__m_a: np.ndarray = np.zeros(cap, dtype=np.float64)
            self.__m_b: np.ndarray = np.zeros(cap, dtype=np.float64)
            self.__m_t_ns: np.ndarray = np.zeros(cap, dtype=np.int64)
            self.__m_write: int = 0
            self.__m_read: int = 0
            self.__m_dropped: int = 0
        except Exception:
            raise
        finally:
            pass

    def m_push(self, code: int, slot: int, a: float, b: float, t_ns: int) -> bool:
        """Producer: store one event; a full ring drops it and counts the drop."""
        try:
            w = self.__m_write
            if w - self.__m_read >= self.__m_capacity:
                self.__m_dropped += 1
                return False
            i = w & self.__m_mask
            self.__m_codes[i] = code
            self.__m_slots[i] = slot
            self.__m_a[i] = a
            self.__m_b[i] = b
            self.__m_t_ns[i] = t_ns
            self.__m_write = w + 1
            return True
        except Exception:
            return False
        finally:
            pass

    def m_has_data(self) -> bool:
        """Consumer: True when at least one event is waiting."""
        try:
            return self.__m_write > self.__m_read
        except Exception:
            return False
        finally:
            pass

    def m_drain(self, max_items: int) -> list[tuple[int, int, float, float, int]]:
        """Consumer: return up to max_items events as (code, slot, a, b, t_ns), oldest first."""
        try:
            r = self.__m_read
            count = min(self.__m_write - r, max(0, max_items))
            out: list[tuple[int, int, float, float, int]] = []
            for k in range(count):
                i = (r + k) & self.__m_mask
                out.append(
                    (
                        int(self.__m_codes[i]),
                        int(self.__m_slots[i]),
                        float(self.__m_a[i]),
                        float(self.__m_b[i]),
                        int(self.__m_t_ns[i]),
                    )
                )
            self.__m_read = r + count
            return out
        except Exception:
            return []
        finally:
            pass

    def m_clear(self) -> bool:
        """Consumer: discard every waiting event (used when a new sink is installed)."""
        try:
            self.__m_read = self.__m_write
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_dropped(self) -> int:
        """Return events lost because the ring was full."""
        try:
            return self.__m_dropped
        except Exception:
            return 0
        finally:
            pass
