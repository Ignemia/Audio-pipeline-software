"""Answers of SpeechGateNode."""

from src.dsp_core import ServiceResult, StatusCode


def Sgate_Refused(message: str) -> ServiceResult[bool]:
    """A setting that was not taken over, with the reason for the user."""
    try:
        return ServiceResult.s_Err(message, StatusCode.ERROR, False)
    except Exception as exc:
        return ServiceResult.s_Err(str(exc), StatusCode.ERROR, False)
    finally:
        pass
