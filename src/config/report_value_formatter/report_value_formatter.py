"""Renders raw and merged values into report columns without leaking whole blobs."""

import math

from src.config.import_report_constants import ImportReportConstants
from src.config.numeric_clamp_helper import NumericClampHelper


class ReportValueFormatter:
    """Renders raw and merged values into report columns without leaking whole blobs."""

    @staticmethod
    def s_DescribeValue(raw: object) -> object:
        """Return a JSON-safe representation of one value for the report's from/to columns."""
        try:
            if isinstance(raw, float) and not math.isfinite(raw):
                return str(raw)  # Infinity and NaN are not JSON
            if raw is None or isinstance(raw, (bool, int, float)):
                return raw
            return ReportValueFormatter.s_DescribeShape(raw)
        except Exception:
            return ImportReportConstants.NULL_LABEL
        finally:
            pass

    @staticmethod
    def s_DescribeShape(raw: object) -> str:
        """Name the shape of an object, array, boolean or null; cut a text or number to length."""
        try:
            if raw is None:
                return ImportReportConstants.NULL_LABEL
            if isinstance(raw, bool):
                return ImportReportConstants.BOOLEAN_LABEL
            if isinstance(raw, dict):
                return ImportReportConstants.OBJECT_LABEL
            if isinstance(raw, (list, tuple)):
                return ImportReportConstants.ARRAY_LABEL
            return ReportValueFormatter.s_Truncate(str(raw))
        except Exception:
            return ImportReportConstants.NULL_LABEL
        finally:
            pass

    @staticmethod
    def s_Truncate(text: str) -> str:
        """Bound a reported string so a 1 MiB file cannot inflate the response."""
        try:
            return text[: ImportReportConstants.MAX_REPORT_VALUE_CHARS]
        except Exception:
            return ""
        finally:
            pass

    @staticmethod
    def s_DescribeDirection(parsed: object, clamped: object) -> str:
        """Return "below" when the value was under its clamped one, otherwise "above".

        "above" is also the answer for equal or unreadable values.
        """
        try:
            parsed_num = NumericClampHelper.s_ParseFloat(parsed)
            clamped_num = NumericClampHelper.s_ParseFloat(clamped)
            was_smaller = (
                parsed_num is not None and clamped_num is not None and parsed_num < clamped_num
            )
            if was_smaller:
                return ImportReportConstants.BELOW_LABEL
            return ImportReportConstants.ABOVE_LABEL
        except Exception:
            return ImportReportConstants.ABOVE_LABEL
        finally:
            pass
