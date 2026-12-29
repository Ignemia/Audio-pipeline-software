"""Reads the fields of one update of the global settings."""

from collections.abc import Callable
from typing import TypeVar, cast

from src.audio import BufferSizePreset
from src.config.enums import HardwareTier, OverarchingPresetId, UsageProfile
from src.config.global_settings_patch.enums import PatchValue
from src.config.numeric_clamp_helper import NumericClampHelper
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.dsp_core import DspBaseConstants, NodeConfigMode, ServiceResult, StatusCode

FieldValue = TypeVar("FieldValue")


class GlobalSettingsPatch:
    """The usable fields of one update, by the JSON key of the field."""

    def __init__(self, values: dict[str, object]) -> None:
        """values holds the parsed value of every field that the update changes."""
        try:
            self.__m_values: dict[str, object] = values
        except Exception as exc:
            raise ValueError("Failed to initialize GlobalSettingsPatch") from exc
        finally:
            pass

    def m_pick(self, key: str, current: FieldValue) -> FieldValue:
        """Return the new value of a field, or current when the update leaves it alone."""
        try:
            return cast(FieldValue, self.__m_values.get(key, current))
        except Exception as exc:
            raise RuntimeError("Failed to pick a settings value") from exc
        finally:
            pass

    @staticmethod
    def s_Read(patch: dict[str, object]) -> ServiceResult["GlobalSettingsPatch"]:
        """Parse every known field; the first refused one that is not ignored fails."""
        try:
            values: dict[str, object] = {}
            for field_key, aliases, read, message in GlobalSettingsPatch.s_Fields():
                for name in (key for key in (field_key, *aliases) if key in patch):
                    value = read(patch[name])
                    if value is not PatchValue.REFUSED:
                        values[field_key] = value
                        break
                    if message is not None:
                        return ServiceResult.s_Err(message, code=StatusCode.INVALID_PARAMETER)
            return ServiceResult.s_Ok(GlobalSettingsPatch(values))
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{SettingsSchemaConstants.MSG_INVALID_GLOBAL_SECTION}: {exc}",
                code=StatusCode.INVALID_PARAMETER,
            )
        finally:
            pass

    @staticmethod
    def s_Fields() -> tuple[
        tuple[str, tuple[str, ...], Callable[[object], object], str | None], ...
    ]:
        """Return (key, aliases, reader, message) per field, in the order they are checked.

        A field without a message ignores a value that it cannot use.
        """
        try:
            keys, texts = SettingsJsonKeys, SettingsSchemaConstants
            own = GlobalSettingsPatch
            return (
                (keys.APP_MODE, (), own.s_ReadMode, texts.MSG_INVALID_APP_MODE),
                (keys.ACTIVE_OVERARCHING, (), own.s_ReadPreset, texts.MSG_INVALID_OVERARCHING),
                (keys.HARDWARE_TIER, (), own.s_ReadTier, texts.MSG_INVALID_HARDWARE_TIER),
                (keys.GAME_WARNING, (), own.s_ReadFlag, texts.MSG_INVALID_GAME_WARNING),
                (keys.USAGE_PROFILE, (), own.s_ReadProfile, texts.MSG_INVALID_PROFILE),
                (keys.INPUT_DEVICE_NAME, (keys.MIC_ALIAS,), own.s_ReadText, None),
                (keys.INPUT_DEVICE_HOST_API, (), own.s_ReadFilledText, None),
                (keys.INPUT_DEVICE_INDEX, (), own.s_ReadIndex, texts.MSG_INVALID_DEVICE_INDEX),
                (keys.MONITOR_DEVICE_NAME, (keys.PHONES_ALIAS,), own.s_ReadText, None),
                (keys.BUFFER_SIZE, (keys.BUFFER_ALIAS,), own.s_ReadBuffer,
                 texts.MSG_INVALID_BUFFER),
                (keys.SAMPLE_RATE, (), own.s_ReadRate, texts.MSG_INVALID_SAMPLE_RATE),
            )
        except Exception as exc:
            raise RuntimeError("Failed to list the global settings fields") from exc
        finally:
            pass

    @staticmethod
    def s_TryParseMode(raw: object) -> NodeConfigMode | None:
        """Parse 'basic' or 'adv' strictly, returning None if unrecognized."""
        try:
            if isinstance(raw, str):
                norm = raw.strip().lower()
                if norm == NodeConfigMode.ADVANCED.value:
                    return NodeConfigMode.ADVANCED
                if norm == NodeConfigMode.BASIC.value:
                    return NodeConfigMode.BASIC
            return None
        except Exception:
            return None
        finally:
            pass

    @staticmethod
    def s_ReadMode(raw: object) -> object:
        """Read a config mode."""
        try:
            mode = GlobalSettingsPatch.s_TryParseMode(raw)
            return PatchValue.REFUSED if mode is None else mode
        except Exception:
            return PatchValue.REFUSED
        finally:
            pass

    @staticmethod
    def s_ReadPreset(raw: object) -> object:
        """Read an overarching preset id."""
        try:
            preset = OverarchingPresetId.s_TryFromStr(raw)
            return PatchValue.REFUSED if preset is None else preset
        except Exception:
            return PatchValue.REFUSED
        finally:
            pass

    @staticmethod
    def s_ReadTier(raw: object) -> object:
        """Read a hardware tier."""
        try:
            tier = HardwareTier.s_TryFromStr(raw)
            return PatchValue.REFUSED if tier is None else tier
        except Exception:
            return PatchValue.REFUSED
        finally:
            pass

    @staticmethod
    def s_ReadProfile(raw: object) -> object:
        """Read a usage profile."""
        try:
            profile = UsageProfile.s_TryFromStr(raw)
            return PatchValue.REFUSED if profile is None else profile
        except Exception:
            return PatchValue.REFUSED
        finally:
            pass

    @staticmethod
    def s_ReadFlag(raw: object) -> object:
        """Read a yes/no value."""
        try:
            return raw if isinstance(raw, bool) else PatchValue.REFUSED
        except Exception:
            return PatchValue.REFUSED
        finally:
            pass

    @staticmethod
    def s_ReadText(raw: object) -> object:
        """Read a text without the spaces around it."""
        try:
            return raw.strip() if isinstance(raw, str) else PatchValue.REFUSED
        except Exception:
            return PatchValue.REFUSED
        finally:
            pass

    @staticmethod
    def s_ReadFilledText(raw: object) -> object:
        """Read a text that is not blank."""
        try:
            text = raw.strip() if isinstance(raw, str) else ""
            return text or PatchValue.REFUSED
        except Exception:
            return PatchValue.REFUSED
        finally:
            pass

    @staticmethod
    def s_ReadIndex(raw: object) -> object:
        """Read a device index; null means that no index is known."""
        try:
            if raw is None:
                return None
            index = NumericClampHelper.s_ParseInt(raw)
            return PatchValue.REFUSED if index is None else index
        except Exception:
            return PatchValue.REFUSED
        finally:
            pass

    @staticmethod
    def s_ReadBuffer(raw: object) -> object:
        """Read a buffer size that is one of the presets."""
        try:
            size = NumericClampHelper.s_ParseInt(raw)
            preset = BufferSizePreset.s_FromInt(size) if size is not None else None
            return PatchValue.REFUSED if preset is None else preset
        except Exception:
            return PatchValue.REFUSED
        finally:
            pass

    @staticmethod
    def s_ReadRate(raw: object) -> object:
        """Read a sample rate in the supported range."""
        try:
            rate = NumericClampHelper.s_ParseInt(raw)
            lowest, highest = DspBaseConstants.MIN_SAMPLE_RATE, DspBaseConstants.MAX_SAMPLE_RATE
            usable = rate is not None and lowest <= rate <= highest
            return rate if usable else PatchValue.REFUSED
        except Exception:
            return PatchValue.REFUSED
        finally:
            pass
