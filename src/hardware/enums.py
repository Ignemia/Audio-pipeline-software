"""Enumerations of the hardware report."""

from enum import StrEnum


class HardwareTier(StrEnum):
    """Class of the whole computer; a label, it decides nothing."""

    BUDGET = "budget"
    MID = "mid"
    HIGH = "high"


class PartRating(StrEnum):
    """Class of the processor, the graphics or the memory."""

    UNKNOWN = "unknown"
    LOW = "low"
    MIDDLE = "middle"
    HIGH = "high"


class ModelFit(StrEnum):
    """How well a model keeps up on a device."""

    UNKNOWN = "unknown"
    GOOD = "good"
    TIGHT = "tight"
    TOO_SLOW = "too_slow"
    FAILED = "failed"  # did not run here: says nothing about speed


class FigureBasis(StrEnum):
    """Where a judgement comes from."""

    MEASURED = "measured"
    GUESSED = "guessed"
    NONE = "none"


class ReportState(StrEnum):
    """Whether the parts are known already."""

    CHECKING = "checking"
    READY = "ready"
    FAILED = "failed"


class HardwareWarningId(StrEnum):
    """The page has the words for each."""

    MODEL_FAILED = "model_failed"
    MODEL_TOO_SLOW = "model_too_slow"
    MODEL_TIGHT = "model_tight"
    LOW_RAM = "low_ram"
