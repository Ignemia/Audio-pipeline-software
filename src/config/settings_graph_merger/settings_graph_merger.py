"""Merges the graph section of an imported settings file onto the current wiring."""

from src.common import NodeIdNormalizer
from src.config.graph_edge_parser import GraphEdgeParser
from src.config.import_report_constants.enums import ImportAction
from src.config.import_report_paths import ImportReportPaths
from src.config.node_settings_model import NodeSettingsModel
from src.config.report_value_formatter import ReportValueFormatter
from src.config.runtime_environment_policy import RuntimeEnvironmentPolicy
from src.config.settings_graph_merger.utils import (
    Config_Describe_Edge,
    Config_Describe_Edge_Rejection,
    Config_Drop_Unfed_Wires,
)
from src.config.settings_import_constants import SettingsImportConstants
from src.config.settings_import_report import SettingsImportReport
from src.config.settings_json_keys import SettingsJsonKeys
from src.config.user_settings_document import UserSettingsDocument
from src.diagnostics import LoggedFailure, RuntimeEventCategory
from src.dsp_graph import ExecutionPlanCompiler, GraphEdge, INodeGraphView


class SettingsGraphMerger:
    """Merges canvas nodes and wires; refuses every wire the graph could not run."""

    def __init__(
        self,
        graph: INodeGraphView | None = None,
        env_policy: RuntimeEnvironmentPolicy | None = None,
    ) -> None:
        """Bind the live graph and the rules that lock nodes (None: every node is usable)."""
        try:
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
        except Exception as exc:
            raise RuntimeError(f"Failed to judge the node {node_id}: {exc}") from exc
        finally:
            pass

    def m_merge(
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
            fields = report.m_take_object(
                ImportReportPaths.GRAPH,
                section,
                SettingsImportConstants.MSG_INVALID_GRAPH_SECTION,
            )
            if fields is None:
                return active_nodes, edges

            known_ids = set(known_nodes.keys())
            if SettingsJsonKeys.ACTIVE_NODES in fields:
                active_nodes = self.__m_merge_active_nodes(
                    fields.get(SettingsJsonKeys.ACTIVE_NODES),
                    current,
                    known_ids,
                    report,
                )
            refused_before = report.m_get_count(ImportAction.REJECTED)
            if SettingsJsonKeys.EDGES in fields:
                policy = self.__m_env_policy or RuntimeEnvironmentPolicy()
                edges = self.__m_merge_edges(
                    fields.get(SettingsJsonKeys.EDGES),
                    active_nodes,
                    {nid: policy.m_get_filter_name(nid, self.__m_graph) for nid in known_ids},
                    edges,
                    report,
                )
            if not isinstance(fields.get(SettingsJsonKeys.EDGES), list):
                return self.__m_fit_kept_edges(active_nodes, current, report)
            is_refused = report.m_get_count(ImportAction.REJECTED) > refused_before
            if is_refused and self.__m_is_cut_off(edges, current):
                report.m_reject(
                    ImportReportPaths.s_Join(ImportReportPaths.GRAPH, SettingsJsonKeys.EDGES),
                    fields.get(SettingsJsonKeys.EDGES),
                    SettingsImportConstants.MSG_EDGES_CUT_OFF,
                )
                return list(current.m_get_active_nodes()), list(current.m_get_edges())
            for key in (SettingsJsonKeys.ACTIVE_NODES, SettingsJsonKeys.EDGES):
                if isinstance(fields.get(key), list):
                    self.__m_record_taken_list(key, report)
            return active_nodes, edges
        except Exception as exc:
            report.m_reject(
                ImportReportPaths.GRAPH,
                None,
                LoggedFailure.s_Answer(
                    SettingsImportConstants.MSG_SECTION_FAILED, exc, RuntimeEventCategory.SETTINGS
                ).m_get_message(),
            )
            return (list(current.m_get_active_nodes()), list(current.m_get_edges()))
        finally:
            pass

    def __m_is_cut_off(self, edges: list[GraphEdge], current: UserSettingsDocument) -> bool:
        """Return True when these wires lead nowhere, but the current ones reach the output."""
        try:
            return not ExecutionPlanCompiler.s_LeadsToOutput(
                edges
            ) and ExecutionPlanCompiler.s_LeadsToOutput(list(current.m_get_edges()))
        except Exception as exc:
            raise RuntimeError("Failed to follow the wiring to the output") from exc
        finally:
            pass

    def __m_record_taken_list(self, key: str, report: SettingsImportReport) -> bool:
        """Report that the nodes or the wires of the file, without the refused ones, are used."""
        try:
            shape = ReportValueFormatter.s_DescribeShape([])
            return report.m_record(
                ImportReportPaths.s_Join(ImportReportPaths.GRAPH, key),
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
                if edge.m_source_id in on_canvas and edge.m_target_id in on_canvas
            ]
            if not self.__m_is_cut_off(kept, current):
                if active_nodes != current.m_get_active_nodes():
                    self.__m_record_taken_list(SettingsJsonKeys.ACTIVE_NODES, report)
                return active_nodes, kept
            report.m_reject(
                ImportReportPaths.s_Join(ImportReportPaths.GRAPH, SettingsJsonKeys.ACTIVE_NODES),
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
            path = ImportReportPaths.s_Join(ImportReportPaths.GRAPH, SettingsJsonKeys.ACTIVE_NODES)
            items = report.m_take_list(
                path, raw_active, SettingsImportConstants.MSG_INVALID_ACTIVE_NODES
            )
            if items is None:
                return list(current.m_get_active_nodes())
            cleaned: list[object] = []
            for index, item in enumerate(items):
                entry_path = ImportReportPaths.s_Index(path, index)
                if not isinstance(item, str) or not item.strip():
                    report.m_reject(
                        entry_path, item, SettingsImportConstants.MSG_INVALID_ACTIVE_NODES
                    )
                    continue
                nid = NodeIdNormalizer.s_Normalize(item)
                if nid not in known_ids:
                    report.m_reject(
                        entry_path, item, SettingsImportConstants.MSG_NODE_UNRECOGNISED
                    )
                    continue
                if not self.m_is_node_usable(nid):
                    report.m_reject(entry_path, item, SettingsImportConstants.MSG_NODE_LOCKED)
                    continue
                cleaned.append(nid)
            return UserSettingsDocument.s_NormalizeActiveNodes(cleaned)
        except Exception as exc:
            report.m_reject(
                ImportReportPaths.s_Join(ImportReportPaths.GRAPH, SettingsJsonKeys.ACTIVE_NODES),
                None,
                LoggedFailure.s_Answer(
                    SettingsImportConstants.MSG_SECTION_FAILED, exc, RuntimeEventCategory.SETTINGS
                ).m_get_message(),
            )
            return list(current.m_get_active_nodes())
        finally:
            pass

    def __m_merge_edges(
        self,
        raw_edges: object,
        active_nodes: list[str],
        names: dict[str, str],
        fallback: list[GraphEdge],
        report: SettingsImportReport,
    ) -> list[GraphEdge]:
        """Parse, deduplicate, and topologically guard the requested edge list."""
        try:
            path = ImportReportPaths.s_Join(ImportReportPaths.GRAPH, SettingsJsonKeys.EDGES)
            items = report.m_take_list(
                path, raw_edges, SettingsImportConstants.MSG_INVALID_EDGES_LIST
            )
            if items is None:
                return fallback
            active_ids = set(active_nodes)
            kept: list[GraphEdge] = []
            seen: set[GraphEdge] = set()
            requested: list[GraphEdge] = []
            places: dict[GraphEdge, str] = {}
            for index, item in enumerate(items):
                entry_path = ImportReportPaths.s_Index(path, index)
                entry = report.m_take_object(
                    entry_path, item, SettingsImportConstants.MSG_INVALID_EDGE_ENTRY
                )
                if entry is None:
                    continue
                parse_res = GraphEdgeParser.s_Parse(entry)
                edge = parse_res.m_get_data()
                if parse_res.m_is_err() or edge is None:
                    report.m_reject(entry_path, entry, parse_res.m_get_message())
                    continue
                requested.append(edge)
                label = Config_Describe_Edge(edge)
                rejection = Config_Describe_Edge_Rejection(
                    edge, active_ids, names, seen, kept, self.m_is_node_usable
                )
                if rejection is not None:
                    report.m_reject(entry_path, label, rejection)
                    continue
                seen.add(edge)
                kept.append(edge)
                places[edge] = entry_path
            if self.__m_env_policy is not None:
                # Join the chain again where a locked node was taken out of it.
                for edge in self.__m_env_policy.m_drop_locked_edges(requested):
                    if (
                        Config_Describe_Edge_Rejection(
                            edge, active_ids, names, seen, kept, self.m_is_node_usable
                        )
                        is None
                    ):
                        seen.add(edge)
                        kept.append(edge)
            return Config_Drop_Unfed_Wires(kept, names, places, path, report)
        except Exception as exc:
            report.m_reject(
                ImportReportPaths.s_Join(ImportReportPaths.GRAPH, SettingsJsonKeys.EDGES),
                None,
                LoggedFailure.s_Answer(
                    SettingsImportConstants.MSG_SECTION_FAILED, exc, RuntimeEventCategory.SETTINGS
                ).m_get_message(),
            )
            return fallback
        finally:
            pass
