"""Report size bound, value labels, and overflow wording."""


class ImportReportConstants:
    """Report size bound, value labels, and overflow wording."""

    MAX_REPORT_ENTRIES: int = 200
    MAX_REPORT_VALUE_CHARS: int = 48
    ROOT_PATH: str = "$"
    NULL_LABEL: str = "nothing"  # the report shows these four as values
    OBJECT_LABEL: str = "a group of settings"
    ARRAY_LABEL: str = "a list of values"
    BOOLEAN_LABEL: str = "on or off"
    BELOW_LABEL: str = "low"
    ABOVE_LABEL: str = "high"
    OVERFLOW_NOTE_TEMPLATE: str = (
        "The report shows the first {limit} entries; {dropped} more are left out"
    )
