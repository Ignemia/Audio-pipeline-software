"""Windows that never disturb what somebody is doing on the computer."""

import ctypes
import importlib
import subprocess
import sys
import time
import tkinter as tk
from collections.abc import Callable
from typing import Any

from tools.app_log import AppLog


class QuietWindow:
    """Opens windows behind all others, without the keyboard or the mouse; programs get less time.

    Two things put a new window in front on Windows. tkinter activates the first window of a
    program, still hidden, and Windows then takes the keyboard from the program in use: s_Hold
    lets this one call do nothing. And customtkinter shows windows with deiconify, which raises
    them: s_Calm replaces that. A click on the window or on its button in the task bar brings it
    to the front as usual.
    """

    # programs started with these flags have no console and give way to everything else
    BACKGROUND: int = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(
        subprocess, "BELOW_NORMAL_PRIORITY_CLASS", 0
    )
    TRIES: int = 4
    WAIT_SECONDS: float = 0.5
    LIBRARIES: tuple[str, ...] = ("tk86t.dll", "tk86.dll")
    CALL: str = "SetActiveWindow"
    HARMLESS: str = "GetParent"  # takes and returns the same as CALL, and changes nothing
    WRITABLE: int = 4  # Windows: memory that may be read and written
    HELD: list[tuple[int, int]] = []  # the changed place in tkinter's list of calls, its old value

    @staticmethod
    def s_Open(make: Callable[[], Any]) -> Any:
        """Return a new window. Windows sometimes cannot read Tk's own start files at that moment,
        so it is tried again.
        """
        try:
            for left in reversed(range(QuietWindow.TRIES)):
                try:
                    return make()
                except tk.TclError:
                    if not left:
                        raise
                    time.sleep(QuietWindow.WAIT_SECONDS)
            raise RuntimeError("no window was tried")
        except (RuntimeError, tk.TclError):
            raise
        finally:
            pass

    @staticmethod
    def s_Hold() -> bool:
        """Keep tkinter from activating the first window; call it before that is created.

        It ends with s_Show. False when this is not possible here.
        """
        try:
            if QuietWindow.HELD:
                return True
            if sys.platform != "win32" or sys.maxsize < 2**32:
                return False
            importlib.import_module("tkinter")  # loads the library
            system, user = ctypes.WinDLL("kernel32"), ctypes.WinDLL("user32")
            system.GetModuleHandleW.restype = ctypes.c_void_p
            for name in QuietWindow.LIBRARIES:
                library = system.GetModuleHandleW(ctypes.c_wchar_p(name))
                place = QuietWindow.s_Find(library, QuietWindow.CALL) if library else 0
                if place:
                    other = ctypes.cast(getattr(user, QuietWindow.HARMLESS), ctypes.c_void_p).value
                    QuietWindow.HELD.append((place, QuietWindow.s_Write(place, other or 0)))
                    return True
            return False
        except (AttributeError, ImportError, OSError, ValueError) as exc:
            return AppLog.s_Expected(exc, False)
        finally:
            pass

    @staticmethod
    def s_Release() -> bool:
        """Give tkinter the call back; False when nothing was held."""
        try:
            if not QuietWindow.HELD:
                return False
            QuietWindow.s_Write(*QuietWindow.HELD.pop())
            return True
        except (AttributeError, OSError, ValueError) as exc:
            return AppLog.s_Expected(exc, False)
        finally:
            pass

    @staticmethod
    def s_Find(library: int, call: str) -> int:
        """Return where a loaded 64-bit library keeps the address of a call it imports, or 0."""
        try:
            def Number(place: int) -> int:
                """Return four bytes of the library."""
                return ctypes.c_uint32.from_address(library + place).value

            table = Number(Number(0x3C) + 24 + 120)  # the header, its options, the list of imports
            while Number(table + 12):
                names, slots = Number(table) or Number(table + 16), Number(table + 16)
                while True:
                    entry = ctypes.c_uint64.from_address(library + names).value
                    if not entry:
                        break
                    if not entry >> 63:  # imported by name; two bytes before it are a hint
                        name = ctypes.string_at(library + (entry & 0x7FFFFFFF) + 2)
                        if name == call.encode("ascii"):
                            return library + slots
                    names, slots = names + 8, slots + 8
                table += 20
            return 0
        except (OSError, ValueError) as exc:
            return AppLog.s_Expected(exc, 0)
        finally:
            pass

    @staticmethod
    def s_Write(place: int, value: int) -> int:
        """Put another address in place; returns the one before."""
        try:
            system = ctypes.WinDLL("kernel32")
            where, size = ctypes.c_void_p(place), ctypes.c_size_t(8)
            rights = ctypes.c_ulong(0)
            if not value or not system.VirtualProtect(
                where, size, QuietWindow.WRITABLE, ctypes.byref(rights)
            ):
                raise ValueError("the address cannot be changed")
            slot = ctypes.c_uint64.from_address(place)
            before, slot.value = slot.value, value
            system.VirtualProtect(where, size, rights, ctypes.byref(ctypes.c_ulong(0)))
            return before
        except (AttributeError, OSError) as exc:
            raise ValueError(f"the address cannot be changed: {exc}") from exc
        finally:
            pass

    @staticmethod
    def s_Calm(window: Any) -> bool:
        """Let a new tkinter window appear quietly from now on; call it before it is shown."""
        try:
            window.deiconify = lambda: QuietWindow.s_Show(window)
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Show(window: Any) -> bool:
        """Show a hidden window behind all others."""
        try:
            window.wm_state("normal")  # shows without activating, unlike deiconify
            window.lower()
            QuietWindow.s_Release()
            return True
        except Exception:
            raise
        finally:
            pass
