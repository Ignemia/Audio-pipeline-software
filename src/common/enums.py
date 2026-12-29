"""Enumerations that host packages below each other share."""

from src.dsp_core import TextEnum


class RuntimeEnvironmentMode(TextEnum):
    """Execution environment mode controlling full workstation vs implemented-only nodes."""

    FULL_WORKSTATION = "full_workstation"
    IMPLEMENTED_ONLY = "implemented_only"
