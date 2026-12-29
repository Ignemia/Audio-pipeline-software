"""Counters of the engine for EngineStateReport."""

from src.api.api_response_keys import ApiResponseKeys
from src.audio import AudioEngineConstants
from src.diagnostics import IEngineStatusView


def Api_Describe_Dsp_Errors(engine: IEngineStatusView) -> dict[str, object]:
    """Return how many DSP errors there were and the newest one."""
    try:
        return {
            ApiResponseKeys.COUNT: engine.m_get_dsp_error_count(),
            ApiResponseKeys.LAST_ERROR: engine.m_get_last_dsp_error(),
        }
    except Exception as exc:
        raise RuntimeError(f"DSP errors could not be read: {exc}") from exc
    finally:
        pass


def Api_Count_Microphone_Losses(engine: IEngineStatusView) -> int | None:
    """Return how often sound was lost between the microphone and the filters.

    Windows loses it before the app gets it, or the filters are too slow to take it from the input
    ring. None when the counters cannot be read.
    """
    try:
        metrics = engine.m_get_ring_metrics()
        return sum(
            metrics[name].m_get_overrun_count()
            for name in (AudioEngineConstants.KEY_MICROPHONE, AudioEngineConstants.KEY_INPUT_RING)
        )
    except Exception:
        return None
    finally:
        pass
