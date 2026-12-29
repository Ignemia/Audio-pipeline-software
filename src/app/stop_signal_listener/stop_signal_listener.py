"""Notices Ctrl+C and the other signals that ask the app to end."""

import signal
from typing import Any


class StopSignalListener:
    """The handler only sets a flag; the main thread looks at it and stops the app once.

    A handler runs in the middle of whatever the main thread does. Stopping in there could wait
    for a lock that the interrupted code holds, and a second Ctrl+C would stop everything twice.
    """

    SIGNAL_NAMES: tuple[str, ...] = ("SIGINT", "SIGTERM", "SIGBREAK")  # Ctrl+Break: Windows only

    def __init__(self) -> None:
        """Nothing is changed before m_install."""
        try:
            self.__m_signum: int = 0
            self.__m_previous: dict[signal.Signals, Any] = {}
        except Exception as exc:
            raise RuntimeError("Failed to initialize StopSignalListener") from exc
        finally:
            pass

    def m_install(self) -> bool:
        """Main thread: take over the signals; False when the system refused one."""
        try:
            for name in self.SIGNAL_NAMES:
                signum = getattr(signal, name, None)
                if signum is None:
                    continue
                self.__m_previous[signum] = signal.signal(signum, self.m_note)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_restore(self) -> bool:
        """Main thread: give the signals back to who had them; True when all were given back."""
        try:
            while self.__m_previous:
                signum, handler = self.__m_previous.popitem()
                signal.signal(signum, handler)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_note(self, signum: int, _frame: object) -> bool:
        """Signal handler: remember the signal and do nothing else."""
        try:
            self.__m_signum = signum
            return True
        except Exception:
            return False
        finally:
            pass

    def m_is_stop_requested(self) -> bool:
        """Return True once a signal arrived."""
        try:
            return self.__m_signum != 0
        except Exception:
            return False
        finally:
            pass

    def m_get_signum(self) -> int:
        """Return the number of the last signal, 0 for none."""
        try:
            return self.__m_signum
        except Exception:
            return 0
        finally:
            pass
