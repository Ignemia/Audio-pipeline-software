"""The fields every answer about saved settings has in common."""

from src.api.api_response_keys import ApiResponseKeys
from src.config import PipelineStateStoreService, UserSettingsDocument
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
            return {**fields, ApiResponseKeys.SETTINGS_STATUS: status}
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
                    ApiResponseKeys.SETTINGS: document.m_to_dict(),
                    ApiResponseKeys.HYDRATION: hydration.m_get_data(),
                },
            )
            if hydration.m_is_err():
                return ServiceResult.s_Err(
                    hydration.m_get_message(), code=hydration.m_get_code(), data=data
                )
            return ServiceResult.s_Ok(data, message)
        except Exception:
            raise
        finally:
            pass
