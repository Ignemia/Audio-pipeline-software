"""Device lookup and saved parameter helpers for SettingsRuntimeHydrator."""

from src.audio import AudioDeviceDirection, DeviceDiscoveryService
from src.config.global_settings_model import GlobalSettingsModel
from src.config.node_settings_model import NodeSettingsModel
from src.config.state_store_constants import StateStoreConstants
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_core import AudioNode, ILinkedParameterNode
from src.dsp_graph import GraphConstants, INodeGraphView


def Config_Resolve_Saved_Input_Device(
    discovery: DeviceDiscoveryService,
    global_cfg: GlobalSettingsModel,
) -> tuple[int | None, int, str | None]:
    """Resolve mic by (1) Name+HostAPI, (2) Name, (3) Index if unnamed, (4) OS Default."""
    try:
        target_rate = global_cfg.m_get_sample_rate()
        if not discovery.m_get_cached_devices():
            scan = discovery.m_scan_devices()
            if scan.m_is_err():
                warning = f"{StateStoreConstants.MSG_DEVICE_SCAN_FAILED}: {scan.m_get_message()}"
                return (None, target_rate, warning)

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
                    if dev.m_get_name().lower() == name_lower
                    and (not api_lower or dev.m_get_host_api().value.lower() == api_lower)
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
        return (found.m_get_index(), found.m_pick_rate(target_rate) or target_rate, warning)
    except Exception as exc:
        warning = f"{StateStoreConstants.MSG_DEVICE_LOOKUP_FAILED}: {exc}"
        return (None, global_cfg.m_get_sample_rate(), warning)
    finally:
        pass


def Config_Linked_Keys(live_node: AudioNode) -> tuple[str, ...]:
    """Return the keys the node can only take together; none for most nodes."""
    try:
        if not isinstance(live_node, ILinkedParameterNode):
            return ()
        return live_node.m_get_linked_parameter_keys()
    except Exception as exc:
        raise RuntimeError(f"Failed reading linked parameter keys: {exc}") from exc
    finally:
        pass


def Config_Split_Saved_Params(
    live_node: AudioNode,
    params: dict[str, object],
) -> tuple[dict[str, object], list[str]]:
    """Return the saved values the node accepts and one "<node>...: <reason>" per refusal.

    Linked values that are fine alone but do not fit together are refused as a group, so the
    node keeps its own (the equalizer its flat curve) instead of lists it can never use.
    """
    try:
        nid = live_node.m_get_node_id()
        valid: dict[str, object] = {}
        rejected: list[str] = []
        rejected_keys: set[str] = set()
        for key, value in params.items():
            checked = live_node.m_validate_parameter(key, value)
            if checked.m_is_ok():
                valid[key] = value
            else:
                rejected_keys.add(key)
                rejected.append(f"{nid}.{key}: {checked.m_get_message()}")
        linked_keys = Config_Linked_Keys(live_node)
        if linked_keys:
            linked_key_rejected = bool(rejected_keys & set(linked_keys))
            together = live_node.m_validate_parameter_batch(valid)
            if linked_key_rejected or together.m_is_err():
                for key in linked_keys:
                    valid.pop(key, None)
                reason = (
                    together.m_get_message()
                    if together.m_is_err()
                    else StateStoreConstants.MSG_SAVED_CURVE_NOT_USED
                )
                if together.m_is_err():
                    rejected.append(
                        f"{nid}: {reason}; {StateStoreConstants.MSG_SAVED_CURVE_NOT_USED}"
                    )
                else:
                    rejected.append(f"{nid}: {reason}")
        return valid, rejected
    except Exception as exc:
        raise RuntimeError(f"Failed checking saved node parameters: {exc}") from exc
    finally:
        pass


def Config_Take_Live_Node_Params(
    graph: INodeGraphView,
    document: UserSettingsDocument,
    previous: UserSettingsDocument,
) -> UserSettingsDocument:
    """Return document with the values the live nodes hold where it differs from previous.

    A preset or a macro replaces other values of its node, which the document does not know.
    The input node stays as it is: it holds the name of the microphone in use.
    """
    try:
        nodes = document.m_get_nodes()
        before = previous.m_get_nodes()
        for nid, cfg in list(nodes.items()):
            live_node = graph.m_get_node(nid).m_get_data()
            params = cfg.m_get_params()
            is_changed = nid not in before or before[nid].m_get_params() != params
            if live_node is None or not is_changed or nid == GraphConstants.INPUT_NODE_ID:
                continue
            live = {k: v for k, v in live_node.m_get_all_parameters().items() if k in params}
            nodes[nid] = NodeSettingsModel(
                node_id=nid,
                enabled=cfg.m_is_enabled(),
                mode=cfg.m_get_mode(),
                active_preset=cfg.m_get_active_preset(),
                params={**live, **{k: v for k, v in params.items() if k not in live}},
            )
        return document.m_with_updates(nodes=nodes)
    except Exception as exc:
        raise RuntimeError(f"Failed reading the live node parameters: {exc}") from exc
    finally:
        pass


def Config_Take_Live_Wiring(
    graph: INodeGraphView, document: UserSettingsDocument
) -> UserSettingsDocument:
    """Return document with the wires of the graph, and every wired node on the canvas."""
    try:
        live_edges = graph.m_get_edges()
        if set(live_edges) == set(document.m_get_edges()):
            return document
        wired = [
            node_id
            for edge in live_edges
            for node_id in (edge.m_get_source_id(), edge.m_get_target_id())
        ]
        return document.m_with_updates(
            edges=live_edges,
            active_nodes=list(dict.fromkeys([*document.m_get_active_nodes(), *wired])),
        )
    except Exception as exc:
        raise RuntimeError(f"Failed reading the live wiring: {exc}") from exc
    finally:
        pass


def Config_Strip_Invalid_Node_Params(
    graph: INodeGraphView,
    document: UserSettingsDocument,
) -> tuple[UserSettingsDocument, int]:
    """Drop saved parameters that the matching live node rejects, alone or together.

    An equalizer that loses a part of its curve no longer shows a preset either.
    """
    try:
        nodes = document.m_get_nodes()
        removed = 0
        for nid, cfg in list(nodes.items()):
            live_node = graph.m_get_node(nid).m_get_data()
            if live_node is None:
                continue
            params = cfg.m_get_params()
            valid, _rejected = Config_Split_Saved_Params(live_node, params)
            if len(valid) == len(params):
                continue
            removed += len(params) - len(valid)
            curve_lost = any(
                key in params and key not in valid for key in Config_Linked_Keys(live_node)
            )
            nodes[nid] = NodeSettingsModel(
                node_id=nid,
                enabled=cfg.m_is_enabled(),
                mode=cfg.m_get_mode(),
                active_preset=None if curve_lost else cfg.m_get_active_preset(),
                params=valid,
            )
        if removed == 0:
            return (document, 0)
        return (document.m_with_updates(nodes=nodes), removed)
    except Exception as exc:
        raise RuntimeError(f"Failed stripping invalid node parameters: {exc}") from exc
    finally:
        pass
