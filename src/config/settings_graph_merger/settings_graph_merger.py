"""Stateless graph and layout section merger helpers."""

from src.config.default_settings_factory import DefaultSettingsFactory
from src.config.import_classification import ImportClassification
from src.config.import_report_constants.enums import ImportAction
from src.config.import_report_paths import ImportReportPaths
from src.config.node_position2_d import NodePosition2D
from src.config.node_settings_model import NodeSettingsModel
from src.config.numeric_clamp_helper import NumericClampHelper
from src.config.report_value_formatter import ReportValueFormatter
from src.config.runtime_environment_policy import RuntimeEnvironmentPolicy
from src.config.settings_graph_merger.utils import (
    Config_Describe_Edge,
    Config_Describe_Edge_Rejection,
    Config_Edge_Signature,
    Config_Has_Path,
    Config_Indexed_Path,
    Config_Join_Path,
    Config_Preview_And_Record,
    Config_Preview_Classification,
)
from src.config.settings_import_constants import SettingsImportConstants
from src.config.settings_import_report import SettingsImportReport
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.settings_value_domain_resolver import SettingsValueDomainResolver
from src.config.user_settings_document import UserSettingsDocument
from src.dsp_graph import GraphConstants, GraphEdge, INodeGraphView


class SettingsGraphMerger:
    """Merges canvas nodes, DAG edges, and 2D coordinates onto the active document."""

    def __init__(
        self,
        domains: SettingsValueDomainResolver,
        graph: INodeGraphView | None = None,
        env_policy: RuntimeEnvironmentPolicy | None = None,
    ) -> None:
        """Initialize graph and position section merger."""
        try:
            self.__m_domains: SettingsValueDomainResolver = domains
            self.__m_graph: INodeGraphView | None = graph
            self.__m_env_policy: RuntimeEnvironmentPolicy | None = env_policy
        except Exception as exc:
            raise ValueError("Failed to initialize SettingsGraphMerger") from exc
        finally:
            pass

    def m_is_node_usable(self, node_id: str) -> bool:
        """Apply the active runtime environment gate to one canvas node id."""
        try:
            policy = self.__m_env_policy
            graph = self.__m_graph
            if policy is None or graph is None:
                return True
            return policy.m_is_node_id_usable(node_id, graph)
        except Exception:
            return False
        finally:
            pass

    def m_merge_graph(
        self,
        section: object,
        current: UserSettingsDocument,
        known_nodes: dict[str, NodeSettingsModel],
        report: SettingsImportReport,
    ) -> tuple[list[str], list[GraphEdge]]:
        """Merge the canvas node set and wiring, pre-validating every edge before it lands."""
        try:
            active_nodes = list(current.m_get_active_nodes())
            edges = list(current.m_get_edges())
            if section is None:
                return active_nodes, edges
            if not isinstance(section, dict):
                report.m_record(
                    ImportReportPaths.GRAPH,
                    ImportAction.REJECTED,
                    ReportValueFormatter.s_DescribeShape(section),
                    None,
                    SettingsImportConstants.MSG_INVALID_GRAPH_SECTION,
                )
                return active_nodes, edges

            known_ids = set(known_nodes.keys())
            if SettingsJsonKeys.ACTIVE_NODES in section:
                active_nodes = self.__m_merge_active_nodes(
                    section.get(SettingsJsonKeys.ACTIVE_NODES),
                    current,
                    known_ids,
                    report,
                )
            if SettingsJsonKeys.EDGES in section:
                edges = self.__m_merge_edges(
                    section.get(SettingsJsonKeys.EDGES),
                    active_nodes,
                    known_ids,
                    edges,
                    report,
                )
            if not isinstance(section.get(SettingsJsonKeys.EDGES), list):
                return self.__m_fit_kept_edges(active_nodes, current, report)
            for key in (SettingsJsonKeys.ACTIVE_NODES, SettingsJsonKeys.EDGES):
                if isinstance(section.get(key), list):
                    self.__m_record_taken_list(key, report)
            return active_nodes, edges
        except Exception as exc:
            report.m_reject(
                ImportReportPaths.GRAPH,
                None,
                f"{SettingsImportConstants.MSG_SECTION_FAILED}: {exc}",
            )
            return (list(current.m_get_active_nodes()), list(current.m_get_edges()))
        finally:
            pass

    def __m_record_taken_list(self, key: str, report: SettingsImportReport) -> bool:
        """Report that the nodes or the wires of the file, without the refused ones, are used."""
        try:
            shape = ReportValueFormatter.s_DescribeShape([])
            return report.m_record(
                Config_Join_Path(ImportReportPaths.GRAPH, key),
                ImportAction.APPLIED,
                shape,
                shape,
                SettingsImportConstants.MSG_APPLIED,
            )
        except Exception:
            return False
        finally:
            pass

    def __m_fit_kept_edges(
        self,
        active_nodes: list[str],
        current: UserSettingsDocument,
        report: SettingsImportReport,
    ) -> tuple[list[str], list[GraphEdge]]:
        """Take nodes that left the canvas out of the current wiring, or refuse the new canvas.

        Without a wiring in the file, a missing node would cut the voice off from the output.
        """
        try:
            edges = list(current.m_get_edges())
            on_canvas = set(active_nodes)
            kept = [
                edge
                for edge in edges
                if edge.m_get_source_id() in on_canvas and edge.m_get_target_id() in on_canvas
            ]
            ends = (GraphConstants.INPUT_NODE_ID, GraphConstants.OUTPUT_NODE_ID)
            if Config_Has_Path(kept, *ends) or not Config_Has_Path(edges, *ends):
                if active_nodes != current.m_get_active_nodes():
                    self.__m_record_taken_list(SettingsJsonKeys.ACTIVE_NODES, report)
                return active_nodes, kept
            report.m_reject(
                Config_Join_Path(ImportReportPaths.GRAPH, SettingsJsonKeys.ACTIVE_NODES),
                active_nodes,
                SettingsImportConstants.MSG_NODES_WITHOUT_EDGES,
            )
            return list(current.m_get_active_nodes()), edges
        except Exception as exc:
            raise RuntimeError("Failed to fit the current wiring to the canvas") from exc
        finally:
            pass

    def __m_merge_active_nodes(
        self,
        raw_active: object,
        current: UserSettingsDocument,
        known_ids: set[str],
        report: SettingsImportReport,
    ) -> list[str]:
        """Normalize the requested canvas set, dropping ids this build cannot host."""
        try:
            from src.api import NodeIdNormalizer

            path = Config_Join_Path(ImportReportPaths.GRAPH, SettingsJsonKeys.ACTIVE_NODES)
            if not isinstance(raw_active, list):
                report.m_record(
                    path,
                    ImportAction.REJECTED,
                    ReportValueFormatter.s_DescribeShape(raw_active),
                    None,
                    SettingsImportConstants.MSG_INVALID_ACTIVE_NODES,
                )
                return list(current.m_get_active_nodes())
            cleaned: list[object] = []
            for index, item in enumerate(raw_active):
                entry_path = Config_Indexed_Path(path, index)
                if not isinstance(item, str) or not item.strip():
                    report.m_record(
                        entry_path,
                        ImportAction.REJECTED,
                        ReportValueFormatter.s_DescribeValue(item),
                        None,
                        SettingsImportConstants.MSG_INVALID_ACTIVE_NODES,
                    )
                    continue
                nid = NodeIdNormalizer.s_Normalize(item)
                if nid not in known_ids:
                    report.m_record(
                        entry_path,
                        ImportAction.REJECTED,
                        item,
                        None,
                        SettingsImportConstants.MSG_NODE_UNRECOGNISED,
                    )
                    continue
                if not self.m_is_node_usable(nid):
                    report.m_record(
                        entry_path,
                        ImportAction.REJECTED,
                        item,
                        None,
                        SettingsImportConstants.MSG_NODE_LOCKED,
                    )
                    continue
                cleaned.append(nid)
            return UserSettingsDocument.s_NormalizeActiveNodes(cleaned)
        except Exception as exc:
            report.m_reject(
                Config_Join_Path(ImportReportPaths.GRAPH, SettingsJsonKeys.ACTIVE_NODES),
                None,
                f"{SettingsImportConstants.MSG_SECTION_FAILED}: {exc}",
            )
            return list(current.m_get_active_nodes())
        finally:
            pass

    def __m_merge_edges(
        self,
        raw_edges: object,
        active_nodes: list[str],
        known_ids: set[str],
        fallback: list[GraphEdge],
        report: SettingsImportReport,
    ) -> list[GraphEdge]:
        """Parse, deduplicate, and topologically guard the requested edge list."""
        try:
            from src.api import GraphEdgeParser

            path = Config_Join_Path(ImportReportPaths.GRAPH, SettingsJsonKeys.EDGES)
            if not isinstance(raw_edges, list):
                report.m_record(
                    path,
                    ImportAction.REJECTED,
                    ReportValueFormatter.s_DescribeShape(raw_edges),
                    None,
                    SettingsImportConstants.MSG_INVALID_EDGES_LIST,
                )
                return fallback
            active_ids = set(active_nodes)
            kept: list[GraphEdge] = []
            seen: set[tuple[str, str, str]] = set()
            requested: list[GraphEdge] = []
            for index, item in enumerate(raw_edges):
                entry_path = Config_Indexed_Path(path, index)
                if not isinstance(item, dict):
                    report.m_record(
                        entry_path,
                        ImportAction.REJECTED,
                        ReportValueFormatter.s_DescribeShape(item),
                        None,
                        SettingsImportConstants.MSG_INVALID_EDGE_ENTRY,
                    )
                    continue
                parse_res = GraphEdgeParser.s_Parse(item)
                edge = parse_res.m_get_data()
                if parse_res.m_is_err() or edge is None:
                    report.m_record(
                        entry_path,
                        ImportAction.REJECTED,
                        ReportValueFormatter.s_DescribeShape(item),
                        None,
                        parse_res.m_get_message(),
                    )
                    continue
                requested.append(edge)
                label = Config_Describe_Edge(edge)
                rejection = Config_Describe_Edge_Rejection(
                    edge, active_ids, known_ids, seen, kept, self.m_is_node_usable
                )
                if rejection is not None:
                    report.m_record(entry_path, ImportAction.REJECTED, label, None, rejection)
                    continue
                seen.add(Config_Edge_Signature(edge))
                kept.append(edge)
            if self.__m_env_policy is not None:
                # Join the chain again where a locked node was taken out of it.
                for edge in self.__m_env_policy.m_drop_locked_edges(requested):
                    if (
                        Config_Describe_Edge_Rejection(
                            edge, active_ids, known_ids, seen, kept, self.m_is_node_usable
                        )
                        is None
                    ):
                        seen.add(Config_Edge_Signature(edge))
                        kept.append(edge)
            return kept
        except Exception as exc:
            report.m_reject(
                Config_Join_Path(ImportReportPaths.GRAPH, SettingsJsonKeys.EDGES),
                None,
                f"{SettingsImportConstants.MSG_SECTION_FAILED}: {exc}",
            )
            return fallback
        finally:
            pass

    def m_merge_positions(
        self,
        section: object,
        base_map: dict[str, NodePosition2D],
        known_nodes: dict[str, NodeSettingsModel],
        report: SettingsImportReport,
    ) -> dict[str, NodePosition2D]:
        """Merge canvas coordinates, clamping them into the NodePosition2D bounds."""
        try:
            merged = {
                key: NodePosition2D(pos.m_get_x(), pos.m_get_y())
                for key, pos in base_map.items()
            }
            if section is None:
                return merged
            if not isinstance(section, dict):
                report.m_record(
                    ImportReportPaths.LAYOUT,
                    ImportAction.REJECTED,
                    ReportValueFormatter.s_DescribeShape(section),
                    None,
                    SettingsImportConstants.MSG_INVALID_LAYOUT_SECTION,
                )
                return merged
            raw_positions = section.get(SettingsJsonKeys.NODE_POSITIONS)
            if raw_positions is None:
                return merged
            if not isinstance(raw_positions, dict):
                report.m_record(
                    ImportReportPaths.POSITIONS,
                    ImportAction.REJECTED,
                    ReportValueFormatter.s_DescribeShape(raw_positions),
                    None,
                    SettingsImportConstants.MSG_INVALID_POSITION_MAP,
                )
                return merged
            for raw_key, entry in raw_positions.items():
                from src.api import NodeIdNormalizer

                nid = NodeIdNormalizer.s_Normalize(str(raw_key))
                dom_key = DefaultSettingsFactory.s_ToDomNodeId(nid)
                path = Config_Join_Path(ImportReportPaths.POSITIONS, str(raw_key))
                if nid not in known_nodes:
                    report.m_record(
                        path,
                        ImportAction.REJECTED,
                        ReportValueFormatter.s_DescribeShape(entry),
                        None,
                        SettingsImportConstants.MSG_NODE_UNRECOGNISED,
                    )
                    continue
                if not isinstance(entry, dict):
                    report.m_record(
                        path,
                        ImportAction.REJECTED,
                        ReportValueFormatter.s_DescribeShape(entry),
                        None,
                        SettingsImportConstants.MSG_INVALID_POSITION_ENTRY,
                    )
                    continue
                coords = self.__m_clean_position_coords(entry, path, report)
                if coords is None:
                    continue
                merged[dom_key] = NodePosition2D(x=coords[0], y=coords[1])
            return merged
        except Exception as exc:
            report.m_reject(
                ImportReportPaths.POSITIONS,
                None,
                f"{SettingsImportConstants.MSG_SECTION_FAILED}: {exc}",
            )
            return {
                key: NodePosition2D(pos.m_get_x(), pos.m_get_y())
                for key, pos in base_map.items()
            }
        finally:
            pass

    def __m_clean_position_coords(
        self,
        entry: dict[str, object],
        path: str,
        report: SettingsImportReport,
    ) -> tuple[float, float] | None:
        """Classify both axes before writing so a half-valid entry never moves a card."""
        try:
            outcomes: dict[str, tuple[object, ImportClassification]] = {}
            for axis in (SettingsJsonKeys.X, SettingsJsonKeys.Y):
                domain = self.__m_domains.m_resolve_position_field(axis)
                if domain is None:
                    continue
                raw_value = entry.get(axis)
                outcomes[axis] = (raw_value, Config_Preview_Classification(domain, raw_value))
            if len(outcomes) < 2:
                report.m_record(
                    path,
                    ImportAction.REJECTED,
                    ReportValueFormatter.s_DescribeShape(entry),
                    None,
                    SettingsImportConstants.MSG_INVALID_POSITION_COORDS,
                )
                return None
            accepted: dict[str, float] = {}
            for axis, (_raw, outcome) in outcomes.items():
                if not outcome.m_is_accepted():
                    continue
                value = NumericClampHelper.s_ParseFloat(outcome.m_get_value())
                if value is None:
                    continue
                accepted[axis] = value
            if SettingsJsonKeys.X not in accepted or SettingsJsonKeys.Y not in accepted:
                report.m_record(
                    path,
                    ImportAction.REJECTED,
                    ReportValueFormatter.s_DescribeShape(entry),
                    None,
                    SettingsImportConstants.MSG_INVALID_POSITION_COORDS,
                )
                return None
            for axis, (raw_value, outcome) in outcomes.items():
                Config_Preview_And_Record(
                    outcome, Config_Join_Path(path, axis), raw_value, report
                )
            return (accepted[SettingsJsonKeys.X], accepted[SettingsJsonKeys.Y])
        except Exception:
            return None
        finally:
            pass
