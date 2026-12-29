"""Immutable clamped 2D coordinate for a node card on the browser canvas."""

from src.config.numeric_clamp_helper import NumericClampHelper
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import ServiceResult, StatusCode


class NodePosition2D:
    """Immutable clamped 2D coordinate for a node card on the browser canvas."""

    def __init__(self, x: float, y: float) -> None:
        """Initialize clamped 2D canvas coordinates."""
        try:
            self.__m_x: float = NumericClampHelper.s_ClampFloat(
                float(x),
                SettingsSchemaConstants.MIN_NODE_POS_COORD,
                SettingsSchemaConstants.MAX_NODE_POS_COORD,
            )
            self.__m_y: float = NumericClampHelper.s_ClampFloat(
                float(y),
                SettingsSchemaConstants.MIN_NODE_POS_COORD,
                SettingsSchemaConstants.MAX_NODE_POS_COORD,
            )
        except Exception as exc:
            raise ValueError("Failed to initialize NodePosition2D") from exc
        finally:
            pass

    def m_get_x(self) -> float:
        """Return clamped horizontal coordinate."""
        try:
            return self.__m_x
        except Exception:
            return SettingsSchemaConstants.MIN_NODE_POS_COORD
        finally:
            pass

    def m_get_y(self) -> float:
        """Return clamped vertical coordinate."""
        try:
            return self.__m_y
        except Exception:
            return SettingsSchemaConstants.MIN_NODE_POS_COORD
        finally:
            pass

    def m_to_dict(self) -> dict[str, float]:
        """Serialize coordinate to JSON dictionary."""
        try:
            return {
                SettingsJsonKeys.X: round(
                    self.__m_x, SettingsSchemaConstants.COORD_ROUND_DIGITS
                ),
                SettingsJsonKeys.Y: round(
                    self.__m_y, SettingsSchemaConstants.COORD_ROUND_DIGITS
                ),
            }
        except Exception as exc:
            raise RuntimeError("Failed to serialize a card place") from exc
        finally:
            pass

    @staticmethod
    def s_FromDict(data: object) -> ServiceResult["NodePosition2D"]:
        """Parse and clamp a 2D coordinate dictionary."""
        try:
            if not isinstance(data, dict):
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_POSITION_ENTRY,
                    code=StatusCode.INVALID_PARAMETER,
                )
            parsed_x = NumericClampHelper.s_ParseFloat(data.get(SettingsJsonKeys.X))
            parsed_y = NumericClampHelper.s_ParseFloat(data.get(SettingsJsonKeys.Y))
            if parsed_x is None or parsed_y is None:
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_POSITION_COORDS,
                    code=StatusCode.INVALID_PARAMETER,
                )
            return ServiceResult.s_Ok(NodePosition2D(x=parsed_x, y=parsed_y))
        except Exception as exc:
            return LoggedFailure.s_Answer(
                SettingsSchemaConstants.MSG_INVALID_POSITION_ENTRY,
                exc,
                RuntimeEventCategory.SETTINGS,
                code=StatusCode.INVALID_PARAMETER,
            )
        finally:
            pass
