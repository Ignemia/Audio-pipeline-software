"""One log call of the audio thread, waiting for delivery."""

from collections.abc import Mapping
from typing import NamedTuple

from src.dsp_core.enums import DspLogSeverity


class DspLogEntry(NamedTuple):
    """What the sink needs to write a parked call."""

    m_severity: DspLogSeverity
    m_component: str
    m_message: str
    m_exc: BaseException | None
    m_fields: Mapping[str, object]
