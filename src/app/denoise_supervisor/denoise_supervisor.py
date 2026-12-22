"""Watches the denoise node while the app runs: game-start warning and model-change restarts."""

import sys
import threading
import time

from src import AppMetadata
from src.app.app_restart_service import AppRestartService
from src.app.application_launcher import ApplicationLauncher
from src.app.game_warning_constants import GameWarningConstants
from src.app.game_warning_policy import GameWarningPolicy
from src.app.game_warning_service import GameWarningService
from src.app.game_warning_window import GameWarningWindow
from src.app.running_game_detector import RunningGameDetector
from src.config import SettingsJsonKeys
from src.dsp_core import AudioNode, IFixedModelNode
from src.dsp_inference import InferenceConstants, ModelAssetCatalog, ModelAssetLocator
from src.dsp_nodes.denoise import DenoiseEngineId, DenoiseParamKeys


class DenoiseSupervisor:
    """One thread, one look every two seconds.

    The thread is not a daemon: during a restart the main thread ends first, and the process
    must live until the new one has started.
    """

    NODE_ID: str = "denoise"
    THREAD_NAME: str = "denoise-supervisor"
    REASON: str = "denoise model changed"
    CHOICES: tuple[str, str] = (DenoiseParamKeys.MODEL, DenoiseParamKeys.DEVICE)

    def __init__(
        self,
        launcher: ApplicationLauncher,
        can_restart: bool = True,
        restart: AppRestartService | None = None,
        warning: GameWarningService | None = None,
        models: ModelAssetLocator | None = None,
    ) -> None:
        """can_restart is False when settings are not saved: a restart would lose the choice."""
        try:
            self.__m_launcher: ApplicationLauncher = launcher
            self.__m_can_restart: bool = can_restart
            self.__m_models: ModelAssetLocator = models or ModelAssetLocator()
            self.__m_restart: AppRestartService = restart or AppRestartService(
                save=self.__m_save,
                stop=lambda: launcher.m_stop().m_is_ok(),
                launch=AppRestartService.s_Launch,
                leave=self.m_stop,
            )
            self.__m_warning: GameWarningService = warning or GameWarningService(
                detector=RunningGameDetector(),
                policy=GameWarningPolicy(),
                window=GameWarningWindow(),
                engine=self.__m_get_engine_beside_games,
                enabled=self.__m_is_warning_enabled,
                disable_warning=self.m_disable_warning,
                use_smaller_model=self.m_use_smaller_model,
            )
            self.__m_stop: threading.Event = threading.Event()
            self.__m_refused: tuple[object, ...] | None = None
        except Exception as exc:
            raise RuntimeError("Failed to initialize DenoiseSupervisor") from exc
        finally:
            pass

    def m_start(self) -> bool:
        """Start watching; the thread waits until the app has started."""
        try:
            threading.Thread(target=self.__m_run, name=self.THREAD_NAME, daemon=False).start()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_stop(self) -> bool:
        """End the thread after its current step; never waits, a restart may be running."""
        try:
            self.__m_stop.set()
            self.__m_warning.m_close()
            return True
        except Exception:
            return False
        finally:
            pass

    def __m_run(self) -> bool:
        """Thread body."""
        try:
            while not self.__m_stop.wait(GameWarningConstants.POLL_INTERVAL_S):
                if self.__m_launcher.m_is_running():
                    self.m_tick()
            return True
        except Exception:
            return False
        finally:
            pass

    def m_tick(self) -> bool:
        """Look once; True when the app restarted."""
        try:
            if self.__m_get_engine_id() is not None:
                self.__m_warning.m_tick()  # before that, a game start would be missed
            choice = self.__m_get_pending_choice()
            if choice is None or choice == self.__m_refused:
                return False
            started = time.monotonic()
            result = self.__m_restart.m_request_restart(self.REASON)
            if result.m_is_err():
                self.__m_refused = choice  # one attempt per choice
                print(f"[{AppMetadata.NAME}] {result.m_get_message()}", file=sys.stderr)
                return False
            took = time.monotonic() - started
            print(f"[{AppMetadata.NAME}] {result.m_get_message()} ({took:.1f} s)")
            return True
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

    def __m_get_engine_beside_games(self) -> DenoiseEngineId | None:
        """Return the model only while it shares the graphics card with games."""
        try:
            node = self.__m_get_node()
            if not isinstance(node, IFixedModelNode) or not node.m_is_on_game_card():
                return None
            return self.__m_get_engine_id()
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
            if not self.__m_can_restart or not isinstance(node, IFixedModelNode):
                return None
            document = self.__m_launcher.m_get_state_store().m_get_document_snapshot()
            settings = document.m_get_nodes().get(self.NODE_ID)
            if settings is None:
                return None
            saved = settings.m_get_params()
            live = node.m_get_all_parameters() if isinstance(node, AudioNode) else {}
            choice = tuple(saved.get(key, live.get(key)) for key in self.CHOICES)
            needed = node.m_is_restart_required(str(choice[0]), str(choice[1]))
            return choice if needed else None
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

    def __m_is_warning_enabled(self) -> bool:
        """Return the global setting."""
        try:
            document = self.__m_launcher.m_get_state_store().m_get_document_snapshot()
            return document.m_get_global_settings().m_is_game_warning_enabled()
        except Exception:
            return False
        finally:
            pass

    def m_disable_warning(self) -> bool:
        """Store "Don't warn me again"."""
        try:
            store = self.__m_launcher.m_get_state_store()
            return store.m_update_global_settings({SettingsJsonKeys.GAME_WARNING: False}).m_is_ok()
        except Exception:
            return False
        finally:
            pass

    def m_use_smaller_model(self) -> bool:
        """Save FastEnhancer-S, or the processor without it; the next look restarts the app."""
        try:
            store = self.__m_launcher.m_get_state_store()
            spec = ModelAssetCatalog.s_Get(InferenceConstants.ID_FASTENHANCER_S).m_get_data()
            small = spec is not None and self.__m_models.m_resolve(spec).m_is_ok()
            smaller: dict[str, object] = {DenoiseParamKeys.MODEL: DenoiseEngineId.AUTO.value}
            if small:
                smaller[DenoiseParamKeys.MODEL] = DenoiseEngineId.FASTENHANCER_S.value
            else:
                smaller[DenoiseParamKeys.DEVICE] = InferenceConstants.KEY_PROCESSOR
            return store.m_update_node_settings(self.NODE_ID, params=smaller).m_is_ok()
        except Exception:
            return False
        finally:
            pass
