"""Port the application installs to receive DSP-library log entries."""

from abc import ABC, abstractmethod
from collections.abc import Mapping

from src.dsp_core.enums import DspLogSeverity


class IDspLogSink(ABC):
    """Receives entries from DspLog; the DSP libraries never import the host logger."""

    @abstractmethod
    def m_is_enabled(self, severity: DspLogSeverity) -> bool:
        """Return True when an entry of this severity would be kept (skip building messages)."""
        raise NotImplementedError

    @abstractmethod
    def m_write(
        self,
        severity: DspLogSeverity,
        component: str,
        message: str,
        exc: BaseException | None,
        fields: Mapping[str, object],
        stack_skip: int,
    ) -> bool:
        """Deliver one entry; stack_skip drops DspLog frames, a negative value means no stack."""
        raise NotImplementedError
