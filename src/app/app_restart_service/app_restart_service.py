"""Restarts the whole app: save, stop, start again, leave."""

import os
import subprocess
import sys
import threading
from collections.abc import Callable
from pathlib import Path

from src.app.app_restart_constants import AppRestartConstants
from src.diagnostics import LoggedFailure, RuntimeEventCategory, RuntimeLog
from src.dsp_core import ServiceResult, StatusCode


class AppRestartService:
    """Runs the four steps once, in order.

    A process that cannot start a copy of itself or a failed save keeps this app. A failed launch
    comes after the stop, so the app is closed then and the message says so.
    """

    def __init__(
        self,
        save: Callable[[], bool],
        stop: Callable[[], bool],
        launch: Callable[[], bool],
        leave: Callable[[], bool],
        can_launch: Callable[[], bool] | None = None,
        is_closing: Callable[[], bool] = lambda: False,
    ) -> None:
        """stop frees the sound device and the port before launch starts the new process.

        can_launch is asked before anything changes; by default it is s_CanLaunch. is_closing is
        asked before the launch: whoever pressed Ctrl+C meanwhile wants no new process.
        """
        try:
            self.__m_can_launch: Callable[[], bool] = can_launch or AppRestartService.s_CanLaunch
            self.__m_is_closing: Callable[[], bool] = is_closing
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
        """Restart now; blocks until the new process runs. Data is False when it stays closed."""
        if not self.__m_lock.acquire(blocking=False):
            return ServiceResult.s_Err(AppRestartConstants.MSG_BUSY, StatusCode.ERROR)
        try:
            if self.__m_done:
                return ServiceResult.s_Err(AppRestartConstants.MSG_BUSY, StatusCode.ERROR)
            if not self.__m_can_launch():
                return ServiceResult.s_Err(
                    AppRestartConstants.MSG_CANNOT_LAUNCH, StatusCode.ERROR
                )
            if not self.__m_save():
                return ServiceResult.s_Err(AppRestartConstants.MSG_NOT_SAVED, StatusCode.ERROR)
            if not self.__m_stop():
                RuntimeLog.s_Error(AppRestartConstants.MSG_NOT_STOPPED)
            if self.__m_is_closing():
                self.__m_done = True
                self.__m_leave()
                return ServiceResult.s_Ok(False, AppRestartConstants.MSG_CLOSED_INSTEAD)
            if not self.__m_launch():
                return ServiceResult.s_Err(AppRestartConstants.MSG_NOT_LAUNCHED, StatusCode.ERROR)
            self.__m_done = True
            self.__m_leave()
            return ServiceResult.s_Ok(True, f"Restarted: {reason}")
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.LIFECYCLE)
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
            RuntimeLog.s_Flush()  # off Windows nothing of this process runs afterwards
            for _ in range(AppRestartConstants.LAUNCH_ATTEMPTS):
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
