"""Shared helpers for inspecting export documents, import reports, and persisted state."""

import json

from src.api import ApiRouter
from src.config import ImportAction, ImportReportJsonKeys, SettingsExportConstants
from tests.support.m11_gate_api_harness import M11GateApiHarness


class TransferApiProbe:
    """Shared helpers for inspecting export documents, report entries, and persisted state."""

    @staticmethod
    def s_WithoutTimestamp(document: dict[str, object]) -> dict[str, object]:
        """Copy an export document without its export-time stamp for identity comparison."""
        try:
            clone: dict[str, object] = json.loads(json.dumps(document))
            clone.pop(SettingsExportConstants.EXPORTED_AT_ISO, None)
            return clone
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_EntryPaths(report: dict[str, object], action: ImportAction) -> list[str]:
        """Return the reported paths carrying one disposition."""
        try:
            entries = report.get(ImportReportJsonKeys.ENTRIES)
            assert isinstance(entries, list)
            return [
                str(entry[ImportReportJsonKeys.PATH])
                for entry in entries
                if entry[ImportReportJsonKeys.ACTION] == action.value
            ]
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Count(report: dict[str, object], action: ImportAction) -> int:
        """Return one summary count."""
        try:
            summary = report.get(ImportReportJsonKeys.SUMMARY)
            assert isinstance(summary, dict)
            return int(summary[action.value])
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_DiskSettings(harness: M11GateApiHarness) -> str | None:
        """Return the persisted settings.json text, or None when nothing was written yet."""
        try:
            path = harness.m_repo.m_get_settings_path()
            return path.read_text(encoding="utf-8") if path.exists() else None
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_AssertDiskUnchanged(harness: M11GateApiHarness, before: str | None) -> bool:
        """Assert the persisted file still holds exactly the previous text (or is absent)."""
        try:
            assert TransferApiProbe.s_DiskSettings(harness) == before
            return True
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_RouteTemplates(router: ApiRouter) -> list[str]:
        """Return the templates a router registered."""
        try:
            return [route.m_get_template() for route in router.m_routes]
        except Exception:
            raise
        finally:
            pass
