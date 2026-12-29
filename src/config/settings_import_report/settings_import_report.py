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

    def m_get_entries(self) -> list[SettingsImportEntry]:
        """Return the recorded entries in examination order."""
        try:
            return list(self.__m_entries)
        except Exception:
            return []
        finally:
            pass

    def m_get_notes(self) -> list[str]:
        """Return report-level notes."""
        try:
            return list(self.__m_notes)
        except Exception:
            return []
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

    def m_get_total(self) -> int:
        """Return the number of examined fields across all dispositions."""
        try:
            return sum(self.__m_counts.values())
        except Exception:
            return 0
        finally:
            pass

    def m_is_empty(self) -> bool:
        """Return True when no field decision was recorded at all."""
        try:
            return self.m_get_total() == 0
        except Exception:
            return True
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

    def m_get_grouped_entries(self) -> dict[str, list[SettingsImportEntry]]:
        """Return entries rolled up by section/node group, preserving first-seen order."""
        try:
            grouped: dict[str, list[SettingsImportEntry]] = {}
            for entry in self.__m_entries:
                grouped.setdefault(entry.m_get_group_key(), []).append(entry)
            return grouped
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
            if not self.__m_entries and not notes:
                notes.append(ImportReportConstants.EMPTY_SUMMARY_NOTE)
            return {
                ImportReportJsonKeys.SUMMARY: self.m_get_summary(),
                ImportReportJsonKeys.NOTES: notes,
                ImportReportJsonKeys.ENTRIES: [entry.m_to_dict() for entry in self.__m_entries],
            }
        except Exception:
            return {}
        finally:
            pass

