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

    def m_with_updates(self, patch: dict[str, object]) -> ServiceResult["UiWindowSettings"]:
        """Return a clamped copy with the sizes named in patch, under either spelling."""
        try:
            sizes: list[int] = []
            for key, alias, current in (
                (
                    SettingsJsonKeys.WINDOW_WIDTH,
                    SettingsJsonKeys.WIDTH_ALIAS,
                    self.__m_window_width,
                ),
                (
                    SettingsJsonKeys.WINDOW_HEIGHT,
                    SettingsJsonKeys.HEIGHT_ALIAS,
                    self.__m_window_height,
                ),
            ):
                used = key if key in patch else alias
                if used not in patch:
                    sizes.append(current)
                    continue
                parsed = NumericClampHelper.s_ParseInt(patch[used])
                if parsed is None:
                    return ServiceResult.s_Err(
                        SettingsSchemaConstants.MSG_INVALID_UI_DIMENSIONS,
                        code=StatusCode.INVALID_PARAMETER,
                    )
                sizes.append(parsed)
            width, height = sizes
            return ServiceResult.s_Ok(UiWindowSettings(window_width=width, window_height=height))
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{SettingsSchemaConstants.MSG_INVALID_UI_PAYLOAD}: {exc}",
                code=StatusCode.INVALID_PARAMETER,
            )
        finally:
            pass

    @staticmethod
    def s_FromDict(data: object) -> ServiceResult["UiWindowSettings"]:
        """Parse and clamp UI window dimensions; a missing or null size is the default."""
        try:
            if not isinstance(data, dict):
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_UI_PAYLOAD,
                    code=StatusCode.INVALID_PARAMETER,
                )
            given = {str(key): value for key, value in data.items() if value is not None}
            return UiWindowSettings().m_with_updates(given)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{SettingsSchemaConstants.MSG_INVALID_UI_PAYLOAD}: {exc}",
                code=StatusCode.INVALID_PARAMETER,
            )
        finally:
            pass
