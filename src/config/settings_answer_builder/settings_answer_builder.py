"""The fields every answer about saved settings has in common."""

from src.config.pipeline_state_store_service import PipelineStateStoreService
from src.config.state_store_json_keys import StateStoreJsonKeys
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_core import ServiceResult


class SettingsAnswerBuilder:
    """Puts settings answers together, so every route sends the same fields."""

    @staticmethod
    def s_WithStatus(
        state_store: PipelineStateStoreService, fields: dict[str, object]
    ) -> dict[str, object]:
        """Return the fields and the persistence status of the settings."""
        try:
            status = state_store.m_get_sync_status().m_to_dict()
            return {**fields, StateStoreJsonKeys.SETTINGS_STATUS: status}
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_AfterHydration(
        state_store: PipelineStateStoreService,
        document: UserSettingsDocument,
        hydration: ServiceResult[dict[str, object]],
        message: str,
    ) -> ServiceResult[dict[str, object]]:
        """Answer a saved document that was made live; an error when that failed."""
        try:
            data = SettingsAnswerBuilder.s_WithStatus(
                state_store,
                {
                    StateStoreJsonKeys.SETTINGS: document.m_to_dict(),
                    StateStoreJsonKeys.HYDRATION: hydration.m_get_data(),
                },
            )
            if hydration.m_is_err():
                return hydration.m_as_error(data)
            return ServiceResult.s_Ok(data, message)
        except Exception:
            raise
        finally:
            pass
