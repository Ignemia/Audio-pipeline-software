"""Saves what a calibration measured once it is finished."""

import threading

from src.api.calibration_saver_constants import CalibrationSaverConstants
from src.common import PeriodicWorker
from src.config import ISettingsDocumentStore, SettingsDocumentEditor, SettingsSaving
from src.diagnostics import LoggedFailure, RuntimeEventCategory, RuntimeLog
from src.dsp_core import ICalibratable, ServiceResult


class CalibrationSaver:
    """Looks for the result in the background, so it is saved although no page asks for it.

    The node uses the measured values at once; only the settings file waits for this.
    """

    def __init__(self, state_store: ISettingsDocumentStore) -> None:
        """Nothing runs before m_watch."""
        try:
            self.__m_state_store: ISettingsDocumentStore = state_store
            self.__m_lock: threading.Lock = threading.Lock()
            self.__m_node_id: str = ""
            self.__m_node: ICalibratable | None = None
            self.__m_idle_checks: int = 0
            self.__m_worker: PeriodicWorker = PeriodicWorker(
                CalibrationSaverConstants.THREAD_NAME,
                CalibrationSaverConstants.CHECK_INTERVAL_S,
                self.__m_check,
            )
        except Exception as exc:
            raise RuntimeError("Failed to initialize CalibrationSaver") from exc
        finally:
            pass

    def m_watch(self, node_id: str, node: ICalibratable) -> ServiceResult[bool]:
        """Save the result of the calibration that this node has just started."""
        try:
            with self.__m_lock:
                self.__m_node_id = node_id
                self.__m_node = node
                self.__m_idle_checks = 0
                return self.__m_worker.m_start()
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.API, data=False)
        finally:
            pass

    def __m_check(self) -> bool:
        """Save a result and end; end also when the node was reset and measures no more.

        No settings change comes between taking the result and saving it. An import that was
        first has reset the node, so there is no result left to write over its values.
        """
        try:
            with self.__m_state_store.m_hold_changes(), self.__m_lock:
                node = self.__m_node
                if node is None:
                    return self.__m_worker.m_request_stop()
                is_measuring = node.m_is_calibrating()
                result = node.m_consume_calibration_result()
                if result is not None:
                    self.__m_worker.m_request_stop()
                    return self.__m_save(dict(result.m_get_params()))
                self.__m_idle_checks = 0 if is_measuring else self.__m_idle_checks + 1
                if self.__m_idle_checks >= CalibrationSaverConstants.IDLE_CHECKS:
                    self.__m_worker.m_request_stop()
                return False
        except Exception:
            raise
        finally:
            pass

    def __m_save(self, params: dict[str, object]) -> bool:
        """Write the measured values into the settings of the node; a failure is logged."""
        try:
            saved = self.__m_state_store.m_update_document(
                lambda document: SettingsDocumentEditor.s_ChangeNode(
                    document, node_id=self.__m_node_id, params=params
                ),
                SettingsSaving.NOW_OR_NEXT,
            )
            if saved.m_is_err():
                RuntimeLog.s_Error(
                    CalibrationSaverConstants.MSG_NOT_SAVED,
                    RuntimeEventCategory.NODE,
                    reason=saved.m_get_message(),
                )
            return saved.m_is_ok()
        except Exception:
            raise
        finally:
            pass
