"""Logging of failed engine actions for AudioEngineService."""

import functools
from collections.abc import Callable
from typing import ParamSpec, TypeVar

from src.audio.audio_engine_constants import AudioEngineConstants
from src.diagnostics import RuntimeEventCategory, RuntimeLog
from src.dsp_core import ServiceResult

Params = ParamSpec("Params")
Data = TypeVar("Data")


def Audio_Log_Error_Result(
    action: Callable[Params, ServiceResult[Data]],
) -> Callable[Params, ServiceResult[Data]]:
    """Decorate an engine action: an error it returns is logged, not only its new state."""
    try:

        @functools.wraps(action)
        def RunAndLog(*args: Params.args, **kwargs: Params.kwargs) -> ServiceResult[Data]:
            """Run the action and pass its result on."""
            try:
                result = action(*args, **kwargs)
                if result.m_is_err():
                    RuntimeLog.s_Error(
                        AudioEngineConstants.MSG_ACTION_FAILED.format(action=action.__name__.strip("_")),
                        RuntimeEventCategory.ENGINE,
                        reason=result.m_get_message(),
                    )
                return result
            except Exception:
                raise
            finally:
                pass

        return RunAndLog
    except Exception:
        raise
    finally:
        pass
