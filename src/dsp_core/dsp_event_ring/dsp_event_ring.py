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
            ring_capacity = 1
            while ring_capacity < max(2, capacity):
                ring_capacity <<= 1
            self.__m_capacity: int = ring_capacity
            self.__m_mask: int = ring_capacity - 1
            self.__m_codes: np.ndarray = np.zeros(ring_capacity, dtype=np.int16)
            self.__m_slots: np.ndarray = np.zeros(ring_capacity, dtype=np.int16)
            self.__m_arg_a: np.ndarray = np.zeros(ring_capacity, dtype=np.float64)
            self.__m_arg_b: np.ndarray = np.zeros(ring_capacity, dtype=np.float64)
            self.__m_timestamps_ns: np.ndarray = np.zeros(ring_capacity, dtype=np.int64)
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
            write_idx = self.__m_write
            if write_idx - self.__m_read >= self.__m_capacity:
                self.__m_dropped += 1
                return False
            slot_idx = write_idx & self.__m_mask
            self.__m_codes[slot_idx] = code
            self.__m_slots[slot_idx] = slot
            self.__m_arg_a[slot_idx] = a
            self.__m_arg_b[slot_idx] = b
            self.__m_timestamps_ns[slot_idx] = t_ns
            self.__m_write = write_idx + 1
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
            read_idx = self.__m_read
            count = min(self.__m_write - read_idx, max(0, max_items))
            events: list[tuple[int, int, float, float, int]] = []
            for offset in range(count):
                slot_idx = (read_idx + offset) & self.__m_mask
                events.append(
                    (
                        int(self.__m_codes[slot_idx]),
                        int(self.__m_slots[slot_idx]),
                        float(self.__m_arg_a[slot_idx]),
                        float(self.__m_arg_b[slot_idx]),
                        int(self.__m_timestamps_ns[slot_idx]),
                    )
                )
            self.__m_read = read_idx + count
            return events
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
