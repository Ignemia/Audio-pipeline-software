"""Ordered entries plus per-action counts and free-form notes, bounded by MAX_REPORT_ENTRIES."""

from src.config.import_report_constants import ImportReportConstants
from src.config.import_report_constants.enums import ImportAction
from src.config.import_report_json_keys import ImportReportJsonKeys
from src.config.report_value_formatter import ReportValueFormatter
from src.config.settings_import_entry import SettingsImportEntry


class SettingsImportReport:
    """Ordered entries plus per-action counts and notes, bounded by MAX_REPORT_ENTRIES."""

    def __init__(self, max_entries: int = ImportReportConstants.MAX_REPORT_ENTRIES) -> None:
        """Initialize empty import report."""
        try:
            self.__m_entries: list[SettingsImportEntry] = []
            self.__m_notes: list[str] = []
            self.__m_counts: dict[ImportAction, int] = dict.fromkeys(ImportAction, 0)
            self.__m_max_entries: int = max(1, max_entries)
            self.__m_dropped: int = 0
            self.__m_section_start: int = 0  # the report as it was when the section began
            self.__m_section_dropped: int = 0
            self.__m_section_counts: dict[ImportAction, int] = dict(self.__m_counts)
            self.__m_refusal: str = ""  # why the whole file was refused, as a word for the page
        except Exception as exc:
            raise ValueError("Failed to initialize SettingsImportReport") from exc
        finally:
            pass

    def m_record(
        self,
        path: str,
        action: ImportAction,
        from_value: object = None,
        to_value: object = None,
        reason: str = "",
    ) -> bool:
        """Append one field decision, counting every action even when truncated."""
        try:
            self.__m_counts[action] = self.__m_counts.get(action, 0) + 1
            if len(self.__m_entries) >= self.__m_max_entries:
                self.__m_dropped += 1
                return False
            self.__m_entries.append(
                SettingsImportEntry(
                    path=path,
                    action=action,
                    from_value=from_value,
                    to_value=to_value,
                    reason=reason,
                )
            )
            return True
        except Exception:
            return False
        finally:
            pass

    def m_reject(self, path: str, raw: object, reason: str) -> bool:
        """Refuse a value of the file and say why; the value is shortened for the report."""
        try:
            shown = ReportValueFormatter.s_DescribeValue(raw)
            return self.m_record(path, ImportAction.REJECTED, shown, None, reason)
        except Exception:
            return False
        finally:
            pass

    def m_begin_section(self) -> bool:
        """Remember how far the report is, so that m_fail_section can go back to here."""
        try:
            self.__m_section_start = len(self.__m_entries)
            self.__m_section_dropped = self.__m_dropped
            self.__m_section_counts = dict(self.__m_counts)
            return True
        except Exception as exc:
            raise RuntimeError("Failed to begin a section of the import report") from exc
        finally:
            pass

    def m_fail_section(self, path: str, reason: str) -> bool:
        """Replace the lines since m_begin_section with one refusal: none of them holds any more."""
        try:
            del self.__m_entries[self.__m_section_start :]
            self.__m_dropped = self.__m_section_dropped
            self.__m_counts = dict(self.__m_section_counts)
            return self.m_reject(path, None, reason)
        except Exception:
            return False
        finally:
            pass

    def m_note_refusal(self, refusal: str) -> bool:
        """Keep why the whole file was refused."""
        try:
            self.__m_refusal = refusal
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_refusal(self) -> str:
        """Return why the whole file was refused, or "" when no such reason was noted."""
        try:
            return self.__m_refusal
        except Exception:
            return ""
        finally:
            pass

    def m_take_object(self, path: str, raw: object, reason: str) -> dict | None:
        """Return raw when it is an object; otherwise refuse it by its shape and return None."""
        try:
            if isinstance(raw, dict):
                return raw
            shape = ReportValueFormatter.s_DescribeShape(raw)
            self.m_record(path, ImportAction.REJECTED, shape, None, reason)
            return None
        except Exception:
            return None
        finally:
            pass

    def m_take_list(self, path: str, raw: object, reason: str) -> list | None:
        """Return raw when it is a list; otherwise refuse it by its shape and return None."""
        try:
            if isinstance(raw, list):
                return raw
            shape = ReportValueFormatter.s_DescribeShape(raw)
            self.m_record(path, ImportAction.REJECTED, shape, None, reason)
            return None
        except Exception:
            return None
        finally:
            pass

    def m_add_note(self, note: str) -> bool:
        """Append a report-level note, ignoring blank or duplicated text."""
        try:
            if not note or note in self.__m_notes:
                return False
            self.__m_notes.append(note)
            return True
        except Exception:
            return False
        finally:
            pass

    def m_get_count(self, action: ImportAction) -> int:
        """Return how many fields received one disposition."""
        try:
            return self.__m_counts.get(action, 0)
        except Exception:
            return 0
        finally:
            pass

    def m_get_summary(self) -> dict[str, int]:
        """Return per-action counts keyed by the serialized action values."""
        try:
            return {action.value: count for action, count in self.__m_counts.items()}
        except Exception:
            return {}
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Serialize summary, notes, and entries for the REST response payload."""
        try:
            notes = list(self.__m_notes)
            if self.__m_dropped:
                notes.append(
                    ImportReportConstants.OVERFLOW_NOTE_TEMPLATE.format(
                        limit=self.__m_max_entries,
                        dropped=self.__m_dropped,
                    )
                )
            return {
                ImportReportJsonKeys.SUMMARY: self.m_get_summary(),
                ImportReportJsonKeys.NOTES: notes,
                ImportReportJsonKeys.ENTRIES: [entry.m_to_dict() for entry in self.__m_entries],
            }
        except Exception:
            return {}
        finally:
            pass

