"""Single-producer / single-consumer ring of fixed-size numeric real-time events."""

import numpy as np

from src.dsp_core.dsp_event import DspEvent
from src.dsp_core.power_of_two import PowerOfTwo


class DspEventRing:
    """Preallocated storage; the producer (DSP thread) never locks, formats or allocates.

    The producer writes the record first and publishes it by advancing the write index; the
    consumer (a host thread) reads up to the write index. A full ring drops and counts the event.
    An event may carry a reference the producer already owns (a caught exception).
    """

    DEFAULT_CAPACITY: int = 4096

    def __init__(self, capacity: int = DEFAULT_CAPACITY) -> None:
        """Allocate all storage up front (capacity is rounded up to a power of two)."""
        try:
            ring_capacity = PowerOfTwo.s_AtLeast(max(2, capacity))
            self.__m_capacity: int = ring_capacity
            self.__m_mask: int = ring_capacity - 1
            self.__m_codes: np.ndarray = np.zeros(ring_capacity, dtype=np.int16)
            self.__m_slots: np.ndarray = np.zeros(ring_capacity, dtype=np.int16)
            self.__m_first_values: np.ndarray = np.zeros(ring_capacity, dtype=np.float64)
            self.__m_second_values: np.ndarray = np.zeros(ring_capacity, dtype=np.float64)
            self.__m_timestamps_ns: np.ndarray = np.zeros(ring_capacity, dtype=np.int64)
            self.__m_payloads: list[object | None] = [None] * ring_capacity
            self.__m_write: int = 0
            self.__m_read: int = 0
            self.__m_dropped: int = 0
        except Exception:
            raise
        finally:
            pass

    def m_push(
        self,
        code: int,
        slot: int,
        first_value: float,
        second_value: float,
        t_ns: int,
        payload: object | None = None,
    ) -> bool:
        """Producer: store one event; a full ring drops it and counts the drop."""
        try:
            write_idx = self.__m_write
            if write_idx - self.__m_read >= self.__m_capacity:
                self.__m_dropped += 1
                return False
            slot_idx = write_idx & self.__m_mask
            self.__m_codes[slot_idx] = code
            self.__m_slots[slot_idx] = slot
            self.__m_first_values[slot_idx] = first_value
            self.__m_second_values[slot_idx] = second_value
            self.__m_timestamps_ns[slot_idx] = t_ns
            self.__m_payloads[slot_idx] = payload
            self.__m_write = write_idx + 1
            return True
        except Exception:
            return False
        finally:
            pass

    def m_drain(self, max_items: int) -> list[DspEvent]:
        """Consumer: return up to max_items events, oldest first; the ring lets go of payloads."""
        try:
            read_idx = self.__m_read
            count = min(self.__m_write - read_idx, max(0, max_items))
            events: list[DspEvent] = []
            for offset in range(count):
                slot_idx = (read_idx + offset) & self.__m_mask
                events.append(
                    DspEvent(
                        int(self.__m_codes[slot_idx]),
                        int(self.__m_slots[slot_idx]),
                        float(self.__m_first_values[slot_idx]),
                        float(self.__m_second_values[slot_idx]),
                        int(self.__m_timestamps_ns[slot_idx]),
                        self.__m_payloads[slot_idx],
                    )
                )
                self.__m_payloads[slot_idx] = None
            self.__m_read = read_idx + count
            return events
        except Exception:
            return []
        finally:
            pass

    def m_clear(self) -> bool:
        """Consumer: discard every waiting event (used when a new sink is installed)."""
        try:
            write_idx = self.__m_write
            for read_idx in range(self.__m_read, write_idx):
                self.__m_payloads[read_idx & self.__m_mask] = None
            self.__m_read = write_idx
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
