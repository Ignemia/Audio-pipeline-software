"""Restarts the whole app: save, stop, start again, leave."""

import os
import subprocess
import sys
import threading
from collections.abc import Callable
from pathlib import Path

from src.diagnostics import RuntimeLog
from src.dsp_core import ServiceResult, StatusCode


class AppRestartService:
    """Runs the four steps once, in order.

    A failed save keeps this app. A failed launch comes after the stop, so the app is closed then
    and the message says so.
    """

    LAUNCH_ATTEMPTS: int = 3
    MSG_BUSY: str = "The app is already restarting"
    MSG_NOT_SAVED: str = "The app did not restart because the settings could not be saved"
    MSG_NOT_LAUNCHED: str = "The app closed but could not start again. Please start it yourself"
    MSG_NOT_STOPPED: str = "The app did not stop cleanly before the restart"

    def __init__(
        self,
        save: Callable[[], bool],
        stop: Callable[[], bool],
        launch: Callable[[], bool],
        leave: Callable[[], bool],
    ) -> None:
        """stop frees the sound device and the port before launch starts the new process."""
        try:
            self.__m_save: Callable[[], bool] = save
            self.__m_stop: Callable[[], bool] = stop
            self.__m_launch: Callable[[], bool] = launch
            self.__m_leave: Callable[[], bool] = leave
            self.__m_lock: threading.Lock = threading.Lock()
            self.__m_done: bool = False
        except Exception as exc:
            raise RuntimeError("Failed to initialize AppRestartService") from exc
        finally:
            pass

    def m_request_restart(self, reason: str) -> ServiceResult[bool]:
        """Restart now; blocks until the new process runs."""
        if not self.__m_lock.acquire(blocking=False):
            return ServiceResult.s_Err(self.MSG_BUSY, StatusCode.ERROR)
        try:
            if self.__m_done:
                return ServiceResult.s_Err(self.MSG_BUSY, StatusCode.ERROR)
            if not self.__m_save():
                return ServiceResult.s_Err(self.MSG_NOT_SAVED, StatusCode.ERROR)
            if not self.__m_stop():
                RuntimeLog.s_Error(self.MSG_NOT_STOPPED)
            if not self.__m_launch():
                return ServiceResult.s_Err(self.MSG_NOT_LAUNCHED, StatusCode.ERROR)
            self.__m_done = True
            self.__m_leave()
            return ServiceResult.s_Ok(True, f"Restarted: {reason}")
        except Exception as exc:
            return ServiceResult.s_Err(f"Restart failed: {exc}", StatusCode.ERROR)
        finally:
            self.__m_lock.release()

    @staticmethod
    def s_CanLaunch() -> bool:
        """Return True when this process can start a copy of itself."""
        try:
            return len(sys.orig_argv) > 1 and Path(sys.executable).is_file()
        except Exception:
            return False
        finally:
            pass

    @staticmethod
    def s_Launch() -> bool:
        """Start the same command line again, writing to the same console or log files.

        Off Windows this process is replaced and the call does not return: a container ends with
        its first process, and a terminal keeps Ctrl+C for the process it started.
        """
        try:
            command = [sys.executable, *sys.orig_argv[1:]]
            for _ in range(AppRestartService.LAUNCH_ATTEMPTS):
                try:
                    if sys.platform != "win32":
                        sys.stdout.flush()
                        sys.stderr.flush()
                        os.execv(sys.executable, command)  # noqa: S606
                    subprocess.Popen(
                        command,
                        stdin=subprocess.DEVNULL,
                        stdout=sys.stdout,
                        stderr=sys.stderr,
                    )
                    return True
                except OSError as exc:
                    RuntimeLog.s_Error("Restart attempt failed", exc=exc)
            return False
        except Exception:
            return False
        finally:
            pass
