"""Checks of an own preset's name, id and curve."""

import re
import unicodedata

from src.config.eq_preset_library_constants import EqPresetLibraryConstants
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_nodes.eq import EqParameterConfig, EqPresetCatalog


class EqPresetRules:
    """What an own preset may hold; the curve is judged by the eq node's own rules."""

    @staticmethod
    def s_CheckTitle(raw: object) -> ServiceResult[str]:
        """Return the name without outer spaces, or why it cannot be used."""
        try:
            if not isinstance(raw, str):
                return ServiceResult.s_Err(
                    EqPresetLibraryConstants.MSG_TITLE_TEXT, StatusCode.INVALID_PARAMETER
                )
            title = raw.strip()
            if not EqPresetLibraryConstants.MIN_TITLE_CHARS <= len(title) <= (
                EqPresetLibraryConstants.MAX_TITLE_CHARS
            ):
                return ServiceResult.s_Err(
                    EqPresetLibraryConstants.MSG_TITLE_LENGTH, StatusCode.INVALID_PARAMETER
                )
            refused = EqPresetLibraryConstants.REFUSED_TITLE_CATEGORIES
            if any(unicodedata.category(char) in refused for char in title):
                return ServiceResult.s_Err(
                    EqPresetLibraryConstants.MSG_TITLE_CHARS, StatusCode.INVALID_PARAMETER
                )
            return ServiceResult.s_Ok(title)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def s_CheckCurve(raw: object) -> ServiceResult[dict[str, object]]:
        """Return the curve in the node's canonical form, or what the node would refuse."""
        try:
            keys = EqPresetLibraryConstants.CURVE_KEYS
            if not isinstance(raw, dict) or set(raw) != set(keys):
                return ServiceResult.s_Err(
                    EqPresetLibraryConstants.MSG_CURVE_KEYS, StatusCode.INVALID_PARAMETER
                )
            node_rules = EqParameterConfig()
            curve: dict[str, object] = {}
            for key in keys:
                parsed = node_rules.m_parse(key, raw[key])
                if parsed.m_is_err():
                    return ServiceResult.s_Err(parsed.m_get_message(), parsed.m_get_code())
                curve[key] = parsed.m_get_data()
            consistent = node_rules.m_check_consistency(curve)
            if consistent.m_is_err():
                return ServiceResult.s_Err(consistent.m_get_message(), consistent.m_get_code())
            return ServiceResult.s_Ok(curve)
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass

    @staticmethod
    def s_IsOwnId(raw: object) -> bool:
        """Return True for a text that can be the id of an own preset and names no built-in one."""
        try:
            pattern = EqPresetLibraryConstants.OWN_ID_PATTERN
            if not isinstance(raw, str) or re.fullmatch(pattern, raw) is None:
                return False
            return EqPresetCatalog.s_Find(raw) is None
        except Exception:
            return False
        finally:
            pass
