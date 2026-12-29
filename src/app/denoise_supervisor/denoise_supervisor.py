"""Watches the denoise node while the app runs: game-start warning and model-change restarts."""

from collections.abc import Callable

from src.app.app_restart_constants import AppRestartConstants
from src.app.denoise_node_lookup import DenoiseNodeLookup
from src.app.game_warning_constants import GameWarningConstants
from src.app.game_warning_service import GameWarningService
from src.app.model_change_restarter import ModelChangeRestarter
from src.common import PeriodicWorker
from src.diagnostics import FirstErrorLog, RuntimeEventCategory


class DenoiseSupervisor:
    """One thread, one look every POLL_INTERVAL_S.

    The thread is not a daemon: during a restart the main thread ends first, and the process
    must live until the new one has started.
    """

    def __init__(
        self,
        nodes: DenoiseNodeLookup,
        restarter: ModelChangeRestarter,
        warning: GameWarningService,
        is_running: Callable[[], bool],
    ) -> None:
        """is_running says whether the app is up; only then does the thread look."""
        try:
            self.__m_nodes: DenoiseNodeLookup = nodes
            self.__m_restarter: ModelChangeRestarter = restarter
            self.__m_warning: GameWarningService = warning
            self.__m_is_running: Callable[[], bool] = is_running
            self.__m_errors: FirstErrorLog = FirstErrorLog(RuntimeEventCategory.LIFECYCLE)
            self.__m_thread: PeriodicWorker = PeriodicWorker(
                AppRestartConstants.SUPERVISOR_THREAD_NAME,
                GameWarningConstants.POLL_INTERVAL_S,
                self.__m_tick_when_running,
                is_daemon=False,
            )
        except Exception as exc:
            raise RuntimeError("Failed to initialize DenoiseSupervisor") from exc
        finally:
            pass

    def m_start(self) -> bool:
        """Start watching; the thread waits until the app has started."""
        try:
            return self.__m_thread.m_start().m_is_ok()
        except Exception:
            return False
        finally:
            pass

    def m_stop(self) -> bool:
        """End the thread after its current step; never waits, a restart may be running."""
        try:
            self.__m_thread.m_request_stop()
            self.__m_warning.m_close()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_wait_until_ended(self) -> bool:
        """Main thread: wait for the thread's last step in short waits, so Ctrl+C still counts."""
        try:
            while self.__m_thread.m_is_running():
                self.__m_thread.m_stop(AppRestartConstants.SUPERVISOR_WAIT_STEP_S)
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_tick_when_running(self) -> bool:
        """Thread step: look only while the app runs."""
        try:
            return self.__m_is_running() and self.m_tick()
        except Exception:
            return False
        finally:
            pass

    def m_tick(self) -> bool:
        """Look once for a game start and a model change; True when the app restarted."""
        try:
            self.__m_watch_game()
            return self.__m_restarter.m_restart_for_new_choice()
        except Exception as exc:
            self.__m_errors.m_report("The denoise supervisor failed to look", exc)
            return False
        finally:
            pass

    def __m_watch_game(self) -> bool:
        """Look for a game once a model runs; True when a warning opened."""
        try:
            if self.__m_nodes.m_get_engine_id() is None:
                return False  # looking now would miss the game start later
            return self.__m_warning.m_tick()
        except Exception as exc:
            self.__m_errors.m_report("Looking for a running game failed", exc)
            return False
        finally:
            pass
