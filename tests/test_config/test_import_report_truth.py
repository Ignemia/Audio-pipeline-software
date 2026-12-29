"""The import report says Applied only for a value that the settings really took."""

import pytest

from src.config import (
    DefaultSettingsFactory,
    GlobalSettingsModel,
    ImportReportJsonKeys,
    NodePosition2D,
    NodeSettingsModel,
    SettingsImportReport,
    SettingsValueDomainResolver,
)
from src.config.import_report_constants.enums import ImportAction
from src.config.settings_global_merger import SettingsGlobalMerger
from src.config.settings_layout_merger import SettingsLayoutMerger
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

    @staticmethod
    def c_FailOnSecondCall(
        monkeypatch: pytest.MonkeyPatch, owner: type, method_name: str
    ) -> bool:
        """Let the first call of a method through and raise in every later one."""
        try:
            original = getattr(owner, method_name)
            calls: list[int] = []

            def fail_later(*args: object, **kwargs: object) -> object:
                """Count the call, then answer or raise."""
                try:
                    calls.append(1)
                    if len(calls) > 1:
                        raise RuntimeError("unexpected")
                    return original(*args, **kwargs)
                except Exception:
                    raise
                finally:
                    pass

            monkeypatch.setattr(owner, method_name, fail_later)
            return True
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

    def test_no_global_value_is_called_applied_after_an_unexpected_error(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """The old settings come back, so the lines written before the error go."""
        try:
            base = DefaultSettingsFactory.s_CreateDefaultDocument().m_get_global_settings()
            report = SettingsImportReport()
            report.m_record("earlier", ImportAction.APPLIED)
            merger = SettingsGlobalMerger(SettingsValueDomainResolver())
            self.c_FailOnSecondCall(monkeypatch, GlobalSettingsModel, "m_with_updates")

            merged = merger.m_merge({"sample_rate": 48000, "buffer_size": 256}, base, report)

            assert merged is base
            assert self.c_Actions(report) == [
                ImportAction.APPLIED.value,
                ImportAction.REJECTED.value,
            ]
            assert report.m_get_count(ImportAction.APPLIED) == 1
        except Exception:
            raise
        finally:
            pass

    @pytest.mark.parametrize(
        ("owner", "method_name"),
        [
            (NodeSettingsModel, "s_FromDict"),
            (SettingsValueDomainResolver, "m_resolve_node_control"),
        ],
        ids=["whole-section", "one-node"],
    )
    def test_no_node_value_is_called_applied_after_an_unexpected_error(
        self, monkeypatch: pytest.MonkeyPatch, owner: type, method_name: str
    ) -> None:
        """Neither an error in the section nor one inside a node leaves an Applied line."""
        try:
            base = DefaultSettingsFactory.s_CreateDefaultDocument().m_get_nodes()
            report = SettingsImportReport()
            merger = SettingsNodeMerger(SettingsValueDomainResolver())
            self.c_FailOnSecondCall(monkeypatch, owner, method_name)
            section = {NodeIds.GATE: {"enabled": False, "bypassed": True}}
            if owner is NodeSettingsModel:
                section[NodeIds.HPF] = {"enabled": False}

            merged = merger.m_merge(section, base, report)

            assert merged == base
            assert self.c_Actions(report) == [ImportAction.REJECTED.value]
            assert report.m_get_count(ImportAction.APPLIED) == 0
        except Exception:
            raise
        finally:
            pass

    def test_no_card_place_is_called_applied_after_an_unexpected_error(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """All cards go back to their old places, so the lines of the moved ones go."""
        try:
            document = DefaultSettingsFactory.s_CreateDefaultDocument()
            base = document.m_get_node_positions()
            report = SettingsImportReport()
            self.c_FailOnSecondCall(monkeypatch, NodePosition2D, "__init__")
            place = {"x": 100.0, "y": 100.0}
            section = {"node_positions": {NodeIds.GATE: place, NodeIds.HPF: place}}

            merged = SettingsLayoutMerger().m_merge(section, base, document.m_get_nodes(), report)

            assert merged == base
            assert self.c_Actions(report) == [ImportAction.REJECTED.value]
            assert report.m_get_count(ImportAction.APPLIED) == 0
        except Exception:
            raise
        finally:
            pass
