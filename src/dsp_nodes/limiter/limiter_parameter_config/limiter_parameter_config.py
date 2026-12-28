"""Parameter rules of PeakLimiterNode, used for checking and for setting."""

from collections.abc import Callable

from src.dsp_core import ServiceResult, StatusCode
from src.dsp_math import DspPrimitiveConstants, DspValueValidator
from src.dsp_nodes.limiter.enums import LimiterReactionMode
from src.dsp_nodes.limiter.limiter_constants import LimiterConstants
from src.dsp_nodes.limiter.limiter_param_keys import LimiterParamKeys
from src.dsp_output_controls import SafetyLimiter


class LimiterParameterConfig:
    """Turns a raw limiter parameter value into the value the node works with."""

    @staticmethod
    def s_Parse(param_name: str, value: object) -> ServiceResult[object]:
        """Return the parsed value or the reason of the refusal, without changing anything.

        The reaction mode comes back as LimiterReactionMode; a name the limiter has no rule
        for keeps its value.
        """
        try:
            if param_name == LimiterParamKeys.REACTION_MODE:
                mode = LimiterReactionMode.s_TryFromStr(value)
                if mode is None:
                    return ServiceResult.s_Err(
                        LimiterConstants.MSG_INVALID_REACTION_MODE,
                        code=StatusCode.INVALID_PARAMETER,
                    )
                return ServiceResult.s_Ok(mode)
            parsers: dict[str, Callable[[object], ServiceResult]] = {
                LimiterParamKeys.CEILING: SafetyLimiter.s_ParseCeilingDb,
                LimiterParamKeys.RELEASE: SafetyLimiter.s_ParseReleaseMs,
                LimiterParamKeys.LOOKAHEAD: SafetyLimiter.s_ParseLookaheadMs,
                LimiterParamKeys.HOLD_MS: SafetyLimiter.s_ParseHoldMs,
            }
            if param_name in parsers:
                parsed = parsers[param_name](value)
            elif param_name in (LimiterParamKeys.TRUE_PEAK, LimiterParamKeys.AUTO_RELEASE):
                parsed = DspValueValidator.s_ParseBool(
                    value, DspPrimitiveConstants.MSG_INVALID_PARAM_BOOL.format(name=param_name)
                )
            else:
                return ServiceResult.s_Ok(value)
            if parsed.m_is_err() or parsed.m_get_data() is None:
                return ServiceResult.s_Err(parsed.m_get_message(), code=parsed.m_get_code())
            return ServiceResult.s_Ok(parsed.m_get_data())
        except Exception as exc:
            return ServiceResult.s_Err(
                f"Limiter parameter validation error: {exc}", code=StatusCode.INVALID_PARAMETER
            )
        finally:
            pass
