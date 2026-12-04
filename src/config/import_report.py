"""Import report vocabulary: actions, per-field entries, and the bounded report aggregate.

Plan: docs/plans/settings_import_plan.html (Views S21-REP-*). This module owns the only
vocabulary the GUI renders for a tolerant settings import; it performs no merge, clamping, or
persistence work of its own (SRP), so both the import service and the API controller can depend
on it without importing node constants.
"""

from enum import Enum
from typing import ClassVar

from src.config.schema import NumericClampHelper


class ImportAction(Enum):
    """Disposition recorded for every field a tolerant settings import examined."""

    APPLIED = "applied"
    CLAMPED = "clamped"
    REJECTED = "rejected"
    SKIPPED = "skipped"

    def get_label(self) -> str:
        """Return the human-readable group heading rendered for this action."""
        return ImportReportConstants.LABELS[self]

    def get_ui_class(self) -> str:
        """Return the CSS modifier class the mockup applies to this action's rows."""
        return ImportReportConstants.UI_CLASSES[self]


class ImportReportJsonKeys:
    """Canonical JSON keys of the serialized import report (no inline literals in bodies)."""

    PATH: str = "path"
    ACTION: str = "action"
    FROM: str = "from"
    TO: str = "to"
    REASON: str = "reason"
    ENTRIES: str = "entries"
    SUMMARY: str = "summary"
    NOTES: str = "notes"


class ImportReportConstants:
    """Report size bound, per-action labels and CSS classes, and overflow wording."""

    MAX_REPORT_ENTRIES: int = 200
    MAX_REPORT_VALUE_CHARS: int = 48
    PATH_SEPARATOR: str = "."
    ROOT_PATH: str = "$"
    NULL_LABEL: str = "null"
    OBJECT_LABEL: str = "object"
    ARRAY_LABEL: str = "array"
    BOOLEAN_LABEL: str = "boolean"
    BELOW_LABEL: str = "below"
    ABOVE_LABEL: str = "above"
    OVERFLOW_NOTE_TEMPLATE: str = (
        "Report truncated to {limit} entries; {dropped} further decisions omitted"
    )
    EMPTY_SUMMARY_NOTE: str = "The file contained no importable settings field"

    LABELS: ClassVar[dict[ImportAction, str]] = {
        ImportAction.APPLIED: "Applied",
        ImportAction.CLAMPED: "Clamped",
        ImportAction.REJECTED: "Rejected",
        ImportAction.SKIPPED: "Skipped",
    }
    UI_CLASSES: ClassVar[dict[ImportAction, str]] = {
        ImportAction.APPLIED: "import-applied",
        ImportAction.CLAMPED: "import-clamped",
        ImportAction.REJECTED: "import-rejected",
        ImportAction.SKIPPED: "import-skipped",
    }
    ACTION_ORDER: ClassVar[tuple[ImportAction, ...]] = (
        ImportAction.APPLIED,
        ImportAction.CLAMPED,
        ImportAction.REJECTED,
        ImportAction.SKIPPED,
    )


class ReportValueFormatter:
    """Renders raw and merged values into report columns without leaking whole blobs."""

    @classmethod
    def describe_value(cls, raw: object) -> object:
        """Return a JSON-safe representation of one value for the report's from/to columns."""
        if raw is None or isinstance(raw, (bool, int, float)):
            return raw
        if isinstance(raw, str):
            return cls.truncate(raw)
        return cls.describe_shape(raw)

    @classmethod
    def describe_shape(cls, raw: object) -> str:
        """Name the JSON shape actually present instead of dumping a nested payload."""
        if raw is None:
            return ImportReportConstants.NULL_LABEL
        if isinstance(raw, bool):
            return ImportReportConstants.BOOLEAN_LABEL
        if isinstance(raw, dict):
            return ImportReportConstants.OBJECT_LABEL
        if isinstance(raw, (list, tuple)):
            return ImportReportConstants.ARRAY_LABEL
        if isinstance(raw, str):
            return cls.truncate(raw)
        return cls.truncate(str(raw))

    @classmethod
    def truncate(cls, text: str) -> str:
        """Bound a reported string so a 1 MiB file cannot inflate the response."""
        if len(text) <= ImportReportConstants.MAX_REPORT_VALUE_CHARS:
            return text
        return text[: ImportReportConstants.MAX_REPORT_VALUE_CHARS]

    @classmethod
    def describe_direction(cls, parsed: object, clamped: object) -> str:
        """Return whether a numeric value was raised up to or pushed down to its bound."""
        parsed_num = NumericClampHelper.parse_float(parsed)
        clamped_num = NumericClampHelper.parse_float(clamped)
        if parsed_num is None or clamped_num is None:
            return ImportReportConstants.ABOVE_LABEL
        if parsed_num < clamped_num:
            return ImportReportConstants.BELOW_LABEL
        if parsed_num > clamped_num:
            return ImportReportConstants.ABOVE_LABEL
        return ImportReportConstants.ABOVE_LABEL


class SettingsImportEntry:
    """Immutable record of one examined settings path with its before and after values."""

    def __init__(
        self,
        path: str,
        action: ImportAction,
        from_value: object = None,
        to_value: object = None,
        reason: str = "",
    ) -> None:
        self._path: str = path
        self._action: ImportAction = action
        self._from_value: object = from_value
        self._to_value: object = to_value
        self._reason: str = reason

    def get_path(self) -> str:
        """Return the dotted settings path this entry describes."""
        return self._path

    def get_action(self) -> ImportAction:
        """Return the recorded disposition."""
        return self._action

    def get_from_value(self) -> object:
        """Return the value as found in the imported file."""
        return self._from_value

    def get_to_value(self) -> object:
        """Return the value merged into the document, or None when nothing was written."""
        return self._to_value

    def get_reason(self) -> str:
        """Return the human-readable reason for the disposition."""
        return self._reason

    def get_group_key(self) -> str:
        """Return the first two dotted segments used to roll entries up per node."""
        return ImportReportConstants.PATH_SEPARATOR.join(
            self._path.split(ImportReportConstants.PATH_SEPARATOR)[:2]
        )

    def to_dict(self) -> dict[str, object]:
        """Serialize the entry for the REST report payload."""
        return {
            ImportReportJsonKeys.PATH: self._path,
            ImportReportJsonKeys.ACTION: self._action.value,
            ImportReportJsonKeys.FROM: self._from_value,
            ImportReportJsonKeys.TO: self._to_value,
            ImportReportJsonKeys.REASON: self._reason,
        }


class SettingsImportReport:
    """Ordered entries plus per-action counts and free-form notes, bounded by MAX_REPORT_ENTRIES."""

    def __init__(self, max_entries: int = ImportReportConstants.MAX_REPORT_ENTRIES) -> None:
        self._entries: list[SettingsImportEntry] = []
        self._notes: list[str] = []
        self._counts: dict[ImportAction, int] = dict.fromkeys(ImportAction, 0)
        self._max_entries: int = max(1, int(max_entries))
        self._dropped: int = 0

    def record(
        self,
        path: str,
        action: ImportAction,
        from_value: object = None,
        to_value: object = None,
        reason: str = "",
    ) -> bool:
        """Append one field decision, counting every action even when the list is truncated."""
        self._counts[action] = self._counts.get(action, 0) + 1
        if len(self._entries) >= self._max_entries:
            self._dropped += 1
            return False
        self._entries.append(
            SettingsImportEntry(
                path=path,
                action=action,
                from_value=from_value,
                to_value=to_value,
                reason=reason,
            )
        )
        return True

    def add_note(self, note: str) -> bool:
        """Append a report-level note, ignoring blank or duplicated text."""
        if not note or note in self._notes:
            return False
        self._notes.append(note)
        return True

    def get_entries(self) -> list[SettingsImportEntry]:
        """Return the recorded entries in examination order."""
        return list(self._entries)

    def get_notes(self) -> list[str]:
        """Return report-level notes."""
        return list(self._notes)

    def get_count(self, action: ImportAction) -> int:
        """Return how many fields received one disposition."""
        return self._counts.get(action, 0)

    def get_total(self) -> int:
        """Return the number of examined fields across all dispositions."""
        return sum(self._counts.values())

    def is_empty(self) -> bool:
        """Return True when no field decision was recorded at all."""
        return self.get_total() == 0

    def get_summary(self) -> dict[str, int]:
        """Return per-action counts keyed by the serialized action values."""
        return {action.value: count for action, count in self._counts.items()}

    def get_grouped_entries(self) -> dict[str, list[SettingsImportEntry]]:
        """Return entries rolled up by section/node group, preserving first-seen order."""
        grouped: dict[str, list[SettingsImportEntry]] = {}
        for entry in self._entries:
            grouped.setdefault(entry.get_group_key(), []).append(entry)
        return grouped

    def to_dict(self) -> dict[str, object]:
        """Serialize summary, notes, and entries for the REST response payload."""
        notes = list(self._notes)
        if self._dropped:
            notes.append(
                ImportReportConstants.OVERFLOW_NOTE_TEMPLATE.format(
                    limit=self._max_entries,
                    dropped=self._dropped,
                )
            )
        if not self._entries and not notes:
            notes.append(ImportReportConstants.EMPTY_SUMMARY_NOTE)
        return {
            ImportReportJsonKeys.SUMMARY: self.get_summary(),
            ImportReportJsonKeys.NOTES: notes,
            ImportReportJsonKeys.ENTRIES: [entry.to_dict() for entry in self._entries],
        }


__all__ = [
    "ImportAction",
    "ImportReportJsonKeys",
    "ImportReportConstants",
    "ReportValueFormatter",
    "SettingsImportEntry",
    "SettingsImportReport",
]
