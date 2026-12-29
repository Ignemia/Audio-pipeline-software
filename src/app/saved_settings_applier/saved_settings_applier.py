"""Puts the saved settings into the running parts when the app starts."""

from src.config import PipelineStateStoreService, SettingsRuntimeHydrator, StateStoreJsonKeys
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

    def m_apply(self) -> ServiceResult[int]:
        """Apply, clean and store the document; data is the number of values removed."""
        try:
            saved_doc = self.__m_state_store.m_get_document_snapshot()
            hyd_res = self.__m_hydrator.m_hydrate_runtime(saved_doc)
            cleaned_doc, removed = self.__m_hydrator.m_strip_invalid_params(saved_doc)
            is_rewired = False
            if hyd_res.m_is_ok():
                live_doc = self.__m_hydrator.m_take_live_wiring(cleaned_doc)
                is_rewired = live_doc is not cleaned_doc  # the page must show what runs
                cleaned_doc = live_doc
            if removed or is_rewired:  # a bad value left in would make every later full save fail
                self.__m_state_store.m_store_document(cleaned_doc)
            hyd_data = hyd_res.m_get_data()
            if isinstance(hyd_data, dict):
                raw_warnings = hyd_data.get(StateStoreJsonKeys.WARNINGS)
                if isinstance(raw_warnings, list):
                    for warn in raw_warnings:
                        self.__m_state_store.m_add_warning(str(warn))
            return ServiceResult.s_Ok(removed)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc))
        finally:
            pass
