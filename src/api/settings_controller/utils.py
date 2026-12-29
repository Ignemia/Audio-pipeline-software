"""Validation helper functions for SettingsController."""

from src.api.controller_constants import ControllerConstants
from src.config import (
    EqPresetLibraryModel,
    GlobalSettingsModel,
    OutputRoutingSettings,
    RuntimeEnvironmentPolicy,
    SettingsJsonKeys,
    StateStoreJsonKeys,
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


def Api_Is_Engine_Refused(
    hydration: dict[str, object] | None,
    document: UserSettingsDocument,
    saved_doc: UserSettingsDocument,
) -> bool:
    """Return True when the engine kept its old microphone, rate or buffer against document.

    An engine that already did not run as saved does not stop a document that keeps those.
    """
    try:
        if hydration is None or hydration.get(StateStoreJsonKeys.ENGINE_APPLIED) is not False:
            return False
        wanted = document.m_get_global_settings().m_to_dict()
        saved = saved_doc.m_get_global_settings().m_to_dict()
        return any(wanted[key] != saved[key] for key in ControllerConstants.ENGINE_SETTINGS)
    except Exception as exc:
        raise RuntimeError("Failed to compare the engine settings") from exc
    finally:
        pass


def Api_Keep_Omitted_Presets(
    raw_doc: dict[str, object],
    current: EqPresetLibraryModel,
) -> dict[str, object]:
    """Return raw_doc with the saved preset library when the client sends none."""
    try:
        if SettingsJsonKeys.EQ_PRESETS in raw_doc:
            return raw_doc
        return {**raw_doc, SettingsJsonKeys.EQ_PRESETS: current.m_to_dict()}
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

        problem = graph.m_find_wiring_problem(doc.m_get_edges())
        if problem:
            return ServiceResult.s_Err(problem, code=StatusCode.INVALID_PARAMETER, data=False)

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
