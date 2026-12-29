"""Puts the saved settings into the running parts when the app starts."""

from src.app.console_notice import ConsoleNotice
from src.app.launcher_constants import LauncherConstants
from src.config import (
    PipelineStateStoreService,
    SettingsRuntimeHydrator,
    SettingsSaving,
    StateStoreJsonKeys,
)
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult


class SavedSettingsApplier:
    """Applies the saved document, removes its unusable values and keeps the warnings."""

    def __init__(
        self, state_store: PipelineStateStoreService, hydrator: SettingsRuntimeHydrator
    ) -> None:
        """state_store must already be initialized."""
        try:
            self.__m_state_store: PipelineStateStoreService = state_store
            self.__m_hydrator: SettingsRuntimeHydrator = hydrator
        except Exception as exc:
            raise RuntimeError("Failed to initialize SavedSettingsApplier") from exc
        finally:
            pass

    def __m_report(self, problem: str) -> bool:
        """Show a problem on the page and write it to the log; the app starts all the same."""
        try:
            return self.__m_state_store.m_add_warning(problem) and ConsoleNotice.s_Problem(problem)
        except Exception:
            return False
        finally:
            pass

    def m_apply(self) -> ServiceResult[int]:
        """Apply, clean and store the document; data is the number of values removed.

        Settings that could not be applied or stored become a warning, not a failed start.
        """
        try:
            saved_doc = self.__m_state_store.m_get_document_snapshot()
            hyd_res = self.__m_hydrator.m_hydrate_runtime(saved_doc)
            if hyd_res.m_is_err():
                self.__m_report(hyd_res.m_get_message())
            cleaned_doc, removed = self.__m_hydrator.m_strip_invalid_params(saved_doc)
            is_rewired = is_wiring_lost = False
            if hyd_res.m_is_ok():
                live_doc = self.__m_hydrator.m_take_live_wiring(cleaned_doc)
                is_rewired = live_doc is not cleaned_doc  # the page must show what runs
                is_wiring_lost = live_doc.m_get_edges() != cleaned_doc.m_get_edges()
                cleaned_doc = live_doc
            if removed or is_wiring_lost:
                kept = self.__m_state_store.m_keep_before_repair()
                if kept:
                    self.__m_report(kept)
            if removed or is_rewired:  # a bad value left in would make every later full save fail
                stored = self.__m_state_store.m_store_document(
                    cleaned_doc, SettingsSaving.NOW_OR_NEXT
                )
                if stored.m_is_err():
                    reason = stored.m_get_message()
                    self.__m_report(f"{LauncherConstants.MSG_SETTINGS_NOT_REPAIRED}: {reason}")
            hyd_data = hyd_res.m_get_data()
            if isinstance(hyd_data, dict):
                raw_warnings = hyd_data.get(StateStoreJsonKeys.WARNINGS)
                if isinstance(raw_warnings, list):
                    for warn in raw_warnings:
                        self.__m_state_store.m_add_warning(str(warn))
            return ServiceResult.s_Ok(removed)
        except Exception as exc:
            return LoggedFailure.s_Unexpected(exc, RuntimeEventCategory.SETTINGS)
        finally:
            pass
