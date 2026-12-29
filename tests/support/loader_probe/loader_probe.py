"""Test harness running TolerantSettingsLoader against a baseline document."""

from src.config import (
    ImportAction,
    ImportReportJsonKeys,
    SettingsImportReport,
    TolerantSettingsLoader,
    UserSettingsDocument,
)
from src.config.import_report_paths import ImportReportPaths
from src.dsp_core import ServiceResult


class LoaderProbe:
    """Runs the tolerant loader for one payload against one baseline document."""

    def __init__(self, current: UserSettingsDocument, payload: object) -> None:
        """Execute TolerantSettingsLoader and capture report and ServiceResult."""
        try:
            self.m_current: UserSettingsDocument = current
            self.m_report: SettingsImportReport = SettingsImportReport()
            self.m_result: ServiceResult[UserSettingsDocument] = TolerantSettingsLoader().m_load(
                payload, current, self.m_report
            )
        except Exception:
            raise
        finally:
            pass

    def m_get_document(self) -> UserSettingsDocument | None:
        """Return the merged document, or None when the file was refused outright."""
        try:
            return self.m_result.m_get_data()
        except Exception:
            raise
        finally:
            pass

    def m_get_params(self, node_id: str) -> dict[str, object]:
        """Return the merged parameter dictionary of one node."""
        try:
            document = self.m_get_document()
            assert document is not None
            return document.m_get_nodes()[node_id].m_get_params()
        except Exception:
            raise
        finally:
            pass

    def m_get_entries(self) -> list[dict[str, object]]:
        """Return the report lines as the page gets them."""
        try:
            entries = self.m_report.m_to_dict()[ImportReportJsonKeys.ENTRIES]
            assert isinstance(entries, list)
            return entries
        except Exception:
            raise
        finally:
            pass

    def m_get_notes(self) -> list[str]:
        """Return the notes of the report as the page gets them."""
        try:
            notes = self.m_report.m_to_dict()[ImportReportJsonKeys.NOTES]
            assert isinstance(notes, list)
            return [str(note) for note in notes]
        except Exception:
            raise
        finally:
            pass

    def m_get_actions(self, action: ImportAction) -> list[dict[str, object]]:
        """Return serialized entries carrying one disposition."""
        try:
            return [
                entry
                for entry in self.m_get_entries()
                if entry[ImportReportJsonKeys.ACTION] == action.value
            ]
        except Exception:
            raise
        finally:
            pass

    def m_get_paths(self, action: ImportAction) -> list[str]:
        """Return the reported paths carrying one disposition."""
        try:
            return [
                str(entry[ImportReportJsonKeys.PATH]) for entry in self.m_get_actions(action)
            ]
        except Exception:
            raise
        finally:
            pass

    def m_get_count(self, action: ImportAction) -> int:
        """Return the summary count for one disposition."""
        try:
            return self.m_report.m_get_summary()[action.value]
        except Exception:
            raise
        finally:
            pass

    def m_path(self, *segments: str) -> str:
        """Join report path segments with the catalog separator."""
        try:
            return ImportReportPaths.SEPARATOR.join(segments)
        except Exception:
            raise
        finally:
            pass
