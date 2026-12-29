"""Restarts the app when the saved denoise model or device needs it."""

import time
from collections.abc import Callable

from src.app.app_restart_constants import AppRestartConstants
from src.app.app_restart_service import AppRestartService
from src.app.console_notice import ConsoleNotice
from src.app.denoise_node_lookup import DenoiseNodeLookup
from src.config import ISettingsReader
from src.diagnostics import FirstErrorLog, LoggedFailure, RuntimeEventCategory, RuntimeLog
from src.dsp_core import AudioNode, NodeIds, ServiceResult
from src.dsp_graph import INodeGraphView
from src.dsp_nodes.denoise import DenoiseParamKeys


class ModelChangeRestarter:
    """One restart attempt per pending choice; why it failed goes to the node status."""

    NODE_ID: str = NodeIds.DENOISE
    RESTART_PARAM_KEYS: tuple[str, str] = (DenoiseParamKeys.MODEL, DenoiseParamKeys.DEVICE)

    def __init__(
        self,
        graph: INodeGraphView,
        state_store: ISettingsReader,
        restart: AppRestartService,
        can_restart: bool = True,
        get_busy_reason: Callable[[], str] = lambda: "",
    ) -> None:
        """can_restart is False when settings are not saved: a restart would lose the choice.

        While get_busy_reason returns a text, the restart waits: it would cut something off.
        """
        try:
            self.__m_nodes: DenoiseNodeLookup = DenoiseNodeLookup(graph)
            self.__m_store: ISettingsReader = state_store
            self.__m_restart: AppRestartService = restart
            self.__m_can_restart: bool = can_restart
            self.__m_get_busy_reason: Callable[[], str] = get_busy_reason
            self.__m_errors: FirstErrorLog = FirstErrorLog(RuntimeEventCategory.LIFECYCLE)
            self.__m_refused: tuple[object, ...] | None = None
            self.__m_refusal: str = ""  # why the refused choice could not restart
            self.__m_shown: str = ""  # the reason in the node status
        except Exception as exc:
            raise RuntimeError("Failed to initialize ModelChangeRestarter") from exc
        finally:
            pass

    def m_restart_for_new_choice(self) -> bool:
        """Restart once when the saved model or device needs it; True when the app restarted."""
        try:
            pending = self.__m_get_pending_choice()
            if pending.m_is_err():
                self.__m_explain_unread_choice()
                return False
            choice = pending.m_get_data()
            if choice is None:
                self.__m_refused = None  # choosing the same again is a new attempt
                self.__m_report_problem("")
                return False
            if not self.__m_can_restart:
                self.__m_report_problem(AppRestartConstants.MSG_NOT_SAVING)
                return False
            if choice == self.__m_refused:
                self.__m_report_problem(self.__m_refusal)
                return False
            busy_reason = self.__m_get_busy_reason()
            if busy_reason:
                self.__m_report_problem(busy_reason)
                return False
            started = time.monotonic()
            result = self.__m_restart.m_request_restart(AppRestartConstants.REASON)
            if result.m_is_err():
                self.__m_refused = choice  # one attempt per choice
                self.__m_refusal = result.m_get_message()
                ConsoleNotice.s_Problem(self.__m_refusal)
                self.__m_report_problem(self.__m_refusal)
                return False
            took = time.monotonic() - started
            RuntimeLog.s_Info(f"{result.m_get_message()} ({took:.1f} s)")
            return True
        except Exception as exc:
            self.__m_errors.m_report("The restart for a new denoise model failed", exc)
            return False
        finally:
            pass

    def __m_report_problem(self, message: str) -> bool:
        """Put the reason into the node status, where the panel reads it."""
        try:
            node = self.__m_nodes.m_get_status_source()
            if node is None:
                return False
            self.__m_shown = message
            return node.m_set_restart_problem(message)
        except Exception as exc:
            self.__m_errors.m_report("The restart problem could not be shown", exc)
            return False
        finally:
            pass

    def __m_explain_unread_choice(self) -> bool:
        """Keep the shown reason; without one, say why a restart that is needed does not come."""
        try:
            node = self.__m_nodes.m_get_fixed_model_node()
            if self.__m_shown or node is None or not node.m_is_restart_required():
                return False
            return self.__m_report_problem(AppRestartConstants.MSG_CHOICE_UNREADABLE)
        except Exception as exc:
            self.__m_errors.m_report("The restart problem could not be shown", exc)
            return False
        finally:
            pass

    def __m_get_pending_choice(self) -> ServiceResult[tuple[object, ...] | None]:
        """Return the saved model and device when they need a restart, else None.

        An open settings popup previews its choice on the live node; only a saved one counts.
        An error means that the choice could not be read, so nothing is known about it.
        """
        try:
            node = self.__m_nodes.m_get_fixed_model_node()
            if node is None:
                return ServiceResult.s_Ok(None)
            document = self.__m_store.m_get_document_snapshot()
            settings = document.m_get_nodes().get(self.NODE_ID)
            if settings is None:
                return ServiceResult.s_Ok(None)
            saved = settings.m_get_params()
            live = node.m_get_all_parameters() if isinstance(node, AudioNode) else {}
            model, device = (saved.get(key, live.get(key)) for key in self.RESTART_PARAM_KEYS)
            needed = node.m_is_restart_required(str(model), str(device))
            return ServiceResult.s_Ok((model, device) if needed else None)
        except Exception as exc:
            self.__m_errors.m_report("The saved denoise choice could not be read", exc)
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.LIFECYCLE)
        finally:
            pass
