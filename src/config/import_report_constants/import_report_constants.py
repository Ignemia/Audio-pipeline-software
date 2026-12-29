"""Report size bound, value labels, and overflow wording."""


class ImportReportConstants:
    """Report size bound, value labels, and overflow wording."""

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
