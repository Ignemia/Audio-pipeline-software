"""Finds the microphone of the settings file among the devices of this computer."""

from src.audio import AudioDeviceDirection, DeviceDiscoveryService
from src.config.global_settings_model import GlobalSettingsModel
from src.config.state_store_constants import StateStoreConstants


class SavedInputDeviceResolver:
    """A missing microphone is replaced by the default one, with a warning that names it."""

    def __init__(self, discovery: DeviceDiscoveryService) -> None:
        """Bind the device list."""
        try:
            self.__m_discovery: DeviceDiscoveryService = discovery
        except Exception as exc:
            raise ValueError("Failed to initialize SavedInputDeviceResolver") from exc
        finally:
            pass

    def m_resolve(self, global_cfg: GlobalSettingsModel) -> tuple[int | None, int, str | None]:
        """Return (device number, sample rate, warning) of the saved microphone.

        Search order: name with host API, name, number if no name was saved, OS default.
        """
        try:
            discovery = self.__m_discovery
            target_rate = global_cfg.m_get_sample_rate()
            if not discovery.m_get_cached_devices():
                scan = discovery.m_scan_devices()
                if scan.m_is_err():
                    failed = StateStoreConstants.MSG_DEVICE_SCAN_FAILED
                    return (None, target_rate, f"{failed}: {scan.m_get_message()}")

            saved_name = global_cfg.m_get_input_device_name().strip()
            saved_api = global_cfg.m_get_input_device_host_api().strip()
            saved_idx = global_cfg.m_get_input_device_index()
            inputs = discovery.m_get_input_devices()

            found = None
            if saved_name:
                name_lower = saved_name.lower()
                api_lower = saved_api.lower()
                found = next(
                    (
                        dev
                        for dev in inputs
                        if dev.m_name.lower() == name_lower
                        and (not api_lower or dev.m_host_api.value.lower() == api_lower)
                    ),
                    None,
                )
                if found is None:
                    found = discovery.m_find_device_by_name(
                        saved_name,
                        AudioDeviceDirection.INPUT,
                    ).m_get_data()
            elif saved_idx is not None:
                by_idx = discovery.m_find_device_by_index(saved_idx).m_get_data()
                if by_idx is not None and by_idx.m_is_input_capable():
                    found = by_idx

            warning: str | None = None
            if found is None:
                if saved_name or saved_idx is not None:
                    label = f"'{saved_name}'" if saved_name else f"(number {saved_idx})"
                    warning = (
                        f"{StateStoreConstants.MSG_SAVED_MIC_MISSING_PREFIX} {label}; "
                        f"{StateStoreConstants.MSG_SAVED_MIC_FALLBACK_SUFFIX}"
                    )
                found = discovery.m_get_default_input().m_get_data()
            if found is None:
                return (None, target_rate, warning)
            return (found.m_index, found.m_pick_rate(target_rate) or target_rate, warning)
        except Exception as exc:
            warning = f"{StateStoreConstants.MSG_DEVICE_LOOKUP_FAILED}: {exc}"
            return (None, global_cfg.m_get_sample_rate(), warning)
        finally:
            pass
