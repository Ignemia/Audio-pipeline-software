"""The report of an import that the live audio refuses."""

from src.config import (
    DefaultSettingsFactory,
    ImportReportJsonKeys,
    SettingsImportConstants,
    SettingsImportService,
    StateStoreConstants,
    TolerantSettingsLoader,
    UserSettingsDocument,
)
from src.config.state_store_json_keys import StateStoreJsonKeys
from src.dsp_core import ServiceResult, StatusCode


class TestSettingsImportService:
    """An import applies first and saves second."""

    def test_a_refused_live_apply_gives_the_warnings_as_reason(self) -> None:
        """The report does not say that the settings were saved."""
        try:

            def refuse(_document: UserSettingsDocument) -> ServiceResult[dict[str, object]]:
                """Answer as the hydrator does when a node cannot take its settings."""
                try:
                    hydration = {StateStoreJsonKeys.WARNINGS: ["first warning", "second warning"]}
                    return ServiceResult.s_Err(
                        StateStoreConstants.MSG_RUNTIME_NOT_APPLIED,
                        code=StatusCode.ERROR,
                        data={SettingsImportConstants.HYDRATION: hydration},
                    )
                except Exception:
                    raise
                finally:
                    pass

            result = SettingsImportService(TolerantSettingsLoader()).m_import_payload(
                {}, DefaultSettingsFactory.s_CreateDefaultDocument(), refuse
            )

            data = result.m_get_data()
            assert result.m_is_err() and data is not None
            report = data[SettingsImportConstants.REPORT]
            assert isinstance(report, dict)
            reasons = [
                entry[ImportReportJsonKeys.REASON]
                for entry in report[ImportReportJsonKeys.ENTRIES]
            ]
            assert reasons == ["first warning; second warning"]
        except Exception:
            raise
        finally:
            pass
