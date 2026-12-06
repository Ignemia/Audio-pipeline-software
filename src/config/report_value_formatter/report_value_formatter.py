"""Renders raw and merged values into report columns without leaking whole blobs."""

from src.config.import_report_constants import ImportReportConstants
from src.config.numeric_clamp_helper import NumericClampHelper


class ReportValueFormatter:
    """Renders raw and merged values into report columns without leaking whole blobs."""

    @staticmethod
    def s_DescribeValue(raw: object) -> object:
        """Return a JSON-safe representation of one value for the report's from/to columns."""
        try:
            if raw is None or isinstance(raw, (bool, int, float)):
                return raw
            if isinstance(raw, str):
                return ReportValueFormatter.s_Truncate(raw)
            return ReportValueFormatter.s_DescribeShape(raw)
        except Exception:
            return ImportReportConstants.NULL_LABEL
        finally:
            pass

    @staticmethod
    def s_DescribeShape(raw: object) -> str:
        """Name the JSON shape actually present instead of dumping a nested payload."""
        try:
            if raw is None:
                return ImportReportConstants.NULL_LABEL
            if isinstance(raw, bool):
                return ImportReportConstants.BOOLEAN_LABEL
            if isinstance(raw, dict):
                return ImportReportConstants.OBJECT_LABEL
            if isinstance(raw, (list, tuple)):
                return ImportReportConstants.ARRAY_LABEL
            if isinstance(raw, str):
                return ReportValueFormatter.s_Truncate(raw)
            return ReportValueFormatter.s_Truncate(str(raw))
        except Exception:
            return ImportReportConstants.NULL_LABEL
        finally:
            pass

    @staticmethod
    def s_Truncate(text: str) -> str:
        """Bound a reported string so a 1 MiB file cannot inflate the response."""
        try:
            if len(text) <= ImportReportConstants.MAX_REPORT_VALUE_CHARS:
                return text
            return text[: ImportReportConstants.MAX_REPORT_VALUE_CHARS]
        except Exception:
            return ""
        finally:
            pass

    @staticmethod
    def s_DescribeDirection(parsed: object, clamped: object) -> str:
        """Return whether a numeric value was raised up to or pushed down to its bound."""
        try:
            parsed_num = NumericClampHelper.s_ParseFloat(parsed)
            clamped_num = NumericClampHelper.s_ParseFloat(clamped)
            if parsed_num is None or clamped_num is None:
                return ImportReportConstants.ABOVE_LABEL
            if parsed_num < clamped_num:
                return ImportReportConstants.BELOW_LABEL
            if parsed_num > clamped_num:
                return ImportReportConstants.ABOVE_LABEL
            return ImportReportConstants.ABOVE_LABEL
        except Exception:
            return ImportReportConstants.ABOVE_LABEL
        finally:
            pass
