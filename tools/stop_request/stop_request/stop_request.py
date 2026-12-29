"""Send Ctrl+Break to the console of a server, the only clean stop Windows has for it."""

import ctypes
import os
import sys
import threading
from typing import Any

from tools.stop_request.enums import StopRequestOutcome


class StopRequest:
    """Joins the console of the server for a moment and presses Ctrl+Break in it.

    Everything in a console gets the key. A console that also holds another program, such as the
    terminal somebody typed "python main.py" in, is therefore left alone.
    """

    CTRL_BREAK_EVENT: int = 1
    WHOLE_CONSOLE: int = 0  # as process group: everything in the console
    MAX_PROCESSES: int = 64
    ARRIVAL_TIMEOUT_S: float = 5.0
    USAGE: str = "Usage: python tools/stop_request/__init__.py PID [PID ...]"

    @staticmethod
    def s_Main(args: list[str]) -> StopRequestOutcome:
        """Ask the server with these process ids to end; 0 when it was asked."""
        try:
            if not args or not all(word.isdecimal() for word in args):
                print(StopRequest.USAGE, file=sys.stderr)
                return StopRequestOutcome.USAGE
            is_sent = StopRequest.s_Send([int(word) for word in args])
            return StopRequestOutcome.SENT if is_sent else StopRequestOutcome.NOT_SENT
        except Exception:
            return StopRequestOutcome.NOT_SENT
        finally:
            pass

    @staticmethod
    def s_Send(process_ids: list[int]) -> bool:
        """Press Ctrl+Break in the first console that holds these processes and no other."""
        try:
            if sys.platform != "win32":
                return False
            kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            has_arrived = threading.Event()

            def note_key(_event: int) -> int:
                """Take the key as handled: this process must outlive it."""
                try:
                    has_arrived.set()
                    return 1
                except Exception:
                    return 1
                finally:
                    pass

            handler = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_uint)(note_key)
            allowed = {os.getpid(), *process_ids}
            for process_id in process_ids:
                kernel.FreeConsole()
                if not kernel.AttachConsole(ctypes.c_uint(process_id)):
                    continue
                # joining a console drops earlier handlers, so this comes after it
                kernel.SetConsoleCtrlHandler(handler, 1)
                members = StopRequest.c_ReadConsoleMembers(kernel)
                if members and members <= allowed:
                    is_sent = bool(
                        kernel.GenerateConsoleCtrlEvent(
                            StopRequest.CTRL_BREAK_EVENT, StopRequest.WHOLE_CONSOLE
                        )
                    )
                    # Windows calls the handler from its own thread: it must still exist then
                    return is_sent and has_arrived.wait(StopRequest.ARRIVAL_TIMEOUT_S)
            return False
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def c_ReadConsoleMembers(kernel: Any) -> set[int]:
        """Return the ids of all processes in this console; empty when Windows does not say."""
        try:
            members = (ctypes.c_uint * StopRequest.MAX_PROCESSES)()
            count = kernel.GetConsoleProcessList(members, StopRequest.MAX_PROCESSES)
            return set(members[:count]) if 0 < count <= StopRequest.MAX_PROCESSES else set()
        except Exception:
            return set()
        finally:
            pass
