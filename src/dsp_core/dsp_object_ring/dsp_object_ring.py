"""Preallocated slots holding references the audio thread already owns (caught exceptions)."""


class DspObjectRing:
    """Storing a reference creates no new object; the consumer formats it and clears the slot."""

    DEFAULT_CAPACITY: int = 256

    def __init__(self, capacity: int = DEFAULT_CAPACITY) -> None:
        """Allocate the slot list up front."""
        try:
            self.__m_capacity: int = max(1, capacity)
            self.__m_slots: list[object | None] = [None] * self.__m_capacity
            self.__m_next: int = 0
            self.__m_dropped: int = 0
        except Exception:
            raise
        finally:
            pass

    def m_put(self, obj: object) -> int:
        """Producer: park a reference; return its slot index or -1 when the slot is still full."""
        try:
            slot_index = self.__m_next % self.__m_capacity
            if self.__m_slots[slot_index] is not None:
                self.__m_dropped += 1
                return -1
            self.__m_slots[slot_index] = obj
            self.__m_next += 1
            return slot_index
        except Exception:
            return -1
        finally:
            pass

    def m_take(self, index: int) -> object | None:
        """Consumer: return and clear the object at an index (None when empty or invalid)."""
        try:
            if not 0 <= index < self.__m_capacity:
                return None
            obj = self.__m_slots[index]
            self.__m_slots[index] = None
            return obj
        except Exception:
            return None
        finally:
            pass

    def m_clear(self) -> bool:
        """Drop every parked reference (used when a new sink is installed)."""
        try:
            for slot_index in range(self.__m_capacity):
                self.__m_slots[slot_index] = None
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_dropped(self) -> int:
        """Return objects refused because their slot was still occupied."""
        try:
            return self.__m_dropped
        except Exception:
            return 0
        finally:
            pass
