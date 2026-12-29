"""Removes saved values from a settings document that its live nodes reject."""

from src.config.node_settings_model import NodeSettingsModel
from src.config.saved_node_settings_applier import SavedNodeSettingsApplier
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_graph import INodeGraphView


class SavedParameterCleaner:
    """Asks the nodes and changes none of them."""

    def __init__(self, graph: INodeGraphView) -> None:
        """Bind the graph whose nodes judge the values."""
        try:
            self.__m_graph: INodeGraphView = graph
        except Exception as exc:
            raise ValueError("Failed to initialize SavedParameterCleaner") from exc
        finally:
            pass

    def m_clean(self, document: UserSettingsDocument) -> tuple[UserSettingsDocument, int]:
        """Return the document without the values its node rejects, and their count.

        An equalizer that loses a part of its curve no longer shows a preset either.
        """
        try:
            nodes = document.m_get_nodes()
            removed = 0
            for nid, cfg in list(nodes.items()):
                live_node = self.__m_graph.m_get_node(nid).m_get_data()
                if live_node is None:
                    continue
                params = cfg.m_get_params()
                valid, _rejected = SavedNodeSettingsApplier.s_SplitParams(live_node, params)
                if len(valid) == len(params):
                    continue
                removed += len(params) - len(valid)
                linked_keys = SavedNodeSettingsApplier.s_GetLinkedKeys(live_node)
                curve_lost = any(key in params and key not in valid for key in linked_keys)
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
