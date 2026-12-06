"""Tolerant settings import: deep-merge onto the CURRENT document, clamp, report, apply, persist.

Plan: docs/plans/settings_export_import_plan.html (Views S21A-IMP-*). Binding product decisions:

* Import merges onto the live document (``PipelineStateStoreService.get_document_snapshot()``),
  never onto factory defaults, so an absent section or key means "keep the current value".
* One bad field never fails the file. Continuous numeric values outside the interval published by
  the owning node constant are clamped to that bound; wrong types, unknown keys, unknown node ids,
  and edges referencing unknown nodes are dropped; discrete domains (block size, modes, enums) are
  rejected instead of snapped. Every examined field becomes exactly one report entry.
* The single whole-file refusal is ``schema_version`` newer than
  ``SettingsSchemaConstants.CURRENT_SCHEMA_VERSION`` (forward compatibility can only be guessed by
  the tool that wrote the file).

Result messages are deliberately free of the token ``not found``: ``HttpStatusMapper.map_status``
sniffs that substring out of the result message and answers 404, so import wording says
"unrecognised" instead. Per-entry reasons live in ``data``, which the mapper never inspects.
"""

from collections.abc import Callable
from typing import ClassVar

from src.api.graph_edge_parser import GraphEdgeParser, NodeIdNormalizer
from src.config.environment import RuntimeEnvironmentPolicy
from src.config.import_domains import ImportFieldDomain, SettingsValueDomainResolver
from src.config.import_report import (
    ImportAction,
    ImportReportConstants,
    ReportValueFormatter,
    SettingsImportReport,
)
from src.config.schema import (
    DefaultSettingsFactory,
    GlobalSettingsModel,
    NodePosition2D,
    NodeSettingsModel,
    NumericClampHelper,
    SettingsJsonKeys,
    SettingsSchemaConstants,
    SettingsSchemaMigrator,
    UserSettingsDocument,
)
from src.dsp_core import ServiceResult, StatusCode
from src.dsp_graph import AudioGraphService, GraphConstants, GraphEdge


class SettingsImportConstants:
    """Response keys, dotted path prefixes, and the import reason catalog."""

    REPORT: str = "report"
    LIVE_APPLIED: str = "live_applied"
    PERSISTED: str = "persisted"

    PATH_SEPARATOR: str = "."
    INDEX_OPEN: str = "["
    INDEX_CLOSE: str = "]"
    EDGE_ARROW: str = " -> "
    PATH_GLOBAL: str = SettingsJsonKeys.GLOBAL
    PATH_NODES: str = SettingsJsonKeys.NODES
    PATH_GRAPH: str = SettingsJsonKeys.GRAPH
    PATH_LAYOUT: str = SettingsJsonKeys.LAYOUT
    PATH_UI: str = SettingsJsonKeys.UI
    PATH_LIVE: str = "live"
    PATH_PERSIST: str = "persist"

    KNOWN_ROOT_KEYS: ClassVar[frozenset[str]] = frozenset(
        {
            SettingsJsonKeys.SCHEMA_VERSION,
            SettingsJsonKeys.APP_VERSION,
            SettingsJsonKeys.SAVED_AT_ISO,
            SettingsJsonKeys.GLOBAL,
            SettingsJsonKeys.NODES,
            SettingsJsonKeys.GRAPH,
            SettingsJsonKeys.LAYOUT,
            SettingsJsonKeys.UI,
        }
    )
    ENVELOPE_KEYS: ClassVar[frozenset[str]] = frozenset(
        {
            "document_kind",
            "exported_at_iso",
            "sections",
        }
    )

    MSG_IMPORT_OK: str = "Settings document imported"
    MSG_IMPORT_EMPTY: str = "The settings file contained no importable field"
    MSG_VERSION_ABSENT: str = (
        "File has no schema_version: parsed at the current version with field-level best effort"
    )
    MSG_VERSION_UNPARSABLE: str = (
        "File schema_version is not a whole number: parsed at the current version"
    )
    MSG_VERSION_FUTURE: str = (
        "Settings file was created by a newer ResonantAudio schema version and was refused"
    )
    MSG_MIGRATED: str = "File schema v{version} was upgraded to v{current} before merging"
    MSG_APPLIED: str = "Applied over the current value"
    MSG_CLAMPED: str = "Value {direction} {bounds}; snapped to the nearest legal value"
    MSG_COERCED: str = "Numeric text in the file was coerced to a number"
    MSG_BAD_TYPE: str = "{expected}; kept the current value"
    MSG_ENUM_REJECTED: str = "Expected {bounds}; kept the current value"
    MSG_NULL_REJECTED: str = "Expected a value, not null; kept the current value"
    MSG_UNKNOWN_KEY: str = "Unrecognised key for this target; nothing was written"
    MSG_NODE_UNRECOGNISED: str = "Unrecognised node identifier for this build; nothing was created"
    MSG_INVALID_GLOBAL_SECTION: str = SettingsSchemaConstants.MSG_INVALID_GLOBAL_SECTION
    MSG_INVALID_NODES_SECTION: str = SettingsSchemaConstants.MSG_INVALID_NODES_SECTION
    MSG_INVALID_NODE_ENTRY: str = SettingsSchemaConstants.MSG_INVALID_NODE_ENTRY
    MSG_INVALID_GRAPH_SECTION: str = SettingsSchemaConstants.MSG_INVALID_GRAPH_SECTION
    MSG_INVALID_LAYOUT_SECTION: str = SettingsSchemaConstants.MSG_INVALID_LAYOUT_SECTION
    MSG_INVALID_PARAMS_SECTION: str = "Field 'params' must be an object of parameter values"
    MSG_INVALID_ACTIVE_NODES: str = SettingsSchemaConstants.MSG_INVALID_ACTIVE_NODES
    MSG_INVALID_EDGES_LIST: str = SettingsSchemaConstants.MSG_INVALID_EDGES_LIST
    MSG_INVALID_EDGE_ENTRY: str = "Each edge entry must be an object"
    MSG_INVALID_POSITION_MAP: str = "Field 'node_positions' must be an object of node coordinates"
    MSG_INVALID_POSITION_ENTRY: str = SettingsSchemaConstants.MSG_INVALID_POSITION_ENTRY
    MSG_INVALID_POSITION_COORDS: str = SettingsSchemaConstants.MSG_INVALID_POSITION_COORDS
    MSG_EDGE_NODE_UNKNOWN: str = "Edge references an unrecognised node; the edge was dropped"
    MSG_EDGE_NODE_INACTIVE: str = "Edge references a node that is not on the canvas; dropped"
    MSG_SKIPPED_UI_SECTION: str = "Exports are audio-only; window state is never imported"
    MSG_SKIPPED_AUDITION: str = "Monitor routing is transient session state and is never imported"
    MSG_SKIPPED_METADATA: str = "Document envelope metadata is informational and is not imported"
    MSG_ROOT_NOT_OBJECT: str = SettingsSchemaConstants.MSG_INVALID_ROOT
    MSG_LIVE_REJECTED: str = "Live audio runtime refused the imported settings; nothing persisted"
    MSG_PERSIST_FAILED: str = "Imported settings could not be written to local storage"


class ImportReportPaths:
    """Root report paths for whole-section decisions."""

    ROOT: str = ImportReportConstants.ROOT_PATH
    GLOBAL: str = SettingsImportConstants.PATH_GLOBAL
    NODES: str = SettingsImportConstants.PATH_NODES
    GRAPH: str = SettingsImportConstants.PATH_GRAPH
    LAYOUT: str = SettingsImportConstants.PATH_LAYOUT
    UI: str = SettingsImportConstants.PATH_UI
    AUDITION: str = (
        f"{SettingsImportConstants.PATH_GRAPH}{SettingsImportConstants.PATH_SEPARATOR}"
        f"{SettingsJsonKeys.AUDITION}"
    )
    POSITIONS: str = (
        f"{SettingsImportConstants.PATH_LAYOUT}{SettingsImportConstants.PATH_SEPARATOR}"
        f"{SettingsJsonKeys.NODE_POSITIONS}"
    )


class ImportClassification:
    """Outcome of classifying one raw value against its domain, with its report wording."""

    def __init__(
        self,
        accepted: bool,
        value: object = None,
        action: ImportAction = ImportAction.REJECTED,
        reason: str = "",
    ) -> None:
        self._accepted: bool = accepted
        self._value: object = value
        self._action: ImportAction = action
        self._reason: str = reason

    def is_accepted(self) -> bool:
        """Return True when the caller may write the value into the merged document."""
        return self._accepted

    def get_value(self) -> object:
        """Return the value to write (already clamped or coerced into the domain)."""
        return self._value

    def get_action(self) -> ImportAction:
        """Return the disposition to record for this field."""
        return self._action

    def get_reason(self) -> str:
        """Return the wording explaining the disposition."""
        return self._reason


class TolerantSettingsLoader:
    """Side-effect-free merge of a partial settings file onto a baseline document."""

    def __init__(
        self,
        domains: SettingsValueDomainResolver | None = None,
        graph: AudioGraphService | None = None,
        env_policy: RuntimeEnvironmentPolicy | None = None,
    ) -> None:
        self._domains: SettingsValueDomainResolver = (
            domains if domains is not None else SettingsValueDomainResolver()
        )
        self._graph: AudioGraphService | None = graph
        self._env_policy: RuntimeEnvironmentPolicy | None = env_policy

    def load(
        self,
        raw: object,
        current: UserSettingsDocument,
        report: SettingsImportReport,
    ) -> ServiceResult[UserSettingsDocument]:
        """Migrate, merge, clamp and report; only a future schema_version refuses the file."""
        if not isinstance(raw, dict):
            report.record(
                ImportReportPaths.ROOT,
                ImportAction.REJECTED,
                ReportValueFormatter.describe_shape(raw),
                None,
                SettingsImportConstants.MSG_ROOT_NOT_OBJECT,
            )
            return ServiceResult.s_Err(
                SettingsImportConstants.MSG_ROOT_NOT_OBJECT,
                code=StatusCode.INVALID_PARAMETER,
            )

        work = self._resolve_version(raw, report)
        if work is None:
            return ServiceResult.s_Err(
                SettingsImportConstants.MSG_VERSION_FUTURE,
                code=StatusCode.INVALID_PARAMETER,
            )

        merged_nodes = self.merge_nodes(
            work.get(SettingsJsonKeys.NODES),
            current.get_nodes(),
            report,
        )
        merged_global = self.merge_global(
            work.get(SettingsJsonKeys.GLOBAL),
            current.get_global_settings(),
            report,
        )
        active_nodes, edges = self.merge_graph(
            work.get(SettingsJsonKeys.GRAPH),
            current,
            merged_nodes,
            report,
        )
        merged_positions = self.merge_positions(
            work.get(SettingsJsonKeys.LAYOUT),
            current.get_node_positions(),
            merged_nodes,
            report,
        )
        self._record_skipped_content(work, report)

        merged = current.with_updates(
            global_settings=merged_global,
            nodes=merged_nodes,
            active_nodes=active_nodes,
            edges=edges,
            node_positions=merged_positions,
        )
        return ServiceResult.s_Ok(merged, SettingsImportConstants.MSG_IMPORT_OK)

    def _resolve_version(
        self,
        raw: dict[str, object],
        report: SettingsImportReport,
    ) -> dict[str, object] | None:
        """Gate on schema_version and reuse the existing migrator for older files."""
        key = SettingsJsonKeys.SCHEMA_VERSION
        raw_version = raw.get(key)
        if raw_version is None:
            report.add_note(SettingsImportConstants.MSG_VERSION_ABSENT)
            return raw
        parsed = NumericClampHelper.parse_int(raw_version)
        if parsed is None or parsed < SettingsSchemaConstants.MIN_SCHEMA_VERSION:
            report.add_note(SettingsImportConstants.MSG_VERSION_UNPARSABLE)
            return raw
        if parsed > SettingsSchemaConstants.CURRENT_SCHEMA_VERSION:
            report.record(
                key,
                ImportAction.REJECTED,
                parsed,
                None,
                SettingsImportConstants.MSG_VERSION_FUTURE,
            )
            return None
        if parsed < SettingsSchemaConstants.CURRENT_SCHEMA_VERSION:
            mig_res = SettingsSchemaMigrator.migrate(raw)
            migrated = mig_res.m_get_data()
            if mig_res.m_is_err() or not isinstance(migrated, dict):
                report.record(
                    key,
                    ImportAction.SKIPPED,
                    parsed,
                    None,
                    f"{mig_res.m_get_message()}; merged at the current version instead",
                )
                return raw
            report.add_note(
                SettingsImportConstants.MSG_MIGRATED.format(
                    version=parsed,
                    current=SettingsSchemaConstants.CURRENT_SCHEMA_VERSION,
                )
            )
            return migrated
        return raw

    def _record_skipped_content(
        self,
        work: dict[str, object],
        report: SettingsImportReport,
    ) -> bool:
        """Report out-of-scope content: window state, monitor routing, envelope stamps."""
        if SettingsJsonKeys.UI in work:
            report.record(
                ImportReportPaths.UI,
                ImportAction.SKIPPED,
                ReportValueFormatter.describe_shape(work.get(SettingsJsonKeys.UI)),
                None,
                SettingsImportConstants.MSG_SKIPPED_UI_SECTION,
            )
        raw_graph = work.get(SettingsJsonKeys.GRAPH)
        if isinstance(raw_graph, dict) and SettingsJsonKeys.AUDITION in raw_graph:
            report.record(
                ImportReportPaths.AUDITION,
                ImportAction.SKIPPED,
                ReportValueFormatter.describe_shape(raw_graph.get(SettingsJsonKeys.AUDITION)),
                None,
                SettingsImportConstants.MSG_SKIPPED_AUDITION,
            )
        for key in work:
            if key in SettingsImportConstants.KNOWN_ROOT_KEYS:
                continue
            reason = (
                SettingsImportConstants.MSG_SKIPPED_METADATA
                if key in SettingsImportConstants.ENVELOPE_KEYS
                else SettingsImportConstants.MSG_UNKNOWN_KEY
            )
            report.record(
                key,
                ImportAction.SKIPPED,
                ReportValueFormatter.describe_shape(work.get(key)),
                None,
                reason,
            )
        return True

    def merge_global(
        self,
        section: object,
        base: GlobalSettingsModel,
        report: SettingsImportReport,
    ) -> GlobalSettingsModel:
        """Apply every in-domain global field onto the current model, one field at a time."""
        merged = base.clone()
        if section is None:
            return merged
        if not isinstance(section, dict):
            report.record(
                ImportReportPaths.GLOBAL,
                ImportAction.REJECTED,
                ReportValueFormatter.describe_shape(section),
                None,
                SettingsImportConstants.MSG_INVALID_GLOBAL_SECTION,
            )
            return merged
        for raw_key, raw_value in section.items():
            key = str(raw_key)
            path = self._join(ImportReportPaths.GLOBAL, key)
            domain = self._domains.resolve_global_field(key)
            if domain is None:
                report.record(
                    path,
                    ImportAction.REJECTED,
                    ReportValueFormatter.describe_value(raw_value),
                    None,
                    SettingsImportConstants.MSG_UNKNOWN_KEY,
                )
                continue
            outcome = self.classify(domain, raw_value, path, report)
            if not outcome.is_accepted():
                continue
            upd_res = merged.with_updates({key: outcome.get_value()})
            updated = upd_res.m_get_data()
            if upd_res.m_is_err() or updated is None:
                report.record(
                    path,
                    ImportAction.REJECTED,
                    ReportValueFormatter.describe_value(raw_value),
                    None,
                    upd_res.m_get_message(),
                )
                continue
            merged = updated
        return merged

    def merge_nodes(
        self,
        section: object,
        base_map: dict[str, NodeSettingsModel],
        report: SettingsImportReport,
    ) -> dict[str, NodeSettingsModel]:
        """Merge each referenced node onto its current model without touching siblings."""
        merged = {nid: model.clone() for nid, model in base_map.items()}
        if section is None:
            return merged
        if not isinstance(section, dict):
            report.record(
                ImportReportPaths.NODES,
                ImportAction.REJECTED,
                ReportValueFormatter.describe_shape(section),
                None,
                SettingsImportConstants.MSG_INVALID_NODES_SECTION,
            )
            return merged
        for raw_id, entry in section.items():
            nid = NodeIdNormalizer.normalize(str(raw_id))
            path = self._join(ImportReportPaths.NODES, nid)
            anchor = merged.get(nid)
            if anchor is None:
                report.record(
                    path,
                    ImportAction.REJECTED,
                    ReportValueFormatter.describe_shape(entry),
                    None,
                    SettingsImportConstants.MSG_NODE_UNRECOGNISED,
                )
                continue
            if not isinstance(entry, dict):
                report.record(
                    path,
                    ImportAction.REJECTED,
                    ReportValueFormatter.describe_shape(entry),
                    None,
                    SettingsImportConstants.MSG_INVALID_NODE_ENTRY,
                )
                continue
            cleaned = self._clean_node_entry(nid, entry, path, report)
            if not cleaned:
                continue
            merge_res = NodeSettingsModel.from_dict(nid, cleaned, base=anchor)
            parsed_node = merge_res.m_get_data()
            if merge_res.m_is_err() or parsed_node is None:
                report.record(
                    path,
                    ImportAction.REJECTED,
                    None,
                    None,
                    merge_res.m_get_message(),
                )
                continue
            merged[nid] = parsed_node
        return merged

    def _clean_node_entry(
        self,
        node_id: str,
        entry: dict[str, object],
        path: str,
        report: SettingsImportReport,
    ) -> dict[str, object]:
        """Keep only in-domain control keys and parameters for one node entry."""
        cleaned: dict[str, object] = {}
        for control_key in (
            SettingsJsonKeys.ENABLED,
            SettingsJsonKeys.BYPASSED,
            SettingsJsonKeys.MODE,
            SettingsJsonKeys.ACTIVE_PRESET,
        ):
            if control_key not in entry:
                continue
            domain = self._domains.resolve_node_control(control_key)
            if domain is None:
                continue
            control_path = self._join(path, control_key)
            outcome = self.classify(domain, entry[control_key], control_path, report)
            if outcome.is_accepted():
                cleaned[control_key] = outcome.get_value()

        raw_params = entry.get(SettingsJsonKeys.PARAMS)
        if raw_params is None:
            return cleaned
        params_path = self._join(path, SettingsJsonKeys.PARAMS)
        if not isinstance(raw_params, dict):
            report.record(
                params_path,
                ImportAction.REJECTED,
                ReportValueFormatter.describe_shape(raw_params),
                None,
                SettingsImportConstants.MSG_INVALID_PARAMS_SECTION,
            )
            return cleaned
        accepted: dict[str, object] = {}
        for raw_key, raw_value in raw_params.items():
            key = str(raw_key)
            field_path = self._join(params_path, key)
            domain = self._domains.resolve_node_field(node_id, key)
            if domain is None:
                report.record(
                    field_path,
                    ImportAction.REJECTED,
                    ReportValueFormatter.describe_value(raw_value),
                    None,
                    SettingsImportConstants.MSG_UNKNOWN_KEY,
                )
                continue
            outcome = self.classify(domain, raw_value, field_path, report)
            if outcome.is_accepted():
                accepted[key] = outcome.get_value()
        if accepted:
            cleaned[SettingsJsonKeys.PARAMS] = accepted
        return cleaned

    def merge_graph(
        self,
        section: object,
        current: UserSettingsDocument,
        known_nodes: dict[str, NodeSettingsModel],
        report: SettingsImportReport,
    ) -> tuple[list[str], list[GraphEdge]]:
        """Merge the canvas node set and wiring, pre-validating every edge before it lands."""
        active_nodes = list(current.get_active_nodes())
        edges = list(current.get_edges())
        if section is None:
            return active_nodes, edges
        if not isinstance(section, dict):
            report.record(
                ImportReportPaths.GRAPH,
                ImportAction.REJECTED,
                ReportValueFormatter.describe_shape(section),
                None,
                SettingsImportConstants.MSG_INVALID_GRAPH_SECTION,
            )
            return active_nodes, edges

        known_ids = set(known_nodes.keys())
        if SettingsJsonKeys.ACTIVE_NODES in section:
            active_nodes = self._merge_active_nodes(
                section.get(SettingsJsonKeys.ACTIVE_NODES),
                current,
                known_ids,
                report,
            )
        if SettingsJsonKeys.EDGES in section:
            edges = self._merge_edges(
                section.get(SettingsJsonKeys.EDGES),
                active_nodes,
                known_ids,
                edges,
                report,
            )
        return active_nodes, edges

    def _merge_active_nodes(
        self,
        raw_active: object,
        current: UserSettingsDocument,
        known_ids: set[str],
        report: SettingsImportReport,
    ) -> list[str]:
        """Normalize the requested canvas set, dropping ids this build cannot host."""
        path = self._join(ImportReportPaths.GRAPH, SettingsJsonKeys.ACTIVE_NODES)
        if not isinstance(raw_active, list):
            report.record(
                path,
                ImportAction.REJECTED,
                ReportValueFormatter.describe_shape(raw_active),
                None,
                SettingsImportConstants.MSG_INVALID_ACTIVE_NODES,
            )
            return list(current.get_active_nodes())
        cleaned: list[object] = []
        for index, item in enumerate(raw_active):
            entry_path = self._indexed(path, index)
            if not isinstance(item, str) or not item.strip():
                report.record(
                    entry_path,
                    ImportAction.REJECTED,
                    ReportValueFormatter.describe_value(item),
                    None,
                    SettingsImportConstants.MSG_INVALID_ACTIVE_NODES,
                )
                continue
            nid = NodeIdNormalizer.normalize(item)
            if nid not in known_ids:
                report.record(
                    entry_path,
                    ImportAction.REJECTED,
                    item,
                    None,
                    SettingsImportConstants.MSG_NODE_UNRECOGNISED,
                )
                continue
            if not self._is_node_usable(nid):
                report.record(
                    entry_path,
                    ImportAction.REJECTED,
                    item,
                    None,
                    SettingsImportConstants.MSG_EDGE_NODE_UNKNOWN,
                )
                continue
            cleaned.append(nid)
        # Reuses the document's own rule that input and output are always on the canvas.
        return UserSettingsDocument._normalize_active_nodes(cleaned)

    def _merge_edges(
        self,
        raw_edges: object,
        active_nodes: list[str],
        known_ids: set[str],
        fallback: list[GraphEdge],
        report: SettingsImportReport,
    ) -> list[GraphEdge]:
        """Parse, deduplicate, and topologically guard the requested edge list."""
        path = self._join(ImportReportPaths.GRAPH, SettingsJsonKeys.EDGES)
        if not isinstance(raw_edges, list):
            report.record(
                path,
                ImportAction.REJECTED,
                ReportValueFormatter.describe_shape(raw_edges),
                None,
                SettingsImportConstants.MSG_INVALID_EDGES_LIST,
            )
            return fallback
        active_ids = set(active_nodes)
        kept: list[GraphEdge] = []
        seen: set[tuple[str, str, str]] = set()
        for index, item in enumerate(raw_edges):
            entry_path = self._indexed(path, index)
            if not isinstance(item, dict):
                report.record(
                    entry_path,
                    ImportAction.REJECTED,
                    ReportValueFormatter.describe_shape(item),
                    None,
                    SettingsImportConstants.MSG_INVALID_EDGE_ENTRY,
                )
                continue
            parse_res = GraphEdgeParser.parse(item)
            edge = parse_res.m_get_data()
            if parse_res.m_is_err() or edge is None:
                report.record(
                    entry_path,
                    ImportAction.REJECTED,
                    ReportValueFormatter.describe_shape(item),
                    None,
                    parse_res.m_get_message(),
                )
                continue
            label = self._describe_edge(edge)
            rejection = self._describe_edge_rejection(edge, active_ids, known_ids, seen, kept)
            if rejection is not None:
                report.record(entry_path, ImportAction.REJECTED, label, None, rejection)
                continue
            seen.add(self._edge_signature(edge))
            kept.append(edge)
        return kept

    def _describe_edge_rejection(
        self,
        edge: GraphEdge,
        active_ids: set[str],
        known_ids: set[str],
        seen: set[tuple[str, str, str]],
        kept: list[GraphEdge],
    ) -> str | None:
        """Return why one parsed edge cannot enter the merged graph, or None to keep it."""
        if edge.m_get_source_id() == edge.m_get_target_id():
            return f"{GraphConstants.MSG_SELF_LOOP}: '{edge.m_get_source_id()}'"
        for nid in (edge.m_get_source_id(), edge.m_get_target_id()):
            if nid not in known_ids:
                return f"{SettingsImportConstants.MSG_EDGE_NODE_UNKNOWN}: '{nid}'"
            if not self._is_node_usable(nid):
                return f"{SettingsImportConstants.MSG_EDGE_NODE_UNKNOWN}: '{nid}'"
        for nid in (edge.m_get_source_id(), edge.m_get_target_id()):
            if nid not in active_ids:
                return f"{SettingsImportConstants.MSG_EDGE_NODE_INACTIVE}: '{nid}'"
        if self._edge_signature(edge) in seen:
            return GraphConstants.MSG_NODE_EXISTS
        if len(kept) >= GraphConstants.MAX_EDGES:
            return GraphConstants.MSG_MAX_EDGES
        if self._creates_cycle(kept, edge):
            return GraphConstants.MSG_CYCLE_DETECTED
        return None

    def _edge_signature(self, edge: GraphEdge) -> tuple[str, str, str]:
        """Return the identity tuple that makes an edge unique in the merged list."""
        return (edge.m_get_source_id(), edge.m_get_target_id(), edge.m_get_target_port().value)

    def _is_node_usable(self, node_id: str) -> bool:
        """Apply the active runtime environment gate to one canvas node id."""
        policy = self._env_policy
        graph = self._graph
        if policy is None or graph is None:
            return True
        return policy.is_node_id_usable(node_id, graph)

    def _creates_cycle(self, kept: list[GraphEdge], edge: GraphEdge) -> bool:
        """Return True when adding one edge closes a loop in the merged wiring.

        The graph authority answers this for the live runtime; the merge needs the same answer
        before anything is persisted (``SettingsRuntimeHydrator.hydrate_runtime`` silently swaps
        the default chain when ``replace_edges`` refuses a payload), so the loader checks the
        candidate list itself: an edge ``src -> dst`` closes a loop exactly when ``dst`` already
        reaches ``src``.
        """
        adjacency: dict[str, list[str]] = {}
        for existing in kept:
            adjacency.setdefault(existing.m_get_source_id(), []).append(existing.m_get_target_id())
            adjacency.setdefault(existing.m_get_target_id(), [])
        target = edge.m_get_target_id()
        source = edge.m_get_source_id()
        pending = [target]
        visited: set[str] = set()
        while pending:
            current = pending.pop()
            if current == source:
                return True
            if current in visited:
                continue
            visited.add(current)
            pending.extend(adjacency.get(current, []))
        return False

    def _describe_edge(self, edge: GraphEdge) -> str:
        """Render an edge as the short label shown in the report's 'from' column."""
        return (
            f"{edge.m_get_source_id()}{SettingsImportConstants.EDGE_ARROW}{edge.m_get_target_id()}"
        )

    def merge_positions(
        self,
        section: object,
        base_map: dict[str, NodePosition2D],
        known_nodes: dict[str, NodeSettingsModel],
        report: SettingsImportReport,
    ) -> dict[str, NodePosition2D]:
        """Merge canvas coordinates, clamping them into the NodePosition2D bounds."""
        merged = {key: NodePosition2D(pos.get_x(), pos.get_y()) for key, pos in base_map.items()}
        if section is None:
            return merged
        if not isinstance(section, dict):
            report.record(
                ImportReportPaths.LAYOUT,
                ImportAction.REJECTED,
                ReportValueFormatter.describe_shape(section),
                None,
                SettingsImportConstants.MSG_INVALID_LAYOUT_SECTION,
            )
            return merged
        raw_positions = section.get(SettingsJsonKeys.NODE_POSITIONS)
        if raw_positions is None:
            return merged
        if not isinstance(raw_positions, dict):
            report.record(
                ImportReportPaths.POSITIONS,
                ImportAction.REJECTED,
                ReportValueFormatter.describe_shape(raw_positions),
                None,
                SettingsImportConstants.MSG_INVALID_POSITION_MAP,
            )
            return merged
        for raw_key, entry in raw_positions.items():
            nid = NodeIdNormalizer.normalize(str(raw_key))
            dom_key = DefaultSettingsFactory.to_dom_node_id(nid)
            path = self._join(ImportReportPaths.POSITIONS, str(raw_key))
            if nid not in known_nodes:
                report.record(
                    path,
                    ImportAction.REJECTED,
                    ReportValueFormatter.describe_shape(entry),
                    None,
                    SettingsImportConstants.MSG_NODE_UNRECOGNISED,
                )
                continue
            if not isinstance(entry, dict):
                report.record(
                    path,
                    ImportAction.REJECTED,
                    ReportValueFormatter.describe_shape(entry),
                    None,
                    SettingsImportConstants.MSG_INVALID_POSITION_ENTRY,
                )
                continue
            coords = self._clean_position_coords(entry, path, report)
            if coords is None:
                continue
            merged[dom_key] = NodePosition2D(x=coords[0], y=coords[1])
        return merged

    def _clean_position_coords(
        self,
        entry: dict[str, object],
        path: str,
        report: SettingsImportReport,
    ) -> tuple[float, float] | None:
        """Classify both axes before writing so a half-valid entry never moves a card."""
        outcomes: dict[str, tuple[object, ImportClassification]] = {}
        for axis in (SettingsJsonKeys.X, SettingsJsonKeys.Y):
            domain = self._domains.resolve_position_field(axis)
            if domain is None:
                continue
            raw_value = entry.get(axis)
            outcomes[axis] = (raw_value, self.preview_classification(domain, raw_value))
        if len(outcomes) < 2:
            report.record(
                path,
                ImportAction.REJECTED,
                ReportValueFormatter.describe_shape(entry),
                None,
                SettingsImportConstants.MSG_INVALID_POSITION_COORDS,
            )
            return None
        accepted: dict[str, float] = {}
        for axis, (_raw, outcome) in outcomes.items():
            if not outcome.is_accepted():
                continue
            value = NumericClampHelper.parse_float(outcome.get_value())
            if value is None:
                continue
            accepted[axis] = value
        if SettingsJsonKeys.X not in accepted or SettingsJsonKeys.Y not in accepted:
            report.record(
                path,
                ImportAction.REJECTED,
                ReportValueFormatter.describe_shape(entry),
                None,
                SettingsImportConstants.MSG_INVALID_POSITION_COORDS,
            )
            return None
        for axis, (raw_value, outcome) in outcomes.items():
            self._record_classification(outcome, self._join(path, axis), raw_value, report)
        return (accepted[SettingsJsonKeys.X], accepted[SettingsJsonKeys.Y])

    def preview_classification(
        self,
        domain: ImportFieldDomain,
        raw: object,
    ) -> ImportClassification:
        """Decide one value's disposition, including its report wording, without recording it."""
        if raw is None:
            if domain.allows_null():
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
        parsed = domain.parse(raw)
        if parsed is None:
            reason = (
                SettingsImportConstants.MSG_ENUM_REJECTED.format(bounds=domain.describe_bounds())
                if domain.is_enumerated()
                else SettingsImportConstants.MSG_BAD_TYPE.format(
                    expected=domain.describe_expected_type()
                )
            )
            return ImportClassification(False, None, ImportAction.REJECTED, reason)
        if domain.is_numeric() and not domain.is_in_domain(parsed):
            clamped = domain.clamp(parsed)
            return ImportClassification(
                True,
                clamped,
                ImportAction.CLAMPED,
                SettingsImportConstants.MSG_CLAMPED.format(
                    bounds=domain.describe_bounds(),
                    direction=ReportValueFormatter.describe_direction(parsed, clamped),
                ),
            )
        coerced = isinstance(raw, str) and not isinstance(parsed, str)
        return ImportClassification(
            True,
            parsed,
            ImportAction.CLAMPED if coerced else ImportAction.APPLIED,
            SettingsImportConstants.MSG_COERCED if coerced else SettingsImportConstants.MSG_APPLIED,
        )

    def classify(
        self,
        domain: ImportFieldDomain,
        raw: object,
        path: str,
        report: SettingsImportReport,
    ) -> ImportClassification:
        """Decide one field's disposition and record exactly one report entry for it."""
        outcome = self.preview_classification(domain, raw)
        self._record_classification(outcome, path, raw, report)
        return outcome

    def _record_classification(
        self,
        outcome: ImportClassification,
        path: str,
        raw: object,
        report: SettingsImportReport,
    ) -> bool:
        """Write the report entry describing how one raw value was handled."""
        report.record(
            path,
            outcome.get_action(),
            ReportValueFormatter.describe_value(raw),
            ReportValueFormatter.describe_value(outcome.get_value())
            if outcome.is_accepted()
            else None,
            outcome.get_reason(),
        )
        return True

    def _join(self, parent: str, child: str) -> str:
        """Build a dotted report path segment."""
        return f"{parent}{SettingsImportConstants.PATH_SEPARATOR}{child}"

    def _indexed(self, parent: str, index: int) -> str:
        """Build an array report path such as 'graph.edges[3]'."""
        return (
            f"{parent}{SettingsImportConstants.INDEX_OPEN}{index}"
            f"{SettingsImportConstants.INDEX_CLOSE}"
        )


class SettingsImportService:
    """Orchestrates tolerant load, live application, then persistence for one import request."""

    def __init__(self, loader: TolerantSettingsLoader | None = None) -> None:
        self._loader: TolerantSettingsLoader = (
            loader if loader is not None else TolerantSettingsLoader()
        )

    def get_loader(self) -> TolerantSettingsLoader:
        """Return the injected tolerant loader."""
        return self._loader

    def import_payload(
        self,
        payload: dict[str, object],
        current_doc: UserSettingsDocument,
        persist_and_apply: Callable[[UserSettingsDocument], ServiceResult[dict[str, object]]],
    ) -> ServiceResult[dict[str, object]]:
        """Merge a file onto the current document, then apply live and persist via the callback.

        ``persist_and_apply`` is supplied by the caller (DIP: this service never touches the
        repository, the graph, or the DSP worker itself) and owns the apply-then-persist ordering
        that KD-004 finding 6 requires: the live runtime accepts first, disk second.
        """
        report = SettingsImportReport()
        load_res = self._loader.load(payload, current_doc, report)
        merged = load_res.m_get_data()
        if load_res.m_is_err() or merged is None:
            return ServiceResult.s_Err(
                load_res.m_get_message(),
                code=load_res.m_get_code(),
                data=self._build_data(report, {}, apply_res=None),
            )
        if report.is_empty():
            report.add_note(SettingsImportConstants.MSG_IMPORT_EMPTY)

        apply_res = persist_and_apply(merged)
        applied = apply_res.m_get_data()
        callback_data = applied if isinstance(applied, dict) else {}
        if apply_res.m_is_err():
            persisted = bool(callback_data.get(SettingsImportConstants.PERSISTED, False))
            headline = (
                SettingsImportConstants.MSG_PERSIST_FAILED
                if persisted
                else SettingsImportConstants.MSG_LIVE_REJECTED
            )
            report.record(
                SettingsImportConstants.PATH_PERSIST
                if persisted
                else SettingsImportConstants.PATH_LIVE,
                ImportAction.REJECTED,
                None,
                None,
                headline if persisted else apply_res.m_get_message(),
            )
            return ServiceResult.s_Err(
                headline,
                code=apply_res.m_get_code(),
                data=self._build_data(report, callback_data, apply_res),
            )
        return ServiceResult.s_Ok(
            self._build_data(report, callback_data, apply_res),
            SettingsImportConstants.MSG_IMPORT_OK,
        )

    def _build_data(
        self,
        report: SettingsImportReport,
        callback_data: dict[str, object],
        apply_res: ServiceResult[dict[str, object]] | None,
    ) -> dict[str, object]:
        """Assemble the response payload: report first, then whatever the caller returned."""
        succeeded = apply_res is not None and apply_res.m_is_ok()
        data: dict[str, object] = {
            SettingsImportConstants.REPORT: report.to_dict(),
            SettingsImportConstants.LIVE_APPLIED: bool(
                callback_data.get(SettingsImportConstants.LIVE_APPLIED, succeeded)
            ),
            SettingsImportConstants.PERSISTED: bool(
                callback_data.get(SettingsImportConstants.PERSISTED, False)
            ),
        }
        data.update(callback_data)
        data[SettingsImportConstants.REPORT] = report.to_dict()
        return data


__all__ = [
    "SettingsImportConstants",
    "ImportReportPaths",
    "ImportClassification",
    "TolerantSettingsLoader",
    "SettingsImportService",
]
