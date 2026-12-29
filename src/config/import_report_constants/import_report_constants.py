"""Report size bound, value labels, and overflow wording."""


class ImportReportConstants:
    """Report size bound, value labels, and overflow wording."""

    MAX_REPORT_ENTRIES: int = 200
    MAX_REPORT_VALUE_CHARS: int = 48
    ROOT_PATH: str = "$"
    NULL_LABEL: str = "null"
    OBJECT_LABEL: str = "a group of settings"  # the report shows these two as values
    ARRAY_LABEL: str = "a list of values"
    BOOLEAN_LABEL: str = "boolean"
    BELOW_LABEL: str = "below"
    ABOVE_LABEL: str = "above"
    OVERFLOW_NOTE_TEMPLATE: str = (
        "Report truncated to {limit} entries; {dropped} further decisions omitted"
    )
