"""Enumerations for code standards validation."""

from enum import Enum


class ViolationSeverity(Enum):
    """Severity levels for coding standard violations."""

    ERROR = "ERROR"
    WARNING = "WARNING"


class StandardsRuleId(Enum):
    """Canonical identifiers for automated standards checks."""

    LINE_LIMIT = "LINE_LIMIT"
    ONE_CLASS_PER_FILE = "ONE_CLASS_PER_FILE"
    DIR_PER_CLASS = "DIR_PER_CLASS"
    NAMING_CONVENTION = "NAMING_CONVENTION"
    RETURN_TYPE = "RETURN_TYPE"
    CONTROL_FLOW = "CONTROL_FLOW"
    FRONTEND_LINE_LIMIT = "FRONTEND_LINE_LIMIT"
    STYLUS_NAMING = "STYLUS_NAMING"
    VUE_NAMING = "VUE_NAMING"
    JS_DEPS = "JS_DEPS"
