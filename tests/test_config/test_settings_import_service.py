"""The report of an import that the live audio refuses or that cannot merge a section."""

import json

import pytest

from src.config import (
    DefaultSettingsFactory,
    ImportAction,
    ImportReportJsonKeys,
    NodeSettingsModel,
    NumericClampHelper,
    SettingsImportConstants,
    SettingsImportReport,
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
                {"nodes": {"gate": {"params": {"thresh": -30.0}}}},
                DefaultSettingsFactory.s_CreateDefaultDocument(),
                refuse,
            )

            data = result.m_get_data()
            assert result.m_is_err() and data is not None
            report = data[SettingsImportConstants.REPORT]
            assert isinstance(report, dict)
            reasons = [
                entry[ImportReportJsonKeys.REASON]
                for entry in report[ImportReportJsonKeys.ENTRIES]
                if entry[ImportReportJsonKeys.ACTION] == ImportAction.REJECTED.value
            ]
            assert reasons == ["first warning; second warning"]
        except Exception:
            raise
        finally:
            pass

    def test_a_section_that_cannot_be_merged_is_reported(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The section is refused as a whole, and nothing of it is listed as applied."""
        try:

            def fail(*_args: object, **_kwargs: object) -> ServiceResult[NodeSettingsModel]:
                """Break the step that builds the merged node."""
                try:
                    raise RuntimeError("broken")
                finally:
                    pass

            monkeypatch.setattr(NodeSettingsModel, "s_FromDict", fail)
            report = SettingsImportReport()

            TolerantSettingsLoader().m_load(
                {"nodes": {"gate": {"params": {"thresh": -30.0}}}},
                DefaultSettingsFactory.s_CreateDefaultDocument(),
                report,
            )

            entries = report.m_to_dict()[ImportReportJsonKeys.ENTRIES]
            assert isinstance(entries, list)
            refused = [
                entry[ImportReportJsonKeys.PATH]
                for entry in entries
                if entry[ImportReportJsonKeys.ACTION] == ImportAction.REJECTED.value
            ]
            assert refused == ["nodes"]
        except Exception:
            raise
        finally:
            pass

    def test_a_failed_version_check_is_not_called_a_newer_file(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The reason names the check, and the client is not told to update the app."""
        try:

            def fail(_value: object) -> int:
                """Break the reading of the version number."""
                try:
                    raise RuntimeError("broken")
                finally:
                    pass

            monkeypatch.setattr(NumericClampHelper, "s_ParseInt", fail)

            result = TolerantSettingsLoader().m_load(
                {"schema_version": 9},
                DefaultSettingsFactory.s_CreateDefaultDocument(),
                SettingsImportReport(),
            )

            assert result.m_get_code() == StatusCode.ERROR
            assert result.m_get_message().startswith(
                SettingsImportConstants.MSG_VERSION_CHECK_FAILED
            )
        except Exception:
            raise
        finally:
            pass

    def test_a_number_json_cannot_hold_is_reported_as_text(self) -> None:
        """1e999 is read as infinity; the answer must still be valid JSON."""
        try:
            report = SettingsImportReport()

            TolerantSettingsLoader().m_load(
                json.loads('{"nodes": {"gate": {"params": {"thresh": 1e999}}}}'),
                DefaultSettingsFactory.s_CreateDefaultDocument(),
                report,
            )

            answer = json.dumps(report.m_to_dict(), allow_nan=False)
            assert '"inf"' in answer
        except Exception:
            raise
        finally:
            pass
