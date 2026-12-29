"""Windows GPU scheduling class of a process: who goes first when the card is busy."""

from collections.abc import Callable

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_inference.gpu_scheduling_priority.enums import GpuSchedulingLevel
from src.dsp_inference.inference_constants import InferenceConstants
from src.win32 import GraphicsKernel


class GpuSchedulingPriority:
    """High or Normal, never Realtime (that could freeze the desktop)."""

    THIS_PROCESS: int = -1

    def __init__(
        self,
        setter: Callable[[int, int], int] | None = None,
        getter: Callable[[int], int] | None = None,
    ) -> None:
        """setter and getter replace the Windows calls in tests."""
        try:
            self.__m_set: Callable[[int, int], int] = setter or GraphicsKernel.s_SetSchedulingClass
            self.__m_get: Callable[[int], int] = getter or GraphicsKernel.s_GetSchedulingClass
        except Exception as exc:
            raise RuntimeError("Failed to initialize GpuSchedulingPriority") from exc
        finally:
            pass

    def m_apply(self, enabled: bool, process_handle: int = THIS_PROCESS) -> ServiceResult[bool]:
        """Set High or Normal and confirm it by reading it back."""
        try:
            level = GpuSchedulingLevel.HIGH if enabled else GpuSchedulingLevel.NORMAL
            if self.__m_set(process_handle, level) == 0 and self.__m_get(process_handle) == level:
                return ServiceResult.s_Ok(enabled, "")
            return ServiceResult.s_Err(
                InferenceConstants.MSG_PRIORITY_REFUSED, StatusCode.ERROR, False
            )
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
        finally:
            pass
