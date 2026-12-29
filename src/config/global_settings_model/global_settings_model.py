"""Validated global workstation settings snapshot."""

from src.audio import BufferSizePreset
from src.config.enums import HardwareTier, OverarchingPresetId, UsageProfile
from src.config.numeric_clamp_helper import NumericClampHelper
from src.config.output_routing_settings import OutputRoutingSettings
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.dsp_core import DspBaseConstants, NodeConfigMode, ServiceResult, StatusCode


class GlobalSettingsModel:
    """Validated global workstation settings snapshot."""

    def __init__(
        self,
        app_mode: NodeConfigMode = NodeConfigMode.BASIC,
        active_overarching: OverarchingPresetId = OverarchingPresetId.CLOSE_BALANCED,
        hardware_tier: HardwareTier = HardwareTier.HIGH,
        input_device_name: str = SettingsSchemaConstants.DEFAULT_INPUT_DEVICE_NAME,
        input_device_host_api: str = SettingsSchemaConstants.DEFAULT_INPUT_HOST_API,
        input_device_index: int | None = None,
        monitor_device_name: str = SettingsSchemaConstants.DEFAULT_MONITOR_DEVICE_NAME,
        buffer_size: BufferSizePreset = BufferSizePreset.LOW_LATENCY,
        sample_rate: int = DspBaseConstants.DEFAULT_SAMPLE_RATE,
        output_routing: OutputRoutingSettings | None = None,
        game_warning: bool = True,
        usage_profile: UsageProfile = UsageProfile.NOT_ASKED,
    ) -> None:
        """Initialize global workstation settings snapshot."""
        try:
            self.__m_app_mode: NodeConfigMode = app_mode
            self.__m_active_overarching: OverarchingPresetId = active_overarching
            self.__m_hardware_tier: HardwareTier = hardware_tier
            self.__m_input_device_name: str = input_device_name
            self.__m_input_device_host_api: str = input_device_host_api
            self.__m_input_device_index: int | None = input_device_index
            self.__m_monitor_device_name: str = monitor_device_name
            self.__m_buffer_size: BufferSizePreset = buffer_size
            self.__m_sample_rate: int = sample_rate
            self.__m_game_warning: bool = game_warning
            self.__m_usage_profile: UsageProfile = usage_profile
            self.__m_routing: OutputRoutingSettings = (
                output_routing if output_routing is not None else OutputRoutingSettings()
            )
        except Exception as exc:
            raise ValueError("Failed to initialize GlobalSettingsModel") from exc
        finally:
            pass

    def m_get_app_mode(self) -> NodeConfigMode:
        """Return primary workstation config mode (BASIC or ADVANCED)."""
        try:
            return self.__m_app_mode
        except Exception:
            return NodeConfigMode.BASIC
        finally:
            pass

    def m_get_active_overarching(self) -> OverarchingPresetId:
        """Return active overarching pipeline preset identifier."""
        try:
            return self.__m_active_overarching
        except Exception:
            return OverarchingPresetId.CLOSE_BALANCED
        finally:
            pass

    def m_get_hardware_tier(self) -> HardwareTier:
        """Return active PC hardware tier policy."""
        try:
            return self.__m_hardware_tier
        except Exception:
            return HardwareTier.HIGH
        finally:
            pass

    def m_is_game_warning_enabled(self) -> bool:
        """Return whether starting a game warns about a demanding denoise model."""
        try:
            return self.__m_game_warning
        except Exception:
            return True
        finally:
            pass

    def m_get_usage_profile(self) -> UsageProfile:
        """Return the answer to the first-start question."""
        try:
            return self.__m_usage_profile
        except Exception:
            return UsageProfile.SKIPPED
        finally:
            pass

    def m_get_input_device_name(self) -> str:
        """Return saved hardware microphone name."""
        try:
            return self.__m_input_device_name
        except Exception:
            return SettingsSchemaConstants.DEFAULT_INPUT_DEVICE_NAME
        finally:
            pass

    def m_get_input_device_host_api(self) -> str:
        """Return saved host API name (e.g. Windows WASAPI)."""
        try:
            return self.__m_input_device_host_api
        except Exception:
            return SettingsSchemaConstants.DEFAULT_INPUT_HOST_API
        finally:
            pass

    def m_get_input_device_index(self) -> int | None:
        """Return last known hardware device index or None."""
        try:
            return self.__m_input_device_index
        except Exception:
            return None
        finally:
            pass

    def m_get_monitor_device_name(self) -> str:
        """Return saved monitor output target label."""
        try:
            return self.__m_monitor_device_name
        except Exception:
            return SettingsSchemaConstants.DEFAULT_MONITOR_DEVICE_NAME
        finally:
            pass

    def m_get_buffer_size(self) -> BufferSizePreset:
        """Return configured block buffer size preset."""
        try:
            return self.__m_buffer_size
        except Exception:
            return BufferSizePreset.LOW_LATENCY
        finally:
            pass

    def m_get_sample_rate(self) -> int:
        """Return configured internal DSP sample rate in Hz."""
        try:
            return self.__m_sample_rate
        except Exception:
            return DspBaseConstants.DEFAULT_SAMPLE_RATE
        finally:
            pass

    def m_get_output_routing(self) -> OutputRoutingSettings:
        """Return master-output destination, monitor target and flagged virtual inputs."""
        try:
            return self.__m_routing
        except Exception:
            return OutputRoutingSettings()
        finally:
            pass

    def m_clone(self) -> "GlobalSettingsModel":
        """Return an independent copy of this GlobalSettingsModel."""
        try:
            return GlobalSettingsModel(
                app_mode=self.__m_app_mode,
                active_overarching=self.__m_active_overarching,
                hardware_tier=self.__m_hardware_tier,
                input_device_name=self.__m_input_device_name,
                input_device_host_api=self.__m_input_device_host_api,
                input_device_index=self.__m_input_device_index,
                monitor_device_name=self.__m_monitor_device_name,
                buffer_size=self.__m_buffer_size,
                sample_rate=self.__m_sample_rate,
                output_routing=self.__m_routing,
                game_warning=self.__m_game_warning,
                usage_profile=self.__m_usage_profile,
            )
        except Exception:
            return GlobalSettingsModel()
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

    def m_with_updates(self, patch: dict[str, object]) -> ServiceResult["GlobalSettingsModel"]:
        """Return a new strictly validated GlobalSettingsModel with patch fields applied."""
        try:
            next_mode = self.__m_app_mode
            if SettingsJsonKeys.APP_MODE in patch:
                parsed_mode = self.s_TryParseMode(patch[SettingsJsonKeys.APP_MODE])
                if parsed_mode is None:
                    return ServiceResult.s_Err(
                        SettingsSchemaConstants.MSG_INVALID_APP_MODE,
                        code=StatusCode.INVALID_PARAMETER,
                    )
                next_mode = parsed_mode

            next_preset = self.__m_active_overarching
            if SettingsJsonKeys.ACTIVE_OVERARCHING in patch:
                parsed_preset = OverarchingPresetId.s_TryFromStr(
                    patch[SettingsJsonKeys.ACTIVE_OVERARCHING]
                )
                if parsed_preset is None:
                    return ServiceResult.s_Err(
                        SettingsSchemaConstants.MSG_INVALID_OVERARCHING,
                        code=StatusCode.INVALID_PARAMETER,
                    )
                next_preset = parsed_preset

            next_tier = self.__m_hardware_tier
            if SettingsJsonKeys.HARDWARE_TIER in patch:
                parsed_tier = HardwareTier.s_TryFromStr(patch[SettingsJsonKeys.HARDWARE_TIER])
                if parsed_tier is None:
                    return ServiceResult.s_Err(
                        SettingsSchemaConstants.MSG_INVALID_HARDWARE_TIER,
                        code=StatusCode.INVALID_PARAMETER,
                    )
                next_tier = parsed_tier

            next_warning = patch.get(SettingsJsonKeys.GAME_WARNING, self.__m_game_warning)
            if not isinstance(next_warning, bool):
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_GAME_WARNING,
                    code=StatusCode.INVALID_PARAMETER,
                )

            next_profile = UsageProfile.s_TryFromStr(
                patch.get(SettingsJsonKeys.USAGE_PROFILE, self.__m_usage_profile.value)
            )
            if next_profile is None:
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_PROFILE,
                    code=StatusCode.INVALID_PARAMETER,
                )

            next_dev_name = self.__m_input_device_name
            if SettingsJsonKeys.INPUT_DEVICE_NAME in patch and isinstance(
                patch[SettingsJsonKeys.INPUT_DEVICE_NAME], str
            ):
                next_dev_name = str(patch[SettingsJsonKeys.INPUT_DEVICE_NAME]).strip()
            elif SettingsJsonKeys.MIC_ALIAS in patch and isinstance(
                patch[SettingsJsonKeys.MIC_ALIAS], str
            ):
                next_dev_name = str(patch[SettingsJsonKeys.MIC_ALIAS]).strip()

            next_host_api = self.__m_input_device_host_api
            if SettingsJsonKeys.INPUT_DEVICE_HOST_API in patch and isinstance(
                patch[SettingsJsonKeys.INPUT_DEVICE_HOST_API], str
            ):
                raw_api = str(patch[SettingsJsonKeys.INPUT_DEVICE_HOST_API]).strip()
                if raw_api:
                    next_host_api = raw_api

            next_dev_idx = self.__m_input_device_index
            if SettingsJsonKeys.INPUT_DEVICE_INDEX in patch:
                raw_idx = patch[SettingsJsonKeys.INPUT_DEVICE_INDEX]
                if raw_idx is None:
                    next_dev_idx = None
                else:
                    parsed_idx = NumericClampHelper.s_ParseInt(raw_idx)
                    if parsed_idx is None:
                        return ServiceResult.s_Err(
                            SettingsSchemaConstants.MSG_INVALID_DEVICE_INDEX,
                            code=StatusCode.INVALID_PARAMETER,
                        )
                    next_dev_idx = parsed_idx

            next_monitor = self.__m_monitor_device_name
            if SettingsJsonKeys.MONITOR_DEVICE_NAME in patch and isinstance(
                patch[SettingsJsonKeys.MONITOR_DEVICE_NAME], str
            ):
                next_monitor = str(patch[SettingsJsonKeys.MONITOR_DEVICE_NAME]).strip()
            elif SettingsJsonKeys.PHONES_ALIAS in patch and isinstance(
                patch[SettingsJsonKeys.PHONES_ALIAS], str
            ):
                next_monitor = str(patch[SettingsJsonKeys.PHONES_ALIAS]).strip()

            next_buf = self.__m_buffer_size
            has_buf_key = (
                SettingsJsonKeys.BUFFER_SIZE in patch or SettingsJsonKeys.BUFFER_ALIAS in patch
            )
            if has_buf_key:
                raw_buf = (
                    patch[SettingsJsonKeys.BUFFER_SIZE]
                    if SettingsJsonKeys.BUFFER_SIZE in patch
                    else patch[SettingsJsonKeys.BUFFER_ALIAS]
                )
                parsed_buf = NumericClampHelper.s_ParseInt(raw_buf)
                preset_buf = (
                    BufferSizePreset.s_FromInt(parsed_buf) if parsed_buf is not None else None
                )
                if preset_buf is None:
                    return ServiceResult.s_Err(
                        SettingsSchemaConstants.MSG_INVALID_BUFFER,
                        code=StatusCode.INVALID_PARAMETER,
                    )
                next_buf = preset_buf

            next_rate = self.__m_sample_rate
            if SettingsJsonKeys.SAMPLE_RATE in patch:
                parsed_rate = NumericClampHelper.s_ParseInt(patch[SettingsJsonKeys.SAMPLE_RATE])
                if (
                    parsed_rate is None
                    or parsed_rate < DspBaseConstants.MIN_SAMPLE_RATE
                    or parsed_rate > DspBaseConstants.MAX_SAMPLE_RATE
                ):
                    return ServiceResult.s_Err(
                        SettingsSchemaConstants.MSG_INVALID_SAMPLE_RATE,
                        code=StatusCode.INVALID_PARAMETER,
                    )
                next_rate = parsed_rate

            routing_res = self.__m_routing.m_with_updates(patch)
            next_routing = routing_res.m_get_data()
            if routing_res.m_is_err() or next_routing is None:
                return ServiceResult.s_Err(
                    routing_res.m_get_message(), code=StatusCode.INVALID_PARAMETER
                )

            return ServiceResult.s_Ok(
                GlobalSettingsModel(
                    app_mode=next_mode,
                    active_overarching=next_preset,
                    hardware_tier=next_tier,
                    input_device_name=next_dev_name,
                    input_device_host_api=next_host_api,
                    input_device_index=next_dev_idx,
                    monitor_device_name=next_monitor,
                    buffer_size=next_buf,
                    sample_rate=next_rate,
                    output_routing=next_routing,
                    game_warning=next_warning,
                    usage_profile=next_profile,
                )
            )
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{SettingsSchemaConstants.MSG_INVALID_GLOBAL_SECTION}: {exc}",
                code=StatusCode.INVALID_PARAMETER,
            )
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Serialize global settings to canonical JSON dictionary."""
        try:
            return {
                SettingsJsonKeys.APP_MODE: self.__m_app_mode.value,
                SettingsJsonKeys.ACTIVE_OVERARCHING: self.__m_active_overarching.value,
                SettingsJsonKeys.HARDWARE_TIER: self.__m_hardware_tier.value,
                SettingsJsonKeys.GAME_WARNING: self.__m_game_warning,
                SettingsJsonKeys.USAGE_PROFILE: self.__m_usage_profile.value,
                SettingsJsonKeys.INPUT_DEVICE_NAME: self.__m_input_device_name,
                SettingsJsonKeys.INPUT_DEVICE_HOST_API: self.__m_input_device_host_api,
                SettingsJsonKeys.INPUT_DEVICE_INDEX: self.__m_input_device_index,
                SettingsJsonKeys.MONITOR_DEVICE_NAME: self.__m_monitor_device_name,
                SettingsJsonKeys.BUFFER_SIZE: self.__m_buffer_size.value,
                SettingsJsonKeys.SAMPLE_RATE: self.__m_sample_rate,
                **self.__m_routing.m_to_dict(),
            }
        except Exception:
            return {}
        finally:
            pass

    @staticmethod
    def s_FromDict(data: object) -> ServiceResult["GlobalSettingsModel"]:
        """Parse GlobalSettingsModel strictly from JSON dictionary."""
        try:
            if not isinstance(data, dict):
                return ServiceResult.s_Err(
                    SettingsSchemaConstants.MSG_INVALID_GLOBAL_SECTION,
                    code=StatusCode.INVALID_PARAMETER,
                )
            return GlobalSettingsModel().m_with_updates(data)
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{SettingsSchemaConstants.MSG_INVALID_GLOBAL_SECTION}: {exc}",
                code=StatusCode.INVALID_PARAMETER,
            )
        finally:
            pass

    @staticmethod
    def s_FromDictLenient(data: object) -> tuple["GlobalSettingsModel", list[str]]:
        """Parse GlobalSettingsModel per-field, preserving valid fields and warning on bad ones."""
        try:
            if not isinstance(data, dict):
                return (
                    GlobalSettingsModel(),
                    [SettingsSchemaConstants.MSG_INVALID_GLOBAL_SECTION],
                )

            current = GlobalSettingsModel()
            warnings: list[str] = []
            for field_key, field_val in data.items():
                single_res = current.m_with_updates({str(field_key): field_val})
                updated = single_res.m_get_data()
                if single_res.m_is_ok() and updated is not None:
                    current = updated
                else:
                    warnings.append(
                        SettingsSchemaConstants.MSG_GLOBAL_FIELD_REJECTED.format(
                            key=field_key, reason=single_res.m_get_message()
                        )
                    )
            return (current, warnings)
        except Exception as exc:
            return (
                GlobalSettingsModel(),
                [f"{SettingsSchemaConstants.MSG_INVALID_GLOBAL_SECTION}: {exc}"],
            )
        finally:
            pass
