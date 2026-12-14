"""Device lookup helpers for SettingsRuntimeHydrator."""

from src.audio import AudioDeviceDirection, AudioDeviceInfo, DeviceDiscoveryService
from src.config.global_settings_model import GlobalSettingsModel
from src.config.node_settings_model import NodeSettingsModel
from src.config.state_store_constants import StateStoreConstants
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_graph import AudioGraphService


def Config_Pick_Device_Rate(device: AudioDeviceInfo, target_rate: int) -> int:
    """Select target_rate if device supports it, else device's first probed rate."""
    try:
        if device.m_supports_rate(target_rate):
            return target_rate
        rates = device.m_get_supported_rates()
        return rates[0] if rates else target_rate
    except Exception:
        return target_rate
    finally:
        pass


def Config_Resolve_Saved_Input_Device(
    discovery: DeviceDiscoveryService,
    global_cfg: GlobalSettingsModel,
) -> tuple[int | None, int, str | None]:
    """Resolve mic by (1) Name+HostAPI, (2) Name, (3) Index if unnamed, (4) OS Default."""
    try:
        if not discovery.m_get_cached_devices():
            discovery.m_scan_devices(force_refresh=False)

        target_rate = global_cfg.m_get_sample_rate()
        saved_name = global_cfg.m_get_input_device_name().strip()
        saved_api = global_cfg.m_get_input_device_host_api().strip()
        saved_idx = global_cfg.m_get_input_device_index()
        inputs = discovery.m_get_input_devices()

        if saved_name:
            name_lower = saved_name.lower()
            api_lower = saved_api.lower()
            for dev in inputs:
                if dev.m_get_name().lower() == name_lower and (
                    not api_lower or dev.m_get_host_api().value.lower() == api_lower
                ):
                    return (
                        dev.m_get_index(),
                        Config_Pick_Device_Rate(dev, target_rate),
                        None,
                    )
            by_name = discovery.m_find_device_by_name(
                saved_name,
                AudioDeviceDirection.INPUT,
            ).m_get_data()
            if by_name is not None:
                return (
                    by_name.m_get_index(),
                    Config_Pick_Device_Rate(by_name, target_rate),
                    None,
                )
        elif saved_idx is not None:
            by_idx = discovery.m_find_device_by_index(saved_idx).m_get_data()
            if by_idx is not None and by_idx.m_is_input_capable():
                return (
                    by_idx.m_get_index(),
                    Config_Pick_Device_Rate(by_idx, target_rate),
                    None,
                )

        warning: str | None = None
        if saved_name:
            warning = (
                f"{StateStoreConstants.MSG_SAVED_MIC_MISSING_PREFIX} '{saved_name}'; "
                f"{StateStoreConstants.MSG_SAVED_MIC_FALLBACK_SUFFIX}"
            )

        def_in = discovery.m_get_default_input().m_get_data()
        if def_in is not None:
            return (
                def_in.m_get_index(),
                Config_Pick_Device_Rate(def_in, target_rate),
                warning,
            )
        return (None, target_rate, warning)
    except Exception:
        return (None, global_cfg.m_get_sample_rate(), None)
    finally:
        pass


def Config_Strip_Invalid_Node_Params(
    graph: AudioGraphService,
    document: UserSettingsDocument,
) -> tuple[UserSettingsDocument, int]:
    """Drop saved parameters that the matching live node's validator rejects."""
    try:
        nodes = document.m_get_nodes()
        removed = 0
        for nid, cfg in list(nodes.items()):
            live_node = graph.m_get_node(nid).m_get_data()
            if live_node is None:
                continue
            params = cfg.m_get_params()
            valid = {
                key: value
                for key, value in params.items()
                if live_node.m_validate_parameter(key, value).m_is_ok()
            }
            if len(valid) == len(params):
                continue
            removed += len(params) - len(valid)
            nodes[nid] = NodeSettingsModel(
                node_id=nid,
                enabled=cfg.m_is_enabled(),
                mode=cfg.m_get_mode(),
                active_preset=cfg.m_get_active_preset(),
                params=valid,
            )
        if removed == 0:
            return (document, 0)
        return (document.m_with_updates(nodes=nodes), removed)
    except Exception as exc:
        raise RuntimeError(f"Failed stripping invalid node parameters: {exc}") from exc
    finally:
        pass
