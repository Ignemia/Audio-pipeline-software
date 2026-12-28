"""Persisted server-side output routing: master destination, monitor target, flagged inputs."""

from src.audio import MonitorOutputTarget, VirtualCableDetector
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.dsp_core import ServiceResult, StatusCode


class OutputRoutingSettings:
    """Master-output destination (D5 default None = ''), monitor target and user virtual inputs."""

    MONITOR_TARGETS: tuple[str, ...] = (
        MonitorOutputTarget.BROWSER_PAGE.value,
        MonitorOutputTarget.HARDWARE_DEVICE.value,
    )
    KEYS: tuple[str, ...] = (
        SettingsJsonKeys.MASTER_OUTPUT_DEVICE,
        SettingsJsonKeys.MONITOR_OUTPUT_TARGET,
        SettingsJsonKeys.USER_VIRTUAL_OUTPUTS,
    )

    def __init__(
        self,
        master_output_device: str = "",
        monitor_output_target: str = MonitorOutputTarget.BROWSER_PAGE.value,
        user_virtual_outputs: tuple[str, ...] = (),
    ) -> None:
        """Initialize routing values; the legacy 'VB-Cable In' destination reads as None."""
        try:
            dest = master_output_device.strip()
            if dest == SettingsSchemaConstants.LEGACY_DEFAULT_DEST:
                dest = ""
            self.__m_master_output_device: str = dest
            self.__m_monitor_output_target: str = (
                monitor_output_target
                if monitor_output_target in self.MONITOR_TARGETS
                else MonitorOutputTarget.BROWSER_PAGE.value
            )
            self.__m_user_virtual_outputs: tuple[str, ...] = VirtualCableDetector.s_NormalizeFlags(
                user_virtual_outputs
            )
        except Exception as exc:
            raise ValueError("Failed to initialize OutputRoutingSettings") from exc
        finally:
            pass

    def m_get_master_output_device(self) -> str:
        """Return the master-output destination device name ('' = None)."""
        try:
            return self.__m_master_output_device
        except Exception:
            return ""
        finally:
            pass

    def m_get_monitor_output_target(self) -> MonitorOutputTarget:
        """Return where the live monitor plays: the browser page or a server-opened device."""
        try:
            return MonitorOutputTarget(self.__m_monitor_output_target)
        except Exception:
            return MonitorOutputTarget.BROWSER_PAGE
        finally:
            pass

    def m_get_user_virtual_outputs(self) -> tuple[str, ...]:
        """Return output device names the user flagged as virtual inputs."""
        try:
            return self.__m_user_virtual_outputs
        except Exception:
            return ()
        finally:
            pass

    def m_with_updates(self, patch: dict[str, object]) -> ServiceResult["OutputRoutingSettings"]:
        """Return a validated copy with any routing keys in patch applied."""
        try:
            dest = self.__m_master_output_device
            if SettingsJsonKeys.MASTER_OUTPUT_DEVICE in patch:
                raw_dest = patch[SettingsJsonKeys.MASTER_OUTPUT_DEVICE]
                if raw_dest is not None and not isinstance(raw_dest, str):
                    return OutputRoutingSettings.c_RejectField(
                        SettingsJsonKeys.MASTER_OUTPUT_DEVICE
                    )
                dest = raw_dest or ""
            target = self.__m_monitor_output_target
            if SettingsJsonKeys.MONITOR_OUTPUT_TARGET in patch:
                raw_target = patch[SettingsJsonKeys.MONITOR_OUTPUT_TARGET]
                if not isinstance(raw_target, str) or raw_target not in self.MONITOR_TARGETS:
                    return OutputRoutingSettings.c_RejectField(
                        SettingsJsonKeys.MONITOR_OUTPUT_TARGET
                    )
                target = raw_target
            flags = self.__m_user_virtual_outputs
            if SettingsJsonKeys.USER_VIRTUAL_OUTPUTS in patch:
                raw_flags = patch[SettingsJsonKeys.USER_VIRTUAL_OUTPUTS]
                if not isinstance(raw_flags, (list, tuple)) or not all(
                    isinstance(item, str) for item in raw_flags
                ):
                    return OutputRoutingSettings.c_RejectField(
                        SettingsJsonKeys.USER_VIRTUAL_OUTPUTS
                    )
                flags = tuple(str(item) for item in raw_flags)
            return ServiceResult.s_Ok(OutputRoutingSettings(dest, target, flags))
        except Exception as exc:
            return ServiceResult.s_Err(
                f"{SettingsSchemaConstants.MSG_INVALID_GLOBAL_SECTION}: {exc}",
                code=StatusCode.INVALID_PARAMETER,
            )
        finally:
            pass

    @staticmethod
    def c_RejectField(key: str) -> ServiceResult["OutputRoutingSettings"]:
        """Return the invalid-field error for key."""
        try:
            detail = SettingsSchemaConstants.MSG_INVALID_KEY.format(key=key)
            return ServiceResult.s_Err(
                f"{SettingsSchemaConstants.MSG_INVALID_GLOBAL_SECTION}: {detail}",
                code=StatusCode.INVALID_PARAMETER,
            )
        except Exception:
            return ServiceResult.s_Err(
                SettingsSchemaConstants.MSG_INVALID_ROUTING_FIELD,
                code=StatusCode.INVALID_PARAMETER,
            )
        finally:
            pass

    def m_to_dict(self) -> dict[str, object]:
        """Serialize routing fields into the flat global-settings dictionary shape."""
        try:
            return {
                SettingsJsonKeys.MASTER_OUTPUT_DEVICE: self.__m_master_output_device,
                SettingsJsonKeys.MONITOR_OUTPUT_TARGET: self.__m_monitor_output_target,
                SettingsJsonKeys.USER_VIRTUAL_OUTPUTS: list(self.__m_user_virtual_outputs),
            }
        except Exception:
            return {}
        finally:
            pass
