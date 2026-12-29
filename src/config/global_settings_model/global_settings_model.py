"""Validated global workstation settings snapshot."""

from src.audio import BufferSizePreset
from src.config.enums import HardwareTier, OverarchingPresetId, UsageProfile
from src.config.global_settings_patch import GlobalSettingsPatch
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
            self.__m_monitor_device_name: str = self.s_ReadMonitorName(monitor_device_name)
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

    @staticmethod
    def s_ReadMonitorName(name: str) -> str:
        """Return the name of a monitor device; the old text for the default output reads as ''."""
        try:
            trimmed = name.strip()
            is_default = trimmed == SettingsSchemaConstants.LEGACY_MONITOR_DEVICE_NAME
            return SettingsSchemaConstants.DEFAULT_MONITOR_DEVICE_NAME if is_default else trimmed
        except Exception as exc:
            raise ValueError(f"Unreadable monitor device name: {exc}") from exc
        finally:
            pass

    def m_get_monitor_device_name(self) -> str:
        """Return the name of the monitor device; empty for the default output."""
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

    def m_with_updates(self, patch: dict[str, object]) -> ServiceResult["GlobalSettingsModel"]:
        """Return a new strictly validated GlobalSettingsModel with patch fields applied."""
        try:
            read_res = GlobalSettingsPatch.s_Read(patch)
            read = read_res.m_get_data()
            if read_res.m_is_err() or read is None:
                return ServiceResult.s_Err(
                    read_res.m_get_message(), code=StatusCode.INVALID_PARAMETER
                )

            routing_res = self.__m_routing.m_with_updates(patch)
            next_routing = routing_res.m_get_data()
            if routing_res.m_is_err() or next_routing is None:
                return ServiceResult.s_Err(
                    routing_res.m_get_message(), code=StatusCode.INVALID_PARAMETER
                )

            keys, pick = SettingsJsonKeys, read.m_pick
            return ServiceResult.s_Ok(
                GlobalSettingsModel(
                    app_mode=pick(keys.APP_MODE, self.__m_app_mode),
                    active_overarching=pick(keys.ACTIVE_OVERARCHING, self.__m_active_overarching),
                    hardware_tier=pick(keys.HARDWARE_TIER, self.__m_hardware_tier),
                    input_device_name=pick(keys.INPUT_DEVICE_NAME, self.__m_input_device_name),
                    input_device_host_api=pick(
                        keys.INPUT_DEVICE_HOST_API, self.__m_input_device_host_api
                    ),
                    input_device_index=pick(keys.INPUT_DEVICE_INDEX, self.__m_input_device_index),
                    monitor_device_name=pick(
                        keys.MONITOR_DEVICE_NAME, self.__m_monitor_device_name
                    ),
                    buffer_size=pick(keys.BUFFER_SIZE, self.__m_buffer_size),
                    sample_rate=pick(keys.SAMPLE_RATE, self.__m_sample_rate),
                    output_routing=next_routing,
                    game_warning=pick(keys.GAME_WARNING, self.__m_game_warning),
                    usage_profile=pick(keys.USAGE_PROFILE, self.__m_usage_profile),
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
        except Exception as exc:
            raise RuntimeError("Failed to serialize the global settings") from exc
        finally:
            pass

    def m_get_device_facts(self) -> dict[str, object]:
        """Return the stored audio device choices, for the debug log."""
        try:
            stored = self.m_to_dict()
            keys = (
                SettingsJsonKeys.INPUT_DEVICE_NAME,
                SettingsJsonKeys.INPUT_DEVICE_HOST_API,
                SettingsJsonKeys.MASTER_OUTPUT_DEVICE,
                SettingsJsonKeys.MONITOR_OUTPUT_TARGET,
                SettingsJsonKeys.MONITOR_DEVICE_NAME,
                SettingsJsonKeys.USER_VIRTUAL_OUTPUTS,
                SettingsJsonKeys.SAMPLE_RATE,
                SettingsJsonKeys.BUFFER_SIZE,
            )
            return {key: stored.get(key) for key in keys}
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
