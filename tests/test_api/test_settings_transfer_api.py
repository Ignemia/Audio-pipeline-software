"""API integration for Task 21-001A: GET /api/settings/export and POST /api/settings/import.

Plan: docs/plans/settings_export_import_plan.html (Views S21A-EXP-QA, S21A-IMP-QA). These cases run
against the live in-process HTTP harness in the implemented-only environment, so they cover the
whole contract: router guards, the tolerant merge, the report payload, apply-then-persist ordering,
and the fact that an export is importable without change.
"""

import json
from pathlib import Path

from src.api.controllers import ApiResponseKeys
from src.api.routes import ApiRouteConstants, ApiRouter
from src.config.export_service import SettingsExportConstants, SettingsExportSections
from src.config.import_report import ImportAction, ImportReportJsonKeys, SettingsImportReport
from src.config.import_service import SettingsImportConstants
from src.config.schema import SettingsJsonKeys, SettingsSchemaConstants
from src.dsp_core import NodeIds
from src.dsp_nodes.gate import GateConstants
from tests.test_api.test_m11_gate_api import M11GateApiHarness
from tests.test_api.test_settings_hydration_failure_api import RecordingFailingExecutor


class TransferApiConstants:
    """HTTP codes, probe values, and payload literals for the transfer tests."""

    HTTP_OK: int = 200
    HTTP_BAD_REQUEST: int = 400
    HTTP_NOT_FOUND: int = 404
    HTTP_METHOD_NOT_ALLOWED: int = 405
    HTTP_SERVER_ERROR: int = 500
    FUTURE_SCHEMA_VERSION: int = SettingsSchemaConstants.CURRENT_SCHEMA_VERSION + 1
    TUNED_GATE_THRESH: float = -40.0
    OFF_RANGE_GATE_THRESH: float = -121.5
    OVERSIZE_FILLER_CHARS: int = 1_100_000
    UNKNOWN_NODE_ID: str = "phones"
    GHOST_NODE_ID: str = "ghost"
    LOCKED_NODE_ID: str = NodeIds.DENOISE
    OFF_DOMAIN_BUFFER_SIZE: int = 96
    FILENAME_PREFIX: str = "resonantaudio-settings-v4-"
    GATE_PARAM_KEY: str = "thresh"
    UNKNOWN_PARAM: str = "bass"
    SETTINGS_FILENAME: str = "settings.json"


class TransferApiProbe:
    """Shared helpers for inspecting export documents, report entries, and persisted state."""

    @staticmethod
    def without_timestamp(document: dict[str, object]) -> dict[str, object]:
        """Copy an export document without its export-time stamp for identity comparison."""
        clone = json.loads(json.dumps(document))
        clone.pop(SettingsExportConstants.EXPORTED_AT_ISO, None)
        return clone

    @staticmethod
    def entry_paths(report: dict[str, object], action: ImportAction) -> list[str]:
        """Return the reported paths carrying one disposition."""
        entries = report.get(ImportReportJsonKeys.ENTRIES)
        assert isinstance(entries, list)
        return [
            str(entry[ImportReportJsonKeys.PATH])
            for entry in entries
            if entry[ImportReportJsonKeys.ACTION] == action.value
        ]

    @staticmethod
    def count(report: dict[str, object], action: ImportAction) -> int:
        """Return one summary count."""
        summary = report.get(ImportReportJsonKeys.SUMMARY)
        assert isinstance(summary, dict)
        return int(summary[action.value])

    @staticmethod
    def disk_settings(harness: M11GateApiHarness) -> str | None:
        """Return the persisted settings.json text, or None when nothing was written yet."""
        path = harness.repo.get_settings_path()
        return path.read_text(encoding="utf-8") if path.exists() else None

    @staticmethod
    def assert_disk_unchanged(harness: M11GateApiHarness, before: str | None) -> None:
        """Assert the persisted file still holds exactly the previous text (or is absent)."""
        assert TransferApiProbe.disk_settings(harness) == before

    @staticmethod
    def route_templates(router: ApiRouter) -> list[str]:
        """Return the templates a router registered (guard for the route-count assertion)."""
        return [route.get_template() for route in router._routes]


class TestSettingsTransferApi:
    """Export and import endpoints, their guards, and the tolerant merge over HTTP."""

    def test_export_route_returns_the_stamped_audio_document(self, tmp_path: Path) -> None:
        harness = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            code, body = harness.request_json("GET", ApiRouteConstants.ROUTE_SETTINGS_EXPORT)
            assert code == TransferApiConstants.HTTP_OK
            assert body["success"] is True
            assert body["message"] == SettingsExportConstants.MSG_EXPORT_OK
            data = body["data"]
            assert set(data.keys()) == {
                ApiResponseKeys.DOCUMENT,
                ApiResponseKeys.FILENAME,
                ApiResponseKeys.DOWNLOAD_HEADERS,
                ApiResponseKeys.SECTIONS,
                ApiResponseKeys.SCHEMA_VERSION,
            }
            document = data[ApiResponseKeys.DOCUMENT]
            assert document[SettingsJsonKeys.SCHEMA_VERSION] == (
                SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            )
            assert data[ApiResponseKeys.SCHEMA_VERSION] == (
                SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            )
            assert data[ApiResponseKeys.SECTIONS] == SettingsExportSections.get_names(
                SettingsExportConstants.ALL_SECTIONS
            )
            filename = data[ApiResponseKeys.FILENAME]
            assert filename.startswith(TransferApiConstants.FILENAME_PREFIX)
            assert data[ApiResponseKeys.DOWNLOAD_HEADERS] == {
                SettingsExportConstants.HEADER_CONTENT_DISPOSITION: (
                    SettingsExportConstants.CONTENT_DISPOSITION_TEMPLATE.format(
                        filename=filename
                    )
                )
            }
        finally:
            harness.shutdown()

    def test_export_is_audio_only_and_never_mutates_the_store(self, tmp_path: Path) -> None:
        harness = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            status_before = harness.state_store.get_sync_status()
            code, settings_before = harness.request_json(
                "GET", ApiRouteConstants.ROUTE_SETTINGS
            )
            assert code == TransferApiConstants.HTTP_OK
            code, body = harness.request_json("GET", ApiRouteConstants.ROUTE_SETTINGS_EXPORT)
            assert code == TransferApiConstants.HTTP_OK
            document = body["data"][ApiResponseKeys.DOCUMENT]
            assert SettingsJsonKeys.UI not in document
            assert SettingsJsonKeys.SAVED_AT_ISO not in document
            assert SettingsExportConstants.EXPORTED_AT_ISO in document
            assert SettingsJsonKeys.AUDITION not in document[SettingsJsonKeys.GRAPH]
            assert document[SettingsJsonKeys.NODES] == settings_before["data"][
                ApiResponseKeys.SETTINGS
            ][SettingsJsonKeys.NODES]
            code, settings_after = harness.request_json(
                "GET", ApiRouteConstants.ROUTE_SETTINGS
            )
            assert settings_after == settings_before
            status_after = harness.state_store.get_sync_status()
            assert status_after.get_revision() == status_before.get_revision()
            assert status_after.get_save_count() == status_before.get_save_count()
        finally:
            harness.shutdown()

    def test_both_new_routes_are_registered_once(self, tmp_path: Path) -> None:
        harness = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            templates = TransferApiProbe.route_templates(harness.router)
            assert templates.count(ApiRouteConstants.ROUTE_SETTINGS_EXPORT) == 1
            assert templates.count(ApiRouteConstants.ROUTE_SETTINGS_IMPORT) == 1
            assert harness.router.get_route_count() == len(templates)
        finally:
            harness.shutdown()

    def test_verb_and_path_guards_hold(self, tmp_path: Path) -> None:
        harness = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert (
                harness.request_json("POST", ApiRouteConstants.ROUTE_SETTINGS_EXPORT, {})[0]
                == TransferApiConstants.HTTP_METHOD_NOT_ALLOWED
            )
            assert (
                harness.request_json("PUT", ApiRouteConstants.ROUTE_SETTINGS_IMPORT, {})[0]
                == TransferApiConstants.HTTP_METHOD_NOT_ALLOWED
            )
            assert (
                harness.request_json(
                    "GET", f"{ApiRouteConstants.ROUTE_SETTINGS_EXPORT}/extra"
                )[0]
                == TransferApiConstants.HTTP_NOT_FOUND
            )
        finally:
            harness.shutdown()

    def test_export_then_import_roundtrip_is_clean(self, tmp_path: Path) -> None:
        harness = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            document = harness.request_json(
                "GET", ApiRouteConstants.ROUTE_SETTINGS_EXPORT
            )[1]["data"][ApiResponseKeys.DOCUMENT]
            code, body = harness.request_json(
                "POST", ApiRouteConstants.ROUTE_SETTINGS_IMPORT, document
            )
            assert code == TransferApiConstants.HTTP_OK
            assert body["success"] is True
            assert body["message"] == SettingsImportConstants.MSG_IMPORT_OK
            data = body["data"]
            report = data[ApiResponseKeys.REPORT]
            assert TransferApiProbe.count(report, ImportAction.CLAMPED) == 0
            assert TransferApiProbe.count(report, ImportAction.REJECTED) == 0
            assert TransferApiProbe.count(report, ImportAction.APPLIED) > 0
            assert data[ApiResponseKeys.LIVE_APPLIED] is True
            assert data[ApiResponseKeys.PERSISTED] is True
            assert ApiResponseKeys.SETTINGS in data
            assert ApiResponseKeys.SETTINGS_STATUS in data
            assert ApiResponseKeys.HYDRATION in data
            re_exported = harness.request_json(
                "GET", ApiRouteConstants.ROUTE_SETTINGS_EXPORT
            )[1]["data"][ApiResponseKeys.DOCUMENT]
            assert TransferApiProbe.without_timestamp(re_exported) == (
                TransferApiProbe.without_timestamp(document)
            )
        finally:
            harness.shutdown()

    def test_gate_only_file_keeps_every_other_node_at_its_current_value(
        self, tmp_path: Path
    ) -> None:
        harness = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            current = harness.request_json("GET", ApiRouteConstants.ROUTE_SETTINGS)[1]["data"][
                ApiResponseKeys.SETTINGS
            ]
            payload: dict[str, object] = {
                SettingsJsonKeys.NODES: {
                    NodeIds.GATE: {
                        SettingsJsonKeys.PARAMS: {
                            TransferApiConstants.GATE_PARAM_KEY: (
                                TransferApiConstants.TUNED_GATE_THRESH
                            )
                        }
                    }
                }
            }
            code, body = harness.request_json(
                "POST", ApiRouteConstants.ROUTE_SETTINGS_IMPORT, payload
            )
            assert code == TransferApiConstants.HTTP_OK
            merged = body["data"][ApiResponseKeys.SETTINGS]
            current_nodes = current[SettingsJsonKeys.NODES]
            merged_nodes = merged[SettingsJsonKeys.NODES]
            assert merged_nodes[NodeIds.GATE][SettingsJsonKeys.PARAMS][
                TransferApiConstants.GATE_PARAM_KEY
            ] == TransferApiConstants.TUNED_GATE_THRESH
            for node_id in (NodeIds.INPUT, NodeIds.AEC, NodeIds.COMP, NodeIds.LIMITER):
                assert merged_nodes[node_id] == current_nodes[node_id]
            assert merged[SettingsJsonKeys.GRAPH] == current[SettingsJsonKeys.GRAPH]
            assert merged[SettingsJsonKeys.UI] == current[SettingsJsonKeys.UI]
            report = body["data"][ApiResponseKeys.REPORT]
            assert TransferApiProbe.count(report, ImportAction.APPLIED) == 1
            live_gate = harness.graph.m_get_node(NodeIds.GATE).m_get_data()
            assert live_gate is not None
            assert live_gate.m_get_parameter(TransferApiConstants.GATE_PARAM_KEY).m_get_data() == (
                TransferApiConstants.TUNED_GATE_THRESH
            )
        finally:
            harness.shutdown()

    def test_stripped_file_keeps_missing_sections_and_nodes(self, tmp_path: Path) -> None:
        harness = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            document = harness.request_json(
                "GET", ApiRouteConstants.ROUTE_SETTINGS_EXPORT
            )[1]["data"][ApiResponseKeys.DOCUMENT]
            current = harness.request_json("GET", ApiRouteConstants.ROUTE_SETTINGS)[1]["data"][
                ApiResponseKeys.SETTINGS
            ]
            stripped_nodes = dict(document[SettingsJsonKeys.NODES])
            stripped_nodes.pop(NodeIds.LIMITER, None)
            stripped_global = dict(document[SettingsJsonKeys.GLOBAL])
            stripped_global.pop(SettingsJsonKeys.BUFFER_SIZE, None)
            payload = dict(document)
            payload[SettingsJsonKeys.NODES] = stripped_nodes
            payload[SettingsJsonKeys.GLOBAL] = stripped_global
            code, body = harness.request_json(
                "POST", ApiRouteConstants.ROUTE_SETTINGS_IMPORT, payload
            )
            assert code == TransferApiConstants.HTTP_OK
            merged = body["data"][ApiResponseKeys.SETTINGS]
            assert merged[SettingsJsonKeys.NODES][NodeIds.LIMITER] == current[
                SettingsJsonKeys.NODES
            ][NodeIds.LIMITER]
            assert merged[SettingsJsonKeys.GLOBAL][SettingsJsonKeys.BUFFER_SIZE] == current[
                SettingsJsonKeys.GLOBAL
            ][SettingsJsonKeys.BUFFER_SIZE]
            assert body["data"][ApiResponseKeys.REPORT][ImportReportJsonKeys.SUMMARY][
                ImportAction.REJECTED.value
            ] == 0
        finally:
            harness.shutdown()

    def test_out_of_range_value_is_clamped_before_reaching_the_live_node(
        self, tmp_path: Path
    ) -> None:
        harness = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            payload: dict[str, object] = {
                SettingsJsonKeys.NODES: {
                    NodeIds.GATE: {
                        SettingsJsonKeys.PARAMS: {
                            TransferApiConstants.GATE_PARAM_KEY: (
                                TransferApiConstants.OFF_RANGE_GATE_THRESH
                            )
                        }
                    }
                }
            }
            body = harness.request_json(
                "POST", ApiRouteConstants.ROUTE_SETTINGS_IMPORT, payload
            )[1]
            report = body["data"][ApiResponseKeys.REPORT]
            assert TransferApiProbe.count(report, ImportAction.CLAMPED) == 1
            clamped = [
                entry
                for entry in report[ImportReportJsonKeys.ENTRIES]
                if entry[ImportReportJsonKeys.ACTION] == ImportAction.CLAMPED.value
            ][0]
            assert clamped[ImportReportJsonKeys.FROM] == (
                TransferApiConstants.OFF_RANGE_GATE_THRESH
            )
            assert clamped[ImportReportJsonKeys.TO] == GateConstants.MIN_THRESH_DB
            merged_thresh = body["data"][ApiResponseKeys.SETTINGS][SettingsJsonKeys.NODES][
                NodeIds.GATE
            ][SettingsJsonKeys.PARAMS][TransferApiConstants.GATE_PARAM_KEY]
            assert merged_thresh == GateConstants.MIN_THRESH_DB
            live_gate = harness.graph.m_get_node(NodeIds.GATE).m_get_data()
            assert live_gate is not None
            assert live_gate.m_get_parameter(TransferApiConstants.GATE_PARAM_KEY).m_get_data() == (
                GateConstants.MIN_THRESH_DB
            )
        finally:
            harness.shutdown()

    def test_report_payload_shape_is_complete_and_json_safe(self, tmp_path: Path) -> None:
        harness = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            payload: dict[str, object] = {
                SettingsJsonKeys.GLOBAL: {
                    SettingsJsonKeys.BUFFER_SIZE: TransferApiConstants.OFF_DOMAIN_BUFFER_SIZE,
                    "unknown_flag": 1,
                },
                SettingsJsonKeys.NODES: {
                    NodeIds.GATE: {
                        SettingsJsonKeys.PARAMS: {
                            TransferApiConstants.GATE_PARAM_KEY: (
                                TransferApiConstants.OFF_RANGE_GATE_THRESH
                            ),
                            TransferApiConstants.UNKNOWN_PARAM: 1,
                        }
                    },
                    TransferApiConstants.UNKNOWN_NODE_ID: {
                        SettingsJsonKeys.PARAMS: {"thresh": TransferApiConstants.TUNED_GATE_THRESH}
                    },
                },
                SettingsJsonKeys.UI: {"window_width": 999},
                SettingsJsonKeys.GRAPH: {
                    SettingsJsonKeys.AUDITION: {
                        SettingsJsonKeys.MODE: "solo",
                        SettingsJsonKeys.SELECTED_NODE_IDS: [NodeIds.GATE],
                    },
                    SettingsJsonKeys.EDGES: [
                        {"source_id": "input", "target_id": TransferApiConstants.GHOST_NODE_ID},
                        {"source_id": "input", "target_id": NodeIds.GATE},
                    ],
                },
            }
            code, body = harness.request_json(
                "POST", ApiRouteConstants.ROUTE_SETTINGS_IMPORT, payload
            )
            assert code == TransferApiConstants.HTTP_OK
            report = body["data"][ApiResponseKeys.REPORT]
            assert set(report.keys()) == {
                ImportReportJsonKeys.SUMMARY,
                ImportReportJsonKeys.NOTES,
                ImportReportJsonKeys.ENTRIES,
            }
            action_values = {action.value for action in ImportAction}
            assert set(report[ImportReportJsonKeys.SUMMARY].keys()) == action_values
            entries = report[ImportReportJsonKeys.ENTRIES]
            for entry in entries:
                assert set(entry.keys()) == {
                    ImportReportJsonKeys.PATH,
                    ImportReportJsonKeys.ACTION,
                    ImportReportJsonKeys.FROM,
                    ImportReportJsonKeys.TO,
                    ImportReportJsonKeys.REASON,
                }
                assert entry[ImportReportJsonKeys.ACTION] in action_values
            summary = report[ImportReportJsonKeys.SUMMARY]
            assert sum(summary.values()) == len(entries)
            assert json.loads(json.dumps(body)) == body
            rejected = TransferApiProbe.entry_paths(report, ImportAction.REJECTED)
            assert f"{SettingsImportConstants.PATH_NODES}.phones" in rejected
            buffer_path = (
                f"{SettingsImportConstants.PATH_GLOBAL}.{SettingsJsonKeys.BUFFER_SIZE}"
            )
            assert buffer_path in rejected
            assert (
                f"{SettingsImportConstants.PATH_NODES}.{NodeIds.GATE}"
                f".{SettingsJsonKeys.PARAMS}.{TransferApiConstants.UNKNOWN_PARAM}"
            ) in rejected
            skipped = TransferApiProbe.entry_paths(report, ImportAction.SKIPPED)
            assert SettingsImportConstants.PATH_UI in skipped
            assert (
                f"{SettingsImportConstants.PATH_GRAPH}.{SettingsJsonKeys.AUDITION}" in skipped
            )
        finally:
            harness.shutdown()

    def test_wire_guards_reject_oversized_malformed_and_non_object_roots(
        self, tmp_path: Path
    ) -> None:
        harness = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            oversized = json.dumps(
                {
                    SettingsJsonKeys.NODES: {
                        NodeIds.GATE: {
                            SettingsJsonKeys.PARAMS: {
                                "note": "x" * TransferApiConstants.OVERSIZE_FILLER_CHARS
                            }
                        }
                    }
                }
            )
            code, body = harness.request_json(
                "POST", ApiRouteConstants.ROUTE_SETTINGS_IMPORT, oversized
            )
            assert code == TransferApiConstants.HTTP_BAD_REQUEST
            assert body["message"] == ApiRouteConstants.MSG_PAYLOAD_TOO_LARGE
            assert (
                harness.request_json(
                    "POST", ApiRouteConstants.ROUTE_SETTINGS_IMPORT, "[1, 2, 3]"
                )[0]
                == TransferApiConstants.HTTP_BAD_REQUEST
            )
            malformed = harness.request_json(
                "POST", ApiRouteConstants.ROUTE_SETTINGS_IMPORT, "{not json"
            )
            assert malformed[0] == TransferApiConstants.HTTP_BAD_REQUEST
            assert (
                harness.request_json(
                    "POST",
                    ApiRouteConstants.ROUTE_SETTINGS_IMPORT,
                    json.dumps(
                        {
                            SettingsJsonKeys.NODES: {
                                NodeIds.GATE: {
                                    SettingsJsonKeys.PARAMS: {
                                        TransferApiConstants.GATE_PARAM_KEY: float("nan")
                                    }
                                }
                            }
                        }
                    ),
                )[0]
                == TransferApiConstants.HTTP_BAD_REQUEST
            )
            assert (
                harness.request_json("GET", ApiRouteConstants.ROUTE_SETTINGS)[0]
                == TransferApiConstants.HTTP_OK
            )
        finally:
            harness.shutdown()

    def test_future_schema_version_is_refused_without_touching_anything(
        self, tmp_path: Path
    ) -> None:
        harness = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            before_doc = harness.request_json("GET", ApiRouteConstants.ROUTE_SETTINGS)[1]
            before_status = harness.state_store.get_sync_status()
            before_disk = TransferApiProbe.disk_settings(harness)
            payload: dict[str, object] = {
                SettingsJsonKeys.SCHEMA_VERSION: TransferApiConstants.FUTURE_SCHEMA_VERSION,
                SettingsJsonKeys.NODES: {
                    NodeIds.GATE: {
                        SettingsJsonKeys.PARAMS: {
                            TransferApiConstants.GATE_PARAM_KEY: (
                                TransferApiConstants.TUNED_GATE_THRESH
                            )
                        }
                    }
                },
            }
            code, body = harness.request_json(
                "POST", ApiRouteConstants.ROUTE_SETTINGS_IMPORT, payload
            )
            assert code == TransferApiConstants.HTTP_BAD_REQUEST
            assert body["success"] is False
            assert body["message"] == SettingsImportConstants.MSG_VERSION_FUTURE
            assert ApiRouteConstants.NOT_FOUND_TOKEN not in body["message"].lower()
            report = body["data"][ApiResponseKeys.REPORT]
            assert TransferApiProbe.count(report, ImportAction.REJECTED) == 1
            assert body["data"][ApiResponseKeys.LIVE_APPLIED] is False
            assert body["data"][ApiResponseKeys.PERSISTED] is False
            after_status = harness.state_store.get_sync_status()
            assert after_status.get_revision() == before_status.get_revision()
            assert after_status.get_save_count() == before_status.get_save_count()
            TransferApiProbe.assert_disk_unchanged(harness, before_disk)
            assert harness.request_json("GET", ApiRouteConstants.ROUTE_SETTINGS)[1] == before_doc
        finally:
            harness.shutdown()

    def test_live_rejection_persists_nothing_and_keeps_the_report(self, tmp_path: Path) -> None:
        harness = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            before_doc = harness.request_json("GET", ApiRouteConstants.ROUTE_SETTINGS)[1]
            before_status = harness.state_store.get_sync_status()
            before_disk = TransferApiProbe.disk_settings(harness)
            harness.hydrator._executor = RecordingFailingExecutor()
            code, body = harness.request_json(
                "POST",
                ApiRouteConstants.ROUTE_SETTINGS_IMPORT,
                {
                    SettingsJsonKeys.NODES: {
                        NodeIds.GATE: {
                            SettingsJsonKeys.PARAMS: {
                                TransferApiConstants.GATE_PARAM_KEY: (
                                    TransferApiConstants.TUNED_GATE_THRESH
                                )
                            }
                        }
                    }
                },
            )
            assert code == TransferApiConstants.HTTP_SERVER_ERROR
            assert body["success"] is False
            assert body["message"] == SettingsImportConstants.MSG_LIVE_REJECTED
            assert body["data"][ApiResponseKeys.LIVE_APPLIED] is False
            assert body["data"][ApiResponseKeys.PERSISTED] is False
            report = body["data"][ApiResponseKeys.REPORT]
            assert TransferApiProbe.count(report, ImportAction.APPLIED) == 1
            assert SettingsImportConstants.PATH_LIVE in TransferApiProbe.entry_paths(
                report, ImportAction.REJECTED
            )
            after_status = harness.state_store.get_sync_status()
            assert after_status.get_revision() == before_status.get_revision()
            assert after_status.get_save_count() == before_status.get_save_count()
            TransferApiProbe.assert_disk_unchanged(harness, before_disk)
            assert harness.request_json("GET", ApiRouteConstants.ROUTE_SETTINGS)[1] == before_doc
        finally:
            harness.shutdown()

    def test_locked_node_edges_are_dropped_but_the_rest_imports(self, tmp_path: Path) -> None:
        harness = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            document = harness.request_json(
                "GET", ApiRouteConstants.ROUTE_SETTINGS_EXPORT
            )[1]["data"][ApiResponseKeys.DOCUMENT]
            graph_section = dict(document[SettingsJsonKeys.GRAPH])
            edges = list(graph_section[SettingsJsonKeys.EDGES])
            active = list(graph_section[SettingsJsonKeys.ACTIVE_NODES])
            # The user's hand-edit: splice the still-unimplemented denoise node into the chain.
            edges.append(
                {"source_id": NodeIds.GATE, "target_id": TransferApiConstants.LOCKED_NODE_ID}
            )
            edges.append(
                {"source_id": TransferApiConstants.LOCKED_NODE_ID, "target_id": NodeIds.COMP}
            )
            active.append(TransferApiConstants.LOCKED_NODE_ID)
            graph_section[SettingsJsonKeys.EDGES] = edges
            graph_section[SettingsJsonKeys.ACTIVE_NODES] = active
            payload = dict(document)
            payload[SettingsJsonKeys.GRAPH] = graph_section
            code, body = harness.request_json(
                "POST", ApiRouteConstants.ROUTE_SETTINGS_IMPORT, payload
            )
            assert code == TransferApiConstants.HTTP_OK
            report = body["data"][ApiResponseKeys.REPORT]
            rejected_entries = [
                entry
                for entry in report[ImportReportJsonKeys.ENTRIES]
                if entry[ImportReportJsonKeys.ACTION] == ImportAction.REJECTED.value
            ]
            assert rejected_entries
            assert all(
                TransferApiConstants.LOCKED_NODE_ID in json.dumps(entry)
                for entry in rejected_entries
            )
            assert body["data"][ApiResponseKeys.PERSISTED] is True
            merged_edges = body["data"][ApiResponseKeys.SETTINGS][SettingsJsonKeys.GRAPH][
                SettingsJsonKeys.EDGES
            ]
            assert all(
                TransferApiConstants.LOCKED_NODE_ID not in json.dumps(edge)
                for edge in merged_edges
            )
            graph = harness.request_json("GET", ApiRouteConstants.ROUTE_GRAPH)[1]["data"]
            assert graph["ordered_ids"][0] == "input"
            assert graph["ordered_ids"][-1] == "output"
            assert TransferApiConstants.LOCKED_NODE_ID not in graph["ordered_ids"]
        finally:
            harness.shutdown()

    def test_import_report_helper_contract(self) -> None:
        report = SettingsImportReport()
        report.record("nodes.gate.params.thresh", ImportAction.APPLIED, 1, 1, "x")
        payload = report.to_dict()
        assert TransferApiProbe.count(payload, ImportAction.APPLIED) == 1
        assert TransferApiProbe.entry_paths(payload, ImportAction.APPLIED) == [
            "nodes.gate.params.thresh"
        ]
