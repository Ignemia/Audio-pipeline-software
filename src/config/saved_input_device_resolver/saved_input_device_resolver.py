"""Finds the microphone of the settings file among the devices of this computer."""

from src.audio import AudioDeviceDirection, DeviceDiscoveryService
from src.config.global_settings_model import GlobalSettingsModel
from src.config.saved_microphone_match import SavedMicrophoneMatch
from src.config.state_store_constants import StateStoreConstants
from src.diagnostics import LoggedFailure, RuntimeEventCategory


class SavedInputDeviceResolver:
    """A missing microphone is replaced by the default one, or awaited; a warning names it."""

    def __init__(self, discovery: DeviceDiscoveryService) -> None:
        """Bind the device list."""
        try:
            self.__m_discovery: DeviceDiscoveryService = discovery
        except Exception as exc:
            raise ValueError("Failed to initialize SavedInputDeviceResolver") from exc
        finally:
            pass

    def m_resolve(
        self, global_cfg: GlobalSettingsModel, is_input_lost: bool = False
    ) -> SavedMicrophoneMatch:
        """Find the saved microphone among the devices found so far; the caller scans.

        Search order: name with host API, name, number if no name was saved, OS default. While
        the engine waits for a lost microphone, a missing named one is awaited, not replaced.
        """
        try:
            discovery = self.__m_discovery
            target_rate = global_cfg.m_get_sample_rate()
            saved_name = global_cfg.m_get_input_device_name().strip()
            saved_idx = global_cfg.m_get_input_device_index()

            found = None
            if saved_name:
                found = discovery.m_find_device_by_name(
                    saved_name, AudioDeviceDirection.INPUT, global_cfg.m_get_input_device_host_api()
                ).m_get_data()
            elif saved_idx is not None:
                by_idx = discovery.m_find_device_by_index(saved_idx).m_get_data()
                if by_idx is not None and by_idx.m_is_input_capable():
                    found = by_idx

            warning: str | None = None
            if found is None:
                is_awaited = is_input_lost and bool(saved_name)
                if saved_name or saved_idx is not None:
                    label = f"'{saved_name}'" if saved_name else f"(number {saved_idx})"
                    outcome = (
                        StateStoreConstants.MSG_SAVED_MIC_AWAITED_SUFFIX
                        if is_awaited
                        else StateStoreConstants.MSG_SAVED_MIC_FALLBACK_SUFFIX
                    )
                    prefix = StateStoreConstants.MSG_SAVED_MIC_MISSING_PREFIX
                    warning = f"{prefix} {label}; {outcome}"
                if is_awaited:
                    return SavedMicrophoneMatch(None, target_rate, warning)
                found = discovery.m_get_default_input().m_get_data()
            if found is None:
                return SavedMicrophoneMatch(None, target_rate, warning)
            rate = found.m_pick_rate(target_rate) or target_rate
            return SavedMicrophoneMatch(found.m_index, rate, warning)
        except Exception as exc:
            warning = LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.DEVICE, StateStoreConstants.MSG_DEVICE_LOOKUP_FAILED
            ).m_get_message()
            return SavedMicrophoneMatch(None, global_cfg.m_get_sample_rate(), warning, True)
        finally:
            pass
