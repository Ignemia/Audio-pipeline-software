"""A stand-in for PeriodicWorker whose steps a test runs itself."""

from collections.abc import Callable
from types import ModuleType
from typing import ClassVar

import pytest

from src.dsp_core import ServiceResult


class ManualPeriodicWorker:
    """Keeps the step and whether it would run; no thread and no clock."""

    CREATED: ClassVar[list["ManualPeriodicWorker"]] = []

    def __init__(self, name: str, interval_s: float, run_step: Callable[[], object]) -> None:
        """Note the step; nothing runs until m_start."""
        try:
            self.m_name: str = name
            self.m_interval_s: float = interval_s
            self.m_is_running: bool = False
            self.__m_run_step: Callable[[], object] = run_step
            ManualPeriodicWorker.CREATED.append(self)
        except Exception:
            raise
        finally:
            pass

    @staticmethod
    def s_Install(patch: pytest.MonkeyPatch, module: ModuleType) -> list["ManualPeriodicWorker"]:
        """Give module this class as its PeriodicWorker; return the workers it creates."""
        try:
            ManualPeriodicWorker.CREATED.clear()
            patch.setattr(module, "PeriodicWorker", ManualPeriodicWorker)
            return ManualPeriodicWorker.CREATED
        except Exception:
            raise
        finally:
            pass

    def m_start(self) -> ServiceResult[bool]:
        """Run from now on."""
        try:
            self.m_is_running = True
            return ServiceResult.s_Ok(True, "")
        except Exception:
            raise
        finally:
            pass

    def m_request_stop(self) -> bool:
        """End after the present step."""
        try:
            self.m_is_running = False
            return True
        except Exception:
            raise
        finally:
            pass

    def m_step(self) -> object:
        """Run one step, as the thread would after its interval; nothing when stopped."""
        try:
            return self.__m_run_step() if self.m_is_running else None
        except Exception:
            raise
        finally:
            pass
