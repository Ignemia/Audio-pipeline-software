"""Reads the parts once in the background and answers with the report."""

from collections.abc import Callable

from src.common import WorkerThread
from src.diagnostics import RuntimeLog
from src.dsp_core import ModelSpeedResult, ServiceResult
from src.hardware.enums import ReportState
from src.hardware.hardware_constants import HardwareConstants
from src.hardware.hardware_fact_reader import HardwareFactReader
from src.hardware.hardware_facts import HardwareFacts
from src.hardware.hardware_report_builder import HardwareReportBuilder


class HardwareReportService:
    """Neither the start nor the audio waits for it; nothing leaves the computer.

    The facts are one object that is swapped in whole and are stored before the state, which a
    request reads first: READY never comes with empty facts, and no lock is needed.
    """

    def __init__(
        self,
        reader: HardwareFactReader,
        read_speeds: Callable[[], tuple[ModelSpeedResult, ...]],
    ) -> None:
        """read_speeds gives what AI Denoise measured when it loaded its models."""
        try:
            self.__m_reader: HardwareFactReader = reader
            self.__m_builder: HardwareReportBuilder = HardwareReportBuilder(read_speeds)
            self.__m_facts: HardwareFacts = HardwareFacts()
            self.__m_state: ReportState = ReportState.CHECKING
            self.__m_thread: WorkerThread = WorkerThread(
                HardwareConstants.THREAD_NAME, self.m_check
            )
        except Exception as exc:
            raise RuntimeError("Failed to initialize HardwareReportService") from exc
        finally:
            pass

    def m_start(self) -> ServiceResult[bool]:
        """Read the parts on a thread of its own and return at once."""
        try:
            return self.__m_thread.m_start()
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), data=False)
        finally:
            pass

    def m_check(self) -> bool:
        """Read the parts now; an error leaves everything unknown."""
        try:
            self.__m_facts = self.__m_reader.m_read()
            self.__m_state = ReportState.READY
            return True
        except Exception as exc:
            self.__m_state = ReportState.FAILED
            RuntimeLog.s_Error(HardwareConstants.MSG_READ_FAILED, exc=exc)
            return True  # reported; the thread has nothing to add
        finally:
            pass

    def m_get_report(self) -> dict[str, object]:
        """Return the answer of GET /api/hardware."""
        try:
            state = self.__m_state  # first: the thread stores it after the facts
            facts = self.__m_facts
            return self.__m_builder.m_build(state, facts).m_to_dict()
        except Exception as exc:
            raise RuntimeError("The hardware report failed") from exc
        finally:
            pass
