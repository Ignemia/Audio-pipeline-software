"""Reads what the live nodes and wires made of a document, for SettingsRuntimeHydrator."""

from src.config.node_settings_model import NodeSettingsModel
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_graph import GraphConstants, INodeGraphView


def Config_Take_Live_Node_Params(
    graph: INodeGraphView,
    document: UserSettingsDocument,
    previous: UserSettingsDocument,
) -> UserSettingsDocument:
    """Return document with the values the live nodes hold where it differs from previous.

    A preset or a macro replaces other values of its node, which the document does not know.
    So does one that the import named again: only the order of the values tells. The input node
    stays as it is: it holds the name of the microphone in use.
    """
    try:
        nodes = document.m_get_nodes()
        before = previous.m_get_nodes()
        for nid, cfg in list(nodes.items()):
            live_node = graph.m_get_node(nid).m_get_data()
            params = cfg.m_get_params()
            is_changed = nid not in before or (
                list(before[nid].m_get_params().items()) != list(params.items())
            )
            if live_node is None or not is_changed or nid == GraphConstants.INPUT_NODE_ID:
                continue
            live = {
                key: value
                for key, value in live_node.m_get_all_parameters().items()
                if key in params
            }
            nodes[nid] = NodeSettingsModel(
                node_id=nid,
                enabled=cfg.m_is_enabled(),
                mode=cfg.m_get_mode(),
                active_preset=cfg.m_get_active_preset(),
                params={
                    **live,
                    **{key: value for key, value in params.items() if key not in live},
                },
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
            for node_id in (edge.m_source_id, edge.m_target_id)
        ]
        return document.m_with_updates(
            edges=live_edges,
            active_nodes=list(dict.fromkeys([*document.m_get_active_nodes(), *wired])),
        )
    except Exception as exc:
        raise RuntimeError(f"Failed reading the live wiring: {exc}") from exc
    finally:
        pass
