"""The fields every answer about saved settings has in common."""

from src.config.i_settings_reader import ISettingsReader
from src.config.state_store_json_keys import StateStoreJsonKeys
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_core import ServiceResult


class SettingsAnswerBuilder:
    """Puts settings answers together, so every route sends the same fields."""

    @staticmethod
    def s_WithStatus(
        state_store: ISettingsReader, fields: dict[str, object]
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
        state_store: ISettingsReader,
        document: UserSettingsDocument,
        hydration: ServiceResult[dict[str, object]],
        message: str,
        warning: str,
    ) -> ServiceResult[dict[str, object]]:
        """Answer a saved document that was made live; an error when that failed.

        warning says what failed beside it, empty for nothing.
        """
        try:
            data = SettingsAnswerBuilder.s_WithStatus(
                state_store,
                {
                    StateStoreJsonKeys.SETTINGS: document.m_to_dict(),
                    StateStoreJsonKeys.HYDRATION: hydration.m_get_data(),
                },
            )
            data = SettingsAnswerBuilder.s_WithWarning(data, warning)
            if hydration.m_is_err():
                return hydration.m_as_error(data)
            return ServiceResult.s_Ok(data, SettingsAnswerBuilder.s_JoinWarning(message, warning))
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_WithWarning(fields: dict[str, object], warning: str) -> dict[str, object]:
        """Return the fields, and the warning where the page looks for one."""
        try:
            return {**fields, StateStoreJsonKeys.WARNING: warning} if warning else fields
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_JoinWarning(message: str, warning: str) -> str:
        """Return the message of an answer, followed by the warning when there is one."""
        try:
            return f"{message}. {warning}" if warning else message
        except Exception:
            raise
        finally:
            pass
