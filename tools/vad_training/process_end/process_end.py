"""Ending a training at once."""

import ctypes
import os
import sys
from ctypes import wintypes
from pathlib import Path
from typing import Any

from tools.app_log import AppLog
from tools.vad_training.evolution_run_folder import EvolutionRunFolder


class ProcessEnd:
    """Ends the process that writes the status of a run. What the run has saved stays.

    A number of a process can be given to another program later. So the program must be a Python
    that is older than the status, and never this one.
    """

    AT_WORK: tuple[str, ...] = ("running", "paused")
    RIGHTS: int = 0x0001 | 0x1000 | 0x00100000  # Windows: end it, ask about it, wait for it
    WAIT_MS: int = 3000
    TICKS: float = 1e7  # Windows counts time in these per second, from the year 1601
    EPOCH: float = 11644473600.0  # seconds from 1601 to 1970
    LONGEST_PATH: int = 1024

    @staticmethod
    def s_End(folder: Path, reason: str) -> bool:
        """End the training in a folder or in a part of it, and mark it as stopped.

        When its process cannot be ended it is told to stop, which it does after its generation.
        """
        try:
            links = [EvolutionRunFolder(path.parent) for path in (
                folder / EvolutionRunFolder.STATUS, *folder.glob(f"*/{EvolutionRunFolder.STATUS}"))]
            known = [(link, status) for link, status in (
                (link, link.m_read_status()) for link in links
            ) if status.get("state") in ProcessEnd.AT_WORK]
            ended = {int(status.get("pid") or 0) for _, status in known if ProcessEnd.s_Kill(
                int(status.get("pid") or 0), float(status.get("updated") or 0.0))}
            for link, status in known:  # the parts of a step have the same process
                if int(status.get("pid") or 0) in ended:
                    link.m_write_status(state="stopped", stopped_by=reason)
                else:
                    link.m_send_command(link.STOP, reason)
            return bool(ended)
        except (OSError, TypeError, ValueError) as exc:
            return AppLog.s_Expected(exc, False)
        finally:
            pass

    @staticmethod
    def s_Tell(folder: Path, command: str, reason: str) -> bool:
        """Send a command to whatever part of a step is at work."""
        try:
            for path in (folder, *(file.parent for file in folder.glob(
                f"*/{EvolutionRunFolder.STATUS}"
            ))):
                link = EvolutionRunFolder(path)
                state = link.m_read_status().get("state")
                if state in ProcessEnd.AT_WORK or (path == folder and state != "finished"):
                    link.m_send_command(command, reason)
            return True
        except OSError as exc:
            return AppLog.s_Expected(exc, False)
        finally:
            pass

    @staticmethod
    def s_Kill(number: int, seen: float) -> bool:
        """End a Python process that was there at a time; False when there is none."""
        system: Any = getattr(ctypes, "windll", None)
        handle = None
        try:
            if system is None or number in (0, os.getpid(), os.getppid()):
                return False
            system.kernel32.OpenProcess.restype = wintypes.HANDLE
            handle = system.kernel32.OpenProcess(ProcessEnd.RIGHTS, False, number)
            if not handle or not ProcessEnd.s_IsOurs(system.kernel32, handle, seen):
                return False
            link = wintypes.HANDLE(handle)
            if not system.kernel32.TerminateProcess(link, 1):
                return False
            return system.kernel32.WaitForSingleObject(link, ProcessEnd.WAIT_MS) == 0
        except OSError as exc:
            return AppLog.s_Expected(exc, False)
        finally:
            if handle:
                system.kernel32.CloseHandle(wintypes.HANDLE(handle))

    @staticmethod
    def s_IsOurs(kernel: Any, handle: Any, seen: float) -> bool:
        """Return whether a process is a Python that began before a time."""
        try:
            link, size = wintypes.HANDLE(handle), wintypes.DWORD(ProcessEnd.LONGEST_PATH)
            name = ctypes.create_unicode_buffer(ProcessEnd.LONGEST_PATH)
            times = [wintypes.FILETIME() for _ in range(4)]  # begun, ended, and two of work
            if not kernel.QueryFullProcessImageNameW(link, 0, name, ctypes.byref(size)) or (
                not kernel.GetProcessTimes(link, *(ctypes.byref(time) for time in times))
            ):
                return False
            ticks = (times[0].dwHighDateTime << 32) + times[0].dwLowDateTime
            begun = ticks / ProcessEnd.TICKS - ProcessEnd.EPOCH
            return Path(name.value).stem.lower() == Path(sys.executable).stem.lower() and (
                begun <= seen)
        except (AttributeError, OSError) as exc:
            return AppLog.s_Expected(exc, False)
        finally:
            pass
