"""Checks and labels of single wires for SettingsGraphMerger."""

from collections.abc import Callable

from src.config.settings_import_constants import SettingsImportConstants
from src.dsp_graph import GraphConstants, GraphEdge


def Config_Edge_Signature(edge: GraphEdge) -> tuple[str, str, str]:
    """Return the identity tuple that makes an edge unique in the merged list."""
    try:
        return (
            edge.m_get_source_id(),
            edge.m_get_target_id(),
            edge.m_get_target_port().value,
        )
    except Exception:
        return ("", "", "")
    finally:
        pass


def Config_Describe_Edge(edge: GraphEdge) -> str:
    """Render an edge as the short label shown in the report's 'from' column."""
    try:
        return (
            f"{edge.m_get_source_id()}{SettingsImportConstants.EDGE_ARROW}"
            f"{edge.m_get_target_id()}"
        )
    except Exception:
        return ""
    finally:
        pass


def Config_Has_Path(edges: list[GraphEdge], start_id: str, end_id: str) -> bool:
    """Return True when the wiring leads from one node to the other."""
    try:
        adjacency: dict[str, list[str]] = {}
        for existing in edges:
            adjacency.setdefault(existing.m_get_source_id(), []).append(existing.m_get_target_id())
            adjacency.setdefault(existing.m_get_target_id(), [])
        pending = [start_id]
        visited: set[str] = set()
        while pending:
            current = pending.pop()
            if current == end_id:
                return True
            if current in visited:
                continue
            visited.add(current)
            pending.extend(adjacency.get(current, []))
        return False
    except Exception as exc:
        raise RuntimeError("Failed to follow the wiring") from exc
    finally:
        pass


def Config_Creates_Cycle(kept: list[GraphEdge], edge: GraphEdge) -> bool:
    """Return True when adding one edge closes a loop in the merged wiring."""
    try:
        return Config_Has_Path(kept, edge.m_get_target_id(), edge.m_get_source_id())
    except Exception:
        return True
    finally:
        pass


def Config_Describe_Edge_Rejection(
    edge: GraphEdge,
    active_ids: set[str],
    known_ids: set[str],
    seen: set[tuple[str, str, str]],
    kept: list[GraphEdge],
    is_node_usable: Callable[[str], bool],
) -> str | None:
    """Return why one parsed edge cannot enter the merged graph, or None to keep it."""
    try:
        if edge.m_get_source_id() == edge.m_get_target_id():
            return f"{GraphConstants.MSG_SELF_LOOP}: '{edge.m_get_source_id()}'"
        for nid in (edge.m_get_source_id(), edge.m_get_target_id()):
            if nid not in known_ids:
                return f"{SettingsImportConstants.MSG_EDGE_NODE_UNKNOWN}: '{nid}'"
            if not is_node_usable(nid):
                return f"{SettingsImportConstants.MSG_NODE_LOCKED}: '{nid}'"
        for nid in (edge.m_get_source_id(), edge.m_get_target_id()):
            if nid not in active_ids:
                return f"{SettingsImportConstants.MSG_EDGE_NODE_INACTIVE}: '{nid}'"
        if Config_Edge_Signature(edge) in seen:
            return SettingsImportConstants.MSG_EDGE_DUPLICATE
        if len(kept) >= GraphConstants.MAX_EDGES:
            return GraphConstants.MSG_MAX_EDGES
        port = (edge.m_get_target_id(), edge.m_get_target_port())
        if any((other.m_get_target_id(), other.m_get_target_port()) == port for other in kept):
            return f"{GraphConstants.MSG_INPUT_TAKEN} '{edge.m_get_target_id()}'"
        if Config_Creates_Cycle(kept, edge):
            return GraphConstants.MSG_CYCLE_DETECTED
        return None
    except Exception as exc:
        return str(exc)
    finally:
        pass
