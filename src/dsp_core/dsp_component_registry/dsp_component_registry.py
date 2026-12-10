"""Maps component names (node ids) to small integer slots for real-time log events."""

import threading


class DspComponentRegistry:
    """Registration happens on control threads; lookups by slot happen on the drain thread."""

    MAX_COMPONENTS: int = 256
    UNKNOWN_NAME: str = "?"

    def __init__(self) -> None:
        """Create an empty registry."""
        try:
            self.__m_names: list[str] = []
            self.__m_slots: dict[str, int] = {}
            self.__m_lock: threading.Lock = threading.Lock()
        except Exception:
            raise
        finally:
            pass

    def m_register(self, name: str) -> int:
        """Return the existing or a new slot for name; -1 when the registry is full."""
        try:
            with self.__m_lock:
                existing = self.__m_slots.get(name)
                if existing is not None:
                    return existing
                if len(self.__m_names) >= DspComponentRegistry.MAX_COMPONENTS:
                    return -1
                slot = len(self.__m_names)
                self.__m_names.append(name)
                self.__m_slots[name] = slot
                return slot
        except Exception:
            return -1
        finally:
            pass

    def m_get_name(self, slot: int) -> str:
        """Return the component name of a slot, '?' when unknown."""
        try:
            if 0 <= slot < len(self.__m_names):
                return self.__m_names[slot]
            return DspComponentRegistry.UNKNOWN_NAME
        except Exception:
            return DspComponentRegistry.UNKNOWN_NAME
        finally:
            pass
