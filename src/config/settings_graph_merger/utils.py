"""Stateless path, classification, edge validation, and cycle helpers."""

from collections.abc import Callable

from src.config.i_import_field_domain import IImportFieldDomain
from src.config.import_classification import ImportClassification
from src.config.import_report_constants.enums import ImportAction
from src.config.numeric_clamp_helper import NumericClampHelper
from src.config.report_value_formatter import ReportValueFormatter
from src.config.settings_import_constants import SettingsImportConstants
from src.config.settings_import_report import SettingsImportReport
from src.dsp_graph import GraphConstants, GraphEdge


def Config_Join_Path(parent: str, child: str) -> str:
    """Build a dotted report path segment."""
    try:
        return f"{parent}{SettingsImportConstants.PATH_SEPARATOR}{child}"
    except Exception:
        return child
    finally:
        pass


def Config_Indexed_Path(parent: str, index: int) -> str:
    """Build an array report path such as 'graph.edges[3]'."""
    try:
        return (
            f"{parent}{SettingsImportConstants.INDEX_OPEN}{index}"
            f"{SettingsImportConstants.INDEX_CLOSE}"
        )
    except Exception:
        return parent
    finally:
        pass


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


def Config_Preview_Classification(
    domain: IImportFieldDomain,
    raw: object,
) -> ImportClassification:
    """Decide one value's disposition, including its report wording, without recording it."""
    try:
        if raw is None:
            if domain.m_allows_null():
                return ImportClassification(
                    True,
                    None,
                    ImportAction.APPLIED,
                    SettingsImportConstants.MSG_APPLIED,
                )
            return ImportClassification(
                False,
                None,
                ImportAction.REJECTED,
                SettingsImportConstants.MSG_NULL_REJECTED,
            )
        parsed = domain.m_parse(raw)
        if parsed is None:
            reason = (
                SettingsImportConstants.MSG_ENUM_REJECTED.format(
                    bounds=domain.m_describe_bounds()
                )
                if domain.m_is_enumerated()
                else SettingsImportConstants.MSG_BAD_TYPE.format(
                    expected=domain.m_describe_expected_type()
                )
            )
            return ImportClassification(False, None, ImportAction.REJECTED, reason)
        if domain.m_is_numeric() and not domain.m_is_in_domain(parsed):
            clamped = domain.m_clamp(parsed)
            return ImportClassification(
                True,
                clamped,
                ImportAction.CLAMPED,
                SettingsImportConstants.MSG_CLAMPED.format(
                    bounds=domain.m_describe_bounds(),
                    direction=ReportValueFormatter.s_DescribeDirection(parsed, clamped),
                ),
            )
        coerced = isinstance(raw, str) and not isinstance(parsed, str)
        return ImportClassification(
            True,
            parsed,
            ImportAction.CLAMPED if coerced else ImportAction.APPLIED,
            (
                SettingsImportConstants.MSG_COERCED
                if coerced
                else SettingsImportConstants.MSG_APPLIED
            ),
        )
    except Exception as exc:
        return ImportClassification(False, None, ImportAction.REJECTED, str(exc))
    finally:
        pass


def Config_Preview_And_Record(
    outcome: ImportClassification,
    path: str,
    raw: object,
    report: SettingsImportReport,
) -> bool:
    """Write the report entry describing how one raw value was handled."""
    try:
        report.m_record(
            path,
            outcome.m_get_action(),
            ReportValueFormatter.s_DescribeValue(raw),
            (
                ReportValueFormatter.s_DescribeValue(outcome.m_get_value())
                if outcome.m_is_accepted()
                else None
            ),
            outcome.m_get_reason(),
        )
        return True
    except Exception:
        return False
    finally:
        pass


def Config_Parse_Axis_Float(raw_value: object) -> float | None:
    """Parse clamped numeric coordinate axis safely."""
    try:
        return NumericClampHelper.s_ParseFloat(raw_value)
    except Exception:
        return None
    finally:
        pass

