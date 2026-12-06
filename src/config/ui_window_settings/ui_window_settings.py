"""Immutable validated desktop window bounds matching UI layout limits."""

from src.config.numeric_clamp_helper import NumericClampHelper
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.dsp_core import ServiceResult, StatusCode


class UiWindowSettings:
    """Immutable validated desktop window bounds."""

    def __init__(
        self,
        window_width: int = SettingsSchemaConstants.DEFAULT_WINDOW_WIDTH,
        window_height: int = SettingsSchemaConstants.DEFAULT_WINDOW_HEIGHT,
    ) -> None:
        """Initialize clamped desktop window dimensions."""
        try:
            self.__m_window_width: int = NumericClampHelper.s_ClampInt(
                window_width,
                SettingsSchemaConstants.MIN_WINDOW_WIDTH,
                SettingsSchemaConstants.MAX_WINDOW_WIDTH,
            )
            self.__m_window_height: int = NumericClampHelper.s_ClampInt(
                window_height,
                SettingsSchemaConstants.MIN_WINDOW_HEIGHT,
                SettingsSchemaConstants.MAX_WINDOW_HEIGHT,
            )
        except Exception as exc:
            raise ValueError("Failed to initialize UiWindowSettings") from exc
        finally:
            pass

    def m_get_width(self) -> int:
        """Return clamped window width in pixels."""
        try:
            return self.__m_window_width
        except Exception:
            return SettingsSchemaConstants.DEFAULT_WINDOW_WIDTH
        finally:
            pass

    def m_get_height(self) -> int:
        """Return clamped window height in pixels."""
        try:
            return self.__m_window_height
        except Exception:
            return SettingsSchemaConstants.DEFAULT_WINDOW_HEIGHT
        finally:
            pass

    def m_to_dict(self) -> dict[str, int]:
        """Serialize UI window dimensions."""
        try:
            return {
                SettingsJsonKeys.WINDOW_WIDTH: self.__m_window_width,
                SettingsJsonKeys.WINDOW_HEIGHT: self.__m_window_height,
            }
        except Exception:
            return {
                SettingsJsonKeys.WINDOW_WIDTH: SettingsSchemaConstants.DEFAULT_WINDOW_WIDTH,
                SettingsJsonKeys.WINDOW_HEIGHT: SettingsSchemaConstants.DEFAULT_WINDOW_HEIGHT,
            }
        finally:
            pass

    @staticmethod
    def s_FromDict(data: object) -> ServiceResult["UiWindowSettings"]:
        """Parse and clamp UI window dimensions, accepting canonical or alias keys."""
        try:
            if not isinstance(data, dict):
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_UI_PAYLOAD,
                    code=StatusCode.INVALID_PARAMETER,
                )
            raw_w = (
                data[SettingsJsonKeys.WINDOW_WIDTH]
                if SettingsJsonKeys.WINDOW_WIDTH in data
                else data.get(SettingsJsonKeys.WIDTH_ALIAS)
            )
            raw_h = (
                data[SettingsJsonKeys.WINDOW_HEIGHT]
                if SettingsJsonKeys.WINDOW_HEIGHT in data
                else data.get(SettingsJsonKeys.HEIGHT_ALIAS)
            )

            parsed_w = NumericClampHelper.s_ParseInt(raw_w)
            parsed_h = NumericClampHelper.s_ParseInt(raw_h)
            if (raw_w is not None and parsed_w is None) or (
                raw_h is not None and parsed_h is None
            ):
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_UI_DIMENSIONS,
                    code=StatusCode.INVALID_PARAMETER,
                )

            width = (
                parsed_w
                if parsed_w is not None
                else SettingsSchemaConstants.DEFAULT_WINDOW_WIDTH
            )
            height = (
                parsed_h
                if parsed_h is not None
                else SettingsSchemaConstants.DEFAULT_WINDOW_HEIGHT
            )
            return ServiceResult.s_Ok(UiWindowSettings(window_width=width, window_height=height))
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{SettingsSchemaConstants.MSG_INVALID_UI_PAYLOAD}: {exc}",
                code=StatusCode.INVALID_PARAMETER,
            )
        finally:
            pass
