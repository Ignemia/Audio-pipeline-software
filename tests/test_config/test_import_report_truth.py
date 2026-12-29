"""The import report says Applied only for a value that the settings really took."""

import pytest

from src.config import (
    DefaultSettingsFactory,
    ImportReportJsonKeys,
    NodeSettingsModel,
    SettingsImportReport,
    SettingsValueDomainResolver,
)
from src.config.import_report_constants.enums import ImportAction
from src.config.settings_global_merger import SettingsGlobalMerger
from src.config.settings_node_merger import SettingsNodeMerger
from src.dsp_core import NodeIds, ServiceResult


class TestImportReportTruth:
    """One line per value, and it matches what happened to it."""

    @staticmethod
    def c_Actions(report: SettingsImportReport) -> list[str]:
        """Return the action of each report line as the page gets it."""
        try:
            entries = report.m_to_dict()[ImportReportJsonKeys.ENTRIES]
            assert isinstance(entries, list)
            return [str(entry[ImportReportJsonKeys.ACTION]) for entry in entries]
        except Exception:
            raise
        finally:
            pass

    def test_a_blank_host_api_is_skipped_and_the_present_one_stays(self) -> None:
        """A blank text changes nothing, so the report does not call it applied."""
        try:
            base = DefaultSettingsFactory.s_CreateDefaultDocument().m_get_global_settings()
            report = SettingsImportReport()
            merger = SettingsGlobalMerger(SettingsValueDomainResolver())

            merged = merger.m_merge({"input_device_host_api": "  "}, base, report)

            assert merged.m_get_input_device_host_api() == base.m_get_input_device_host_api()
            assert self.c_Actions(report) == [ImportAction.SKIPPED.value]
        except Exception:
            raise
        finally:
            pass

    def test_values_the_node_model_refuses_are_not_called_applied(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Each value gets one line, and it is a rejection."""
        try:
            base = DefaultSettingsFactory.s_CreateDefaultDocument().m_get_nodes()
            report = SettingsImportReport()
            merger = SettingsNodeMerger(SettingsValueDomainResolver())
            refused: ServiceResult[NodeSettingsModel] = ServiceResult.s_Err("refused by the model")
            monkeypatch.setattr(NodeSettingsModel, "s_FromDict", lambda *_, **__: refused)

            merged = merger.m_merge(
                {NodeIds.GATE: {"enabled": False, "params": {"thresh": -35.0}}}, base, report
            )

            assert merged == base
            assert self.c_Actions(report) == [ImportAction.REJECTED.value] * 2
        except Exception:
            raise
        finally:
            pass
