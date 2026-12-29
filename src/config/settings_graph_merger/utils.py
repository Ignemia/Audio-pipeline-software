"""Checks and labels of single wires for SettingsGraphMerger."""

from collections.abc import Callable

from src.config.settings_import_constants import SettingsImportConstants
from src.config.settings_import_report import SettingsImportReport
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_graph import (
    ExecutionPlanCompiler,
    FilterMessage,
    GraphConstants,
    GraphEdge,
    InputPortRole,
)


def Config_Describe_Edge(edge: GraphEdge) -> str:
    """Render an edge as the short label shown in the report's 'from' column."""
    try:
        return (
            f"{edge.m_source_id}{SettingsImportConstants.EDGE_ARROW}"
            f"{edge.m_target_id}"
        )
    except Exception:
        return ""
    finally:
        pass


def Config_Describe_Edge_Rejection(
    edge: GraphEdge,
    active_ids: set[str],
    names: dict[str, str],
    seen: set[GraphEdge],
    kept: list[GraphEdge],
    is_node_usable: Callable[[str], bool],
) -> str | None:
    """Return why one parsed edge cannot enter the merged graph, or None to keep it.

    names has the display name of every node id the app knows.
    """
    try:
        for nid in (edge.m_source_id, edge.m_target_id):
            if nid not in names:
                return SettingsImportConstants.MSG_EDGE_NODE_UNKNOWN
            if not is_node_usable(nid):
                return FilterMessage.s_Name(SettingsImportConstants.MSG_NODE_LOCKED, names[nid])
        for nid in (edge.m_source_id, edge.m_target_id):
            if nid not in active_ids:
                return FilterMessage.s_Name(
                    SettingsImportConstants.MSG_EDGE_NODE_INACTIVE, names[nid]
                )
        if edge in seen:
            return SettingsImportConstants.MSG_EDGE_DUPLICATE
        return ExecutionPlanCompiler.s_FindWireProblem(names, [*kept, edge]) or None
    except Exception as exc:
        return LoggedFailure.s_Answer(
            SettingsImportConstants.MSG_SECTION_FAILED, exc, RuntimeEventCategory.SETTINGS
        ).m_get_message()
    finally:
        pass


def Config_Drop_Unfed_Wires(
    kept: list[GraphEdge],
    names: dict[str, str],
    paths: dict[GraphEdge, str],
    list_path: str,
    report: SettingsImportReport,
) -> list[GraphEdge]:
    """Return kept without the wires from a node that gets no sound itself, each one reported.

    paths gives the place of each wire in the file; a wire that the file lacks gets list_path.
    """
    try:
        remaining = list(kept)
        while unfed := ExecutionPlanCompiler.s_FindUnfedSource(names, remaining):
            reason = FilterMessage.s_Name(GraphConstants.MSG_NODE_WITHOUT_INPUT, names[unfed])
            for edge in list(remaining):
                if edge.m_source_id == unfed and edge.m_target_port == InputPortRole.MAIN:
                    remaining.remove(edge)
                    path = paths.get(edge, list_path)
                    report.m_reject(path, Config_Describe_Edge(edge), reason)
        return remaining
    except Exception as exc:
        raise RuntimeError("Failed to drop the wires of nodes without an input") from exc
    finally:
        pass
