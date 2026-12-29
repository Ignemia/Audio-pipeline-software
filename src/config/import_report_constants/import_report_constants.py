"""Report size bound, per-action labels and CSS classes, and overflow wording."""

from typing import ClassVar

from src.config.import_report_constants.enums import ImportAction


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

