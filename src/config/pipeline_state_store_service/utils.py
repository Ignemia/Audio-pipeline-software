"""Helper functions for PipelineStateStoreService."""

from typing import TypeVar

from src.config.default_settings_factory import DefaultSettingsFactory
from src.config.environment_constants import EnvironmentConstants
from src.config.global_settings_model import GlobalSettingsModel
from src.config.node_position2_d import NodePosition2D
from src.config.runtime_environment_policy import RuntimeEnvironmentPolicy
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_schema_constants import SettingsSchemaConstants
from src.config.settings_schema_migrator import SettingsSchemaMigrator
from src.config.state_store_constants import StateStoreConstants
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_graph import AudioGraphService, AuditionSelection, GraphConstants

ResultData = TypeVar("ResultData")


def Config_Failed(
    action: str,
    exc: Exception,
    data: ResultData | None = None,
    code: StatusCode = StatusCode.ERROR,
) -> ServiceResult[ResultData]:
    """Return the error of an unexpected failure, with what was tried in front."""
    try:
        return ServiceResult.s_Err(f"{action}: {exc}", code=code, data=data)
    except Exception:
        return ServiceResult.s_Err(action, code=code, data=data)
    finally:
        pass


def Config_Create_Environment_Default_Document(
    env_policy: RuntimeEnvironmentPolicy | None,
    graph: AudioGraphService | None,
) -> UserSettingsDocument:
    """Create factory defaults filtered to implemented nodes when in test env mode."""
    try:
        base_doc = DefaultSettingsFactory.s_CreateDefaultDocument()
        if env_policy is None or not env_policy.m_is_implemented_only() or graph is None:
            return base_doc

        usable_ids = tuple(
            node.m_get_node_id()
            for node in graph.m_get_all_nodes()
            if env_policy.m_is_node_usable(node)
            and node.m_get_node_id() in DefaultSettingsFactory.DEFAULT_ACTIVE_NODE_IDS
            and node.m_get_node_id() not in EnvironmentConstants.OPT_IN_NODES
        )
        edges = env_policy.m_build_default_edges(
            usable_ids,
            GraphConstants.INPUT_NODE_ID,
            GraphConstants.OUTPUT_NODE_ID,
        )
        return base_doc.m_with_updates(
            active_nodes=UserSettingsDocument.s_NormalizeActiveNodes(list(usable_ids)),
            edges=edges,
        )
    except Exception:
        return DefaultSettingsFactory.s_CreateDefaultDocument()
    finally:
        pass


def Config_Drop_Locked_Nodes(
    document: UserSettingsDocument,
    env_policy: RuntimeEnvironmentPolicy | None,
) -> UserSettingsDocument:
    """Take locked nodes out of the active chain and monitor; their stored values stay."""
    try:
        if env_policy is None:
            return document
        active_nodes = [
            nid for nid in document.m_get_active_nodes() if not env_policy.m_is_node_locked(nid)
        ]
        audition = document.m_get_audition()
        selected = audition.m_get_selected_ids()
        usable = [nid for nid in selected if not env_policy.m_is_node_locked(nid)]
        if len(usable) != len(selected):
            audition = AuditionSelection.s_FromNodeIds(
                usable or [GraphConstants.OUTPUT_NODE_ID]
            )
        return document.m_with_updates(
            active_nodes=active_nodes,
            edges=env_policy.m_drop_locked_edges(document.m_get_edges()),
            audition=audition,
        )
    except Exception:
        return document
    finally:
        pass


def Config_Apply_Global_Patch(
    document: UserSettingsDocument,
    patch: dict[str, object],
) -> ServiceResult[tuple[UserSettingsDocument, GlobalSettingsModel]]:
    """Apply validated global settings patch onto document; a new app_mode goes to all nodes."""
    try:
        cur_global = document.m_get_global_settings()
        upd_res = cur_global.m_with_updates(patch)
        next_global = upd_res.m_get_data()
        if upd_res.m_is_err() or next_global is None:
            return ServiceResult.s_Err(upd_res.m_get_message(), code=upd_res.m_get_code())

        nodes = document.m_get_nodes()
        if SettingsJsonKeys.APP_MODE in patch:
            target_mode = next_global.m_get_app_mode()
            nodes = {
                nid: model.m_with_updates(mode=target_mode) for nid, model in nodes.items()
            }

        next_doc = document.m_with_updates(global_settings=next_global, nodes=nodes)
        return ServiceResult.s_Ok((next_doc, next_global))
    except Exception as exc:
        return Config_Failed(StateStoreConstants.MSG_GLOBAL_FAILED, exc)
    finally:
        pass


def Config_Merge_Node_Positions_Map(
    merged: dict[str, NodePosition2D],
    positions: dict[str, dict[str, object]],
) -> ServiceResult[dict[str, NodePosition2D]]:
    """Validate and merge updated node coordinates into merged position map."""
    try:
        for raw_key, raw_pos in positions.items():
            pos_res = NodePosition2D.s_FromDict(raw_pos)
            pos_obj = pos_res.m_get_data()
            if pos_res.m_is_err() or pos_obj is None:
                return ServiceResult.s_Err(
                    pos_res.m_get_message(),
                    code=StatusCode.INVALID_PARAMETER,
                )
            dom_key = DefaultSettingsFactory.s_ToDomNodeId(raw_key)
            merged[dom_key] = pos_obj
        return ServiceResult.s_Ok(merged)
    except Exception as exc:
        return Config_Failed(
            StateStoreConstants.MSG_POSITIONS_FAILED, exc, code=StatusCode.INVALID_PARAMETER
        )
    finally:
        pass


def Config_Migrate_And_Parse_Document(
    raw_data: dict[str, object],
    strict: bool,
) -> ServiceResult[UserSettingsDocument]:
    """Migrate and parse a full replacement settings dictionary."""
    try:
        if not isinstance(raw_data, dict):
            return ServiceResult.s_Err(
                SettingsSchemaConstants.MSG_INVALID_ROOT,
                code=StatusCode.INVALID_PARAMETER,
            )
        mig_res = SettingsSchemaMigrator.s_Migrate(raw_data)
        mig_data = mig_res.m_get_data()
        if mig_res.m_is_err() or mig_data is None:
            return ServiceResult.s_Err(mig_res.m_get_message(), code=mig_res.m_get_code())

        doc_res = UserSettingsDocument.s_FromDict(mig_data, strict=strict)
        parsed_doc = doc_res.m_get_data()
        if doc_res.m_is_err() or parsed_doc is None:
            return ServiceResult.s_Err(doc_res.m_get_message(), code=doc_res.m_get_code())
        return ServiceResult.s_Ok(parsed_doc)
    except Exception as exc:
        return Config_Failed(
            StateStoreConstants.MSG_REPLACE_FAILED, exc, code=StatusCode.INVALID_PARAMETER
        )
    finally:
        pass
