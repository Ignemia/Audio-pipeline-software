"""One preset the user saved."""

from copy import deepcopy

from src.config.eq_preset_library_constants import EqPresetLibraryConstants
from src.config.eq_preset_rules import EqPresetRules
from src.dsp_core import ServiceResult, StatusCode


class EqOwnPreset:
    """Id, name, curve and hidden flag of a saved preset; never changed in place."""

    def __init__(
        self, preset_id: str, title: str, curve: dict[str, object], hidden: bool = False
    ) -> None:
        """Keep values that EqPresetRules has already accepted."""
        try:
            self.__m_id: str = preset_id
            self.__m_title: str = title
            self.__m_curve: dict[str, object] = deepcopy(curve)
            self.__m_hidden: bool = hidden
        except Exception as exc:
            raise ValueError("Failed to initialize EqOwnPreset") from exc
        finally:
            pass

    def m_get_id(self) -> str:
        """Return the id made by the app."""
        try:
            return self.__m_id
        except Exception:
            return ""
        finally:
            pass

    def m_get_title(self) -> str:
        """Return the name the user gave."""
        try:
            return self.__m_title
        except Exception:
            return ""
        finally:
            pass

    def m_get_curve(self) -> dict[str, object]:
        """Return a copy of the saved curve."""
        try:
            return deepcopy(self.__m_curve)
        except Exception:
            return {}
        finally:
            pass

    def m_is_hidden(self) -> bool:
        """Return True when the user hid it from the list."""
        try:
            return self.__m_hidden
        except Exception:
            return False
        finally:
            pass

    def m_with_updates(self, title: str | None = None, hidden: bool | None = None) -> "EqOwnPreset":
        """Return a copy with another name or hidden flag."""
        try:
            return EqOwnPreset(
                self.__m_id,
                self.__m_title if title is None else title,
                self.__m_curve,
                self.__m_hidden if hidden is None else hidden,
            )
        except Exception as exc:
            raise ValueError("Failed to update EqOwnPreset") from exc
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Return the form used in the settings file and by the API."""
        try:
            return {
                EqPresetLibraryConstants.KEY_ID: self.__m_id,
                EqPresetLibraryConstants.KEY_TITLE: self.__m_title,
                EqPresetLibraryConstants.KEY_HIDDEN: self.__m_hidden,
                EqPresetLibraryConstants.KEY_CURVE: deepcopy(self.__m_curve),
            }
        except Exception:
            return {}
        finally:
            pass

    @staticmethod
    def s_FromDict(raw: object) -> ServiceResult["EqOwnPreset"]:
        """Read one saved entry; any wrong part refuses the whole entry."""
        try:
            keys = EqPresetLibraryConstants
            invalid = StatusCode.INVALID_PARAMETER
            if not isinstance(raw, dict):
                return ServiceResult.s_Err(keys.MSG_ENTRY, invalid)
            preset_id = raw.get(keys.KEY_ID)
            if not isinstance(preset_id, str) or not EqPresetRules.s_IsOwnId(preset_id):
                return ServiceResult.s_Err(keys.MSG_ID, invalid)
            hidden = raw.get(keys.KEY_HIDDEN, False)
            if not isinstance(hidden, bool):
                return ServiceResult.s_Err(keys.MSG_HIDDEN_FLAG, invalid)
            title_res = EqPresetRules.s_CheckTitle(raw.get(keys.KEY_TITLE))
            title = title_res.m_get_data()
            if title_res.m_is_err() or title is None:
                return ServiceResult.s_Err(title_res.m_get_message(), invalid)
            curve_res = EqPresetRules.s_CheckCurve(raw.get(keys.KEY_CURVE))
            curve = curve_res.m_get_data()
            if curve_res.m_is_err() or curve is None:
                return ServiceResult.s_Err(curve_res.m_get_message(), invalid)
            return ServiceResult.s_Ok(EqOwnPreset(preset_id, title, curve, hidden))
        except Exception as exc:
            return ServiceResult.s_Err(str(exc), StatusCode.ERROR)
        finally:
            pass
