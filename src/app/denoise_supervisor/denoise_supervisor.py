"""Watches the denoise node while the app runs: game-start warning and model-change restarts."""

import time

from src.app.app_restart_constants import AppRestartConstants
from src.app.app_restart_service import AppRestartService
from src.app.application_launcher import ApplicationLauncher
from src.app.game_warning_actions import GameWarningActions
from src.app.game_warning_constants import GameWarningConstants
from src.app.game_warning_policy import GameWarningPolicy
from src.app.game_warning_service import GameWarningService
from src.app.game_warning_window import GameWarningWindow
from src.app.running_game_detector import RunningGameDetector
from src.common import PeriodicWorker
from src.diagnostics import RuntimeLog
from src.dsp_core import AudioNode, IDenoiseStatusSource, IFixedModelNode, NodeIds
from src.dsp_nodes.denoise import DenoiseEngineId, DenoiseParamKeys


class DenoiseSupervisor:
    """One thread, one look every POLL_INTERVAL_S.

    The thread is not a daemon: during a restart the main thread ends first, and the process
    must live until the new one has started.
    """

    NODE_ID: str = NodeIds.DENOISE
    RESTART_PARAM_KEYS: tuple[str, str] = (DenoiseParamKeys.MODEL, DenoiseParamKeys.DEVICE)

    def __init__(
        self,
        launcher: ApplicationLauncher,
        can_restart: bool = True,
        restart: AppRestartService | None = None,
        warning: GameWarningService | None = None,
        actions: GameWarningActions | None = None,
    ) -> None:
        """can_restart is False when settings are not saved: a restart would lose the choice."""
        try:
            self.__m_launcher: ApplicationLauncher = launcher
            self.__m_can_restart: bool = can_restart
            self.__m_restart: AppRestartService = restart or AppRestartService(
                save=self.__m_save,
                stop=lambda: launcher.m_stop().m_is_ok(),
                launch=AppRestartService.s_Launch,
                leave=self.m_stop,
            )
            buttons = actions or GameWarningActions(launcher)
            self.__m_warning: GameWarningService = warning or GameWarningService(
                detector=RunningGameDetector(),
                policy=GameWarningPolicy(),
                window=GameWarningWindow(),
                get_engine=buttons.m_get_engine_beside_games,
                is_warning_enabled=buttons.m_is_warning_enabled,
                disable_warning=buttons.m_disable_warning,
                use_smaller_model=buttons.m_use_smaller_model,
            )
            self.__m_thread: PeriodicWorker = PeriodicWorker(
                AppRestartConstants.SUPERVISOR_THREAD_NAME,
                GameWarningConstants.POLL_INTERVAL_S,
                self.__m_tick_when_running,
                is_daemon=False,
            )
            self.__m_refused: tuple[object, ...] | None = None
            self.__m_refusal: str = ""  # why the refused choice could not restart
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

    def __m_tick_when_running(self) -> bool:
        """Thread step: look only while the app runs."""
        try:
            return self.__m_launcher.m_is_running() and self.m_tick()
        except Exception:
            return False
        finally:
            pass

    def m_tick(self) -> bool:
        """Look once for a game start and a model change; True when the app restarted."""
        try:
            self.__m_watch_game()
            return self.__m_restart_for_new_choice()
        except Exception:
            return False
        finally:
            pass

    def __m_watch_game(self) -> bool:
        """Look for a game once a model runs; True when a warning opened."""
        try:
            if self.__m_get_engine_id() is None:
                return False  # looking now would miss the game start later
            return self.__m_warning.m_tick()
        except Exception:
            return False
        finally:
            pass

    def __m_restart_for_new_choice(self) -> bool:
        """Restart once when the saved model or device needs it; True when the app restarted."""
        try:
            choice = self.__m_get_pending_choice()
            if choice is None:
                self.__m_report_problem("")
                return False
            if not self.__m_can_restart:
                self.__m_report_problem(AppRestartConstants.MSG_NOT_SAVING)
                return False
            if choice == self.__m_refused:
                self.__m_report_problem(self.__m_refusal)
                return False
            started = time.monotonic()
            result = self.__m_restart.m_request_restart(AppRestartConstants.REASON)
            if result.m_is_err():
                self.__m_refused = choice  # one attempt per choice
                self.__m_refusal = result.m_get_message()
                RuntimeLog.s_Error(self.__m_refusal)
                self.__m_report_problem(self.__m_refusal)
                return False
            took = time.monotonic() - started
            RuntimeLog.s_Info(f"{result.m_get_message()} ({took:.1f} s)")
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_report_problem(self, message: str) -> bool:
        """Put the reason into the node status, where the panel reads it."""
        try:
            node = self.__m_get_node()
            if not isinstance(node, IDenoiseStatusSource):
                return False
            return node.m_set_restart_problem(message)
        except Exception:
            return False
        finally:
            pass

    def __m_get_node(self) -> AudioNode | None:
        """Return the live denoise node."""
        try:
            return self.__m_launcher.m_get_graph().m_get_node(self.NODE_ID).m_get_data()
        except Exception:
            return None
        finally:
            pass

    def __m_get_engine_id(self) -> DenoiseEngineId | None:
        """Return the model that runs."""
        try:
            node = self.__m_get_node()
            engine = node.m_get_engine_id() if isinstance(node, IFixedModelNode) else None
            return engine if isinstance(engine, DenoiseEngineId) else None
        except Exception:
            return None
        finally:
            pass

    def __m_get_pending_choice(self) -> tuple[object, ...] | None:
        """Return the saved model and device when they need a restart.

        An open settings popup previews its choice on the live node; only a saved one counts.
        """
        try:
            node = self.__m_get_node()
            if not isinstance(node, IFixedModelNode):
                return None
            document = self.__m_launcher.m_get_state_store().m_get_document_snapshot()
            settings = document.m_get_nodes().get(self.NODE_ID)
            if settings is None:
                return None
            saved = settings.m_get_params()
            live = node.m_get_all_parameters() if isinstance(node, AudioNode) else {}
            model, device = (saved.get(key, live.get(key)) for key in self.RESTART_PARAM_KEYS)
            needed = node.m_is_restart_required(str(model), str(device))
            return (model, device) if needed else None
        except Exception:
            return None
        finally:
            pass

    def __m_save(self) -> bool:
        """Write the settings; without them the new process would load the old model."""
        try:
            saved = self.__m_launcher.m_get_state_store().m_flush_now().m_is_ok()
            return saved and AppRestartService.s_CanLaunch()
        except Exception:
            return False
        finally:
            pass
