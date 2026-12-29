"""One source the engine status probe looks at again and again."""

from abc import ABC, abstractmethod


class IProbeWatcher(ABC):
    """Remembers what it saw last and logs what changed since."""

    @abstractmethod
    def m_poll(self) -> int:
        """Look once and log the changes; return how many entries were logged.

        The first look only records, and may log, what it found.
        """
        raise NotImplementedError

    @staticmethod
    def s_Changes(old: dict[str, object], new: dict[str, object]) -> dict[str, list[object]]:
        """Return [old, new] for every key of the new values that differs from the old ones."""
        try:
            return {
                key: [old.get(key), new.get(key)] for key in new if new.get(key) != old.get(key)
            }
        except Exception:
            return {}
        finally:
            pass
