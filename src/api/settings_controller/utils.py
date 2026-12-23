"""Validation and layout-update helper functions for SettingsController."""

from collections.abc import Callable

from src.api.controller_constants import ControllerConstants
from src.config import (
    GlobalSettingsModel,
    NumericClampHelper,
    OutputRoutingSettings,
    PipelineStateStoreService,
    RuntimeEnvironmentPolicy,
    SettingsJsonKeys,
    UserSettingsDocument,
)
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_graph import AudioGraphService


def Api_Keep_Omitted_Global(
    raw_doc: dict[str, object],
    current: GlobalSettingsModel,
) -> dict[str, object]:
    """Return raw_doc with the server-kept global keys it omits taken from current.

    These are the output routing (master destination, monitor target, flagged virtual inputs)
    and the answer to the first-start question. A full PUT /api/settings from a client that
    does not know them must not silently reset them.
    """
    try:
        raw_global = raw_doc.get(SettingsJsonKeys.GLOBAL)
        if not isinstance(raw_global, dict):
            return raw_doc
        saved = current.m_get_output_routing().m_to_dict()
        merged: dict[str, object] = dict(raw_global)
        for key in OutputRoutingSettings.KEYS:
            if key not in merged and key in saved:
                merged[key] = saved[key]
        # A page that does not know the first-start question must not bring it back.
        merged.setdefault(SettingsJsonKeys.USAGE_PROFILE, current.m_get_usage_profile().value)
        out: dict[str, object] = dict(raw_doc)
        out[SettingsJsonKeys.GLOBAL] = merged
        return out
    except Exception:
        return raw_doc
    finally:
        pass


def Api_Validate_Document_Against_Graph(
    graph: AudioGraphService | None,
    env_policy: RuntimeEnvironmentPolicy,
    raw_doc: dict[str, object],
) -> ServiceResult[bool]:
    """Validate graph edges, audition targets and every node's parameter values."""
    try:
        if graph is None:
            return ServiceResult.s_Ok(True)

        doc_res = UserSettingsDocument.s_FromDict(raw_doc, strict=True)
        doc = doc_res.m_get_data()
        if doc_res.m_is_err() or doc is None:
            return ServiceResult.s_Err(
                doc_res.m_get_message(), code=StatusCode.INVALID_PARAMETER
            )

        for edge in doc.m_get_edges():
            src = edge.m_get_source_id()
            dst = edge.m_get_target_id()
            if src == dst:
                return ServiceResult.s_Err(
                    f"{ControllerConstants.MSG_SELF_LOOP_IN_SETTINGS}: '{src}'",
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )
            if graph.m_get_node(src).m_is_err() or graph.m_get_node(dst).m_is_err():
                return ServiceResult.s_Err(
                    f"Unknown node in settings edge '{src}' -> '{dst}'",
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )

        if graph.m_has_cycle(doc.m_get_edges()):
            return ServiceResult.s_Err(
                ControllerConstants.MSG_GRAPH_CYCLE_IN_SETTINGS,
                code=StatusCode.INVALID_PARAMETER,
                data=False,
            )

        for nid in doc.m_get_audition().m_get_selected_ids():
            if graph.m_get_node(nid).m_is_err():
                return ServiceResult.s_Err(
                    f"Unknown node '{nid}' in audition selection",
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )

        for nid, node_cfg in doc.m_get_nodes().items():
            live_node = graph.m_get_node(nid).m_get_data()
            if live_node is None:
                continue
            param_res = live_node.m_validate_parameter_batch(dict(node_cfg.m_get_params()))
            if param_res.m_is_err():
                return ServiceResult.s_Err(
                    f"{ControllerConstants.MSG_INVALID_NODE_PARAM_IN_SETTINGS} "
                    f"'{nid}': {param_res.m_get_message()}",
                    code=StatusCode.INVALID_PARAMETER,
                    data=False,
                )

        if env_policy.m_is_implemented_only():
            edge_res = env_policy.m_validate_edges(doc.m_get_edges(), graph)
            if edge_res.m_is_err():
                return edge_res
            aud_res = env_policy.m_validate_audition_ids(
                doc.m_get_audition().m_get_selected_ids(),
                graph,
            )
            if aud_res.m_is_err():
                return aud_res
            for nid in doc.m_get_active_nodes():
                node_res = env_policy.m_validate_node_id(nid, graph)
                if node_res.m_is_err():
                    return node_res

        return ServiceResult.s_Ok(True)
    except Exception as exc:
        return ServiceResult.s_Err(
            f"Document validation failed: {exc}",
            code=StatusCode.INVALID_PARAMETER,
            data=False,
        )
    finally:
        pass


def Api_Apply_Ui_Layout_Update(
    state_store: PipelineStateStoreService,
    raw_ui: object,
) -> ServiceResult[dict[str, object]]:
    """Parse and persist window width/height layout bounds from PUT /api/layout."""
    try:
        if not isinstance(raw_ui, dict):
            return ServiceResult.s_Err(
                ControllerConstants.MSG_INVALID_UI_OBJ,
                code=StatusCode.INVALID_PARAMETER,
            )
        cur_ui = state_store.m_get_document_snapshot().m_get_ui()
        has_w = SettingsJsonKeys.WINDOW_WIDTH in raw_ui or SettingsJsonKeys.WIDTH_ALIAS in raw_ui
        has_h = (
            SettingsJsonKeys.WINDOW_HEIGHT in raw_ui or SettingsJsonKeys.HEIGHT_ALIAS in raw_ui
        )
        raw_w = (
            raw_ui[SettingsJsonKeys.WINDOW_WIDTH]
            if SettingsJsonKeys.WINDOW_WIDTH in raw_ui
            else raw_ui.get(SettingsJsonKeys.WIDTH_ALIAS)
        )
        raw_h = (
            raw_ui[SettingsJsonKeys.WINDOW_HEIGHT]
            if SettingsJsonKeys.WINDOW_HEIGHT in raw_ui
            else raw_ui.get(SettingsJsonKeys.HEIGHT_ALIAS)
        )

        parsed_w = NumericClampHelper.s_ParseInt(raw_w) if has_w else None
        parsed_h = NumericClampHelper.s_ParseInt(raw_h) if has_h else None
        if (has_w and parsed_w is None) or (has_h and parsed_h is None):
            return ServiceResult.s_Err(
                ControllerConstants.MSG_INVALID_UI_NUMS,
                code=StatusCode.INVALID_PARAMETER,
            )

        ui_res = state_store.m_update_ui_window(
            width=parsed_w if parsed_w is not None else cur_ui.m_get_width(),
            height=parsed_h if parsed_h is not None else cur_ui.m_get_height(),
        )
        ui_obj = ui_res.m_get_data()
        if ui_obj is None:
            return ServiceResult.s_Err(ui_res.m_get_message(), code=ui_res.m_get_code())
        ui_dict: dict[str, object] = dict(ui_obj.m_to_dict())
        return ServiceResult.s_Ok(ui_dict)
    except Exception as exc:
        return ServiceResult.s_Err(
            f"UI layout update failed: {exc}",
            code=StatusCode.INVALID_PARAMETER,
        )
    finally:
        pass


def Api_Apply_Checked_Document(
    graph: AudioGraphService | None,
    env_policy: RuntimeEnvironmentPolicy,
    document: UserSettingsDocument,
    apply: Callable[[UserSettingsDocument], ServiceResult[dict[str, object]]],
) -> ServiceResult[dict[str, object]]:
    """Apply a document only when the graph accepts its wiring and every parameter."""
    try:
        checked = Api_Validate_Document_Against_Graph(graph, env_policy, document.m_to_dict())
        if checked.m_is_err():
            return ServiceResult.s_Err(checked.m_get_message(), code=checked.m_get_code())
        return apply(document)
    except Exception as exc:
        return ServiceResult.s_Err(f"Settings apply failed: {exc}")
    finally:
        pass
