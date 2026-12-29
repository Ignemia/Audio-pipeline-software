"""How each part of the settings document is changed."""

from src.common import NodeIdNormalizer
from src.config.enums import UsageProfile
from src.config.global_settings_model import GlobalSettingsModel
from src.config.node_position2_d import NodePosition2D
from src.config.node_settings_model import NodeSettingsModel
from src.config.node_settings_model.enums import PresetChange
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.state_store_constants import StateStoreConstants
from src.config.user_settings_document import UserSettingsDocument
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_core import NodeConfigMode, ServiceResult
from src.dsp_graph import AuditionSelection, GraphEdge


class SettingsDocumentEditor:
    """Every function checks its values and returns the changed document; nothing is saved here."""

    @staticmethod
    def s_ChangeGlobal(
        document: UserSettingsDocument, patch: dict[str, object]
    ) -> ServiceResult[UserSettingsDocument]:
        """Change global settings; a new app_mode goes to all nodes."""
        try:
            changed = document.m_get_global_settings().m_with_updates(patch)
            settings = changed.m_get_data()
            if changed.m_is_err() or settings is None:
                return changed.m_as_error()
            nodes = document.m_get_nodes()
            if SettingsJsonKeys.APP_MODE in patch:
                mode = settings.m_get_app_mode()
                nodes = {nid: node.m_with_updates(mode=mode) for nid, node in nodes.items()}
            return ServiceResult.s_Ok(
                document.m_with_updates(global_settings=settings, nodes=nodes),
                StateStoreConstants.MSG_GLOBAL_UPDATED,
            )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, StateStoreConstants.MSG_GLOBAL_FAILED
            )
        finally:
            pass

    @staticmethod
    def s_LeaveSetup(settings: GlobalSettingsModel) -> GlobalSettingsModel:
        """Return the settings after a node differs from the ready-made setup in use.

        The page then shows "Custom". An answer that is still missing stays missing, so the
        question still comes.
        """
        try:
            if not settings.m_get_usage_profile().m_is_setup():
                return settings
            left = settings.m_with_updates(
                {SettingsJsonKeys.USAGE_PROFILE: UsageProfile.SKIPPED.value}
            )
            return left.m_get_data() or settings
        except Exception as exc:
            raise ValueError("Failed to leave the ready-made setup") from exc
        finally:
            pass

    @staticmethod
    def s_ChangeNode(
        document: UserSettingsDocument,
        node_id: str,
        enabled: bool | None = None,
        mode: NodeConfigMode | None = None,
        params: dict[str, object] | None = None,
        active_preset: str | None = None,
        clear_active_preset: bool = False,
    ) -> ServiceResult[UserSettingsDocument]:
        """Change the given values of one node; the others stay as they are.

        A node that really changes ends the use of a ready-made setup.
        """
        try:
            norm_id = NodeIdNormalizer.s_Normalize(node_id)
            nodes = document.m_get_nodes()
            node = nodes.get(norm_id) or NodeSettingsModel(node_id=norm_id)
            preset: str | None | PresetChange = PresetChange.KEEP
            if clear_active_preset or active_preset is not None:
                preset = None if clear_active_preset else active_preset
            changed_node = node.m_with_updates(
                enabled=enabled, mode=mode, params=params, active_preset=preset
            )
            nodes[norm_id] = changed_node
            settings = document.m_get_global_settings()
            if changed_node.m_to_dict() != node.m_to_dict():
                settings = SettingsDocumentEditor.s_LeaveSetup(settings)
            return ServiceResult.s_Ok(
                document.m_with_updates(global_settings=settings, nodes=nodes),
                StateStoreConstants.MSG_NODE_UPDATED,
            )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, StateStoreConstants.MSG_NODE_FAILED
            )
        finally:
            pass

    @staticmethod
    def s_SetWiring(
        document: UserSettingsDocument,
        edges: list[GraphEdge],
        active_nodes: list[str] | None = None,
    ) -> ServiceResult[UserSettingsDocument]:
        """Replace the wires and, when given, the nodes that are shown."""
        try:
            return ServiceResult.s_Ok(
                document.m_with_updates(
                    edges=list(edges),
                    active_nodes=SettingsDocumentEditor.c_ShownNodes(active_nodes),
                ),
                StateStoreConstants.MSG_GRAPH_UPDATED,
            )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, StateStoreConstants.MSG_GRAPH_FAILED
            )
        finally:
            pass

    @staticmethod
    def s_ChangeLayout(
        document: UserSettingsDocument,
        positions: dict[str, dict[str, object]] | None = None,
        active_nodes: list[str] | None = None,
        ui: dict[str, object] | None = None,
    ) -> ServiceResult[UserSettingsDocument]:
        """Change places of cards, shown nodes and window size; one bad part refuses all."""
        try:
            places = document.m_get_node_positions()
            for raw_id, raw_place in (positions or {}).items():
                place = NodePosition2D.s_FromDict(raw_place)
                position = place.m_get_data()
                if place.m_is_err() or position is None:
                    return place.m_as_error()
                places[NodeIdNormalizer.s_ToDomNodeId(raw_id)] = position
            window = document.m_get_ui().m_with_updates(ui or {})
            if window.m_is_err():
                return window.m_as_error()
            return ServiceResult.s_Ok(
                document.m_with_updates(
                    node_positions=places,
                    active_nodes=SettingsDocumentEditor.c_ShownNodes(active_nodes),
                    ui=window.m_get_data(),
                ),
                StateStoreConstants.MSG_LAYOUT_UPDATED,
            )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, StateStoreConstants.MSG_POSITIONS_FAILED
            )
        finally:
            pass

    @staticmethod
    def s_SetAudition(
        document: UserSettingsDocument, selection: AuditionSelection
    ) -> ServiceResult[UserSettingsDocument]:
        """Replace what the monitor plays."""
        try:
            return ServiceResult.s_Ok(
                document.m_with_updates(audition=selection),
                StateStoreConstants.MSG_AUDITION_UPDATED,
            )
        except Exception as exc:
            return LoggedFailure.s_Unexpected(
                exc, RuntimeEventCategory.SETTINGS, StateStoreConstants.MSG_AUDITION_FAILED
            )
        finally:
            pass

    @staticmethod
    def c_ShownNodes(active_nodes: list[str] | None) -> list[str] | None:
        """Return the ids in their stored form; None when they are not changed."""
        try:
            if active_nodes is None:
                return None
            return UserSettingsDocument.s_NormalizeActiveNodes(list(active_nodes))
        except Exception as exc:
            raise RuntimeError("Failed to read the shown nodes") from exc
        finally:
            pass
