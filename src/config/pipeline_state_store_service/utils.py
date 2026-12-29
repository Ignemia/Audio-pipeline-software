"""Helper functions for PipelineStateStoreService."""

from typing import TypeVar

from src.dsp_core import ServiceResult, StatusCode

ResultData = TypeVar("ResultData")


def Config_Failed(
    action: str,
    exc: Exception,
    data: ResultData | None = None,
    code: StatusCode = StatusCode.ERROR,
) -> ServiceResult[ResultData]:
    """Return the error of an unexpected failure, with what was tried in front."""
    try:
        return ServiceResult.s_Err(f"{action}: {exc}", code=code, data=data)
    except Exception:
        return ServiceResult.s_Err(action, code=code, data=data)
    finally:
        pass
