"""Watches the audio device facts (input and output device names, host API)."""

from collections.abc import Callable
from typing import Any

from src.diagnostics.enums import RuntimeEventCategory
from src.diagnostics.i_probe_watcher import IProbeWatcher
from src.diagnostics.runtime_log import RuntimeLog
from src.dsp_core import DspLogSeverity


class DeviceFactsWatcher(IProbeWatcher):
    """Logs the devices at start and every change of them."""

    def __init__(self, read_facts: Callable[[], dict[str, Any]]) -> None:
        """read_facts returns the current facts."""
        try:
            self.__m_read_facts: Callable[[], dict[str, Any]] = read_facts
            self.__m_baseline: bool = False
            self.__m_facts: dict[str, Any] = {}
        except Exception:
            raise
        finally:
            pass

    def m_poll(self) -> int:
        """Log the facts once, then their changes; without --dev nothing is read."""
        try:
            if not RuntimeLog.s_IsEnabled(DspLogSeverity.INFO):
                return 0
            facts = dict(self.__m_read_facts())
            category = RuntimeEventCategory.DEVICE
            if not self.__m_baseline:
                self.__m_baseline, self.__m_facts = True, facts
                if facts:
                    RuntimeLog.s_Info("audio devices", category, **facts)
                return 0
            if facts == self.__m_facts:
                return 0
            changed = self.s_Changes(self.__m_facts, facts)
            self.__m_facts = facts
            RuntimeLog.s_Info("audio devices changed", category, changed=changed)
            return 1
        except Exception as exc:
            raise RuntimeError(f"Audio devices could not be watched: {exc}") from exc
        finally:
            pass
