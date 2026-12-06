"""HTTP guards, report validation, clamping, and failure rollback tests for settings import."""

import json
from pathlib import Path

from src.api import ApiResponseKeys, ApiRouteConstants
from src.config import (
    ImportAction,
    ImportReportJsonKeys,
    SettingsImportConstants,
    SettingsImportReport,
    SettingsJsonKeys,
)
from src.dsp_core import NodeIds
from src.dsp_nodes.gate import GateConstants
from tests.support.m11_gate_api_harness import M11GateApiHarness
from tests.support.recording_failing_executor import RecordingFailingExecutor
from tests.support.transfer_api_constants import TransferApiConstants
from tests.support.transfer_api_probe import TransferApiProbe


class TestSettingsTransferGuardsApi:
    """Clamping, report serialization, wire guards, refusal, & live rejection tests."""

    def test_out_of_range_value_is_clamped_before_reaching_the_live_node(
        self, tmp_path: Path
    ) -> None:
        """Verify out-of-range parameters clamp cleanly before reaching live DSP node."""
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
            body = harness.m_request_json(
                "POST", ApiRouteConstants.ROUTE_SETTINGS_IMPORT, payload
            )[1]
            report = body["data"][ApiResponseKeys.REPORT]
            assert TransferApiProbe.s_Count(report, ImportAction.CLAMPED) == 1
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
            live_gate = harness.m_graph.m_get_node(NodeIds.GATE).m_get_data()
            assert live_gate is not None
            assert (
                live_gate.m_get_parameter(TransferApiConstants.GATE_PARAM_KEY).m_get_data()
                == GateConstants.MIN_THRESH_DB
            )
        except Exception:
            raise
        finally:
            harness.m_shutdown()

    def test_report_payload_shape_is_complete_and_json_safe(self, tmp_path: Path) -> None:
        """Verify POST /api/settings/import report summary, notes, and entries match contract."""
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
                        SettingsJsonKeys.PARAMS: {
                            "thresh": TransferApiConstants.TUNED_GATE_THRESH
                        }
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
            code, body = harness.m_request_json(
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
            rejected = TransferApiProbe.s_EntryPaths(report, ImportAction.REJECTED)
            assert f"{SettingsImportConstants.PATH_NODES}.phones" in rejected
            buffer_path = (
                f"{SettingsImportConstants.PATH_GLOBAL}.{SettingsJsonKeys.BUFFER_SIZE}"
            )
            assert buffer_path in rejected
            assert (
                f"{SettingsImportConstants.PATH_NODES}.{NodeIds.GATE}"
                f".{SettingsJsonKeys.PARAMS}.{TransferApiConstants.UNKNOWN_PARAM}"
            ) in rejected
            skipped = TransferApiProbe.s_EntryPaths(report, ImportAction.SKIPPED)
            assert SettingsImportConstants.PATH_UI in skipped
            assert (
                f"{SettingsImportConstants.PATH_GRAPH}.{SettingsJsonKeys.AUDITION}" in skipped
            )
        except Exception:
            raise
        finally:
            harness.m_shutdown()

    def test_wire_guards_reject_oversized_malformed_and_non_object_roots(
        self, tmp_path: Path
    ) -> None:
        """Verify HTTP import rejects >1MB payloads, malformed JSON, NaNs, and arrays."""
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
            code, body = harness.m_request_json(
                "POST", ApiRouteConstants.ROUTE_SETTINGS_IMPORT, oversized
            )
            assert code == TransferApiConstants.HTTP_BAD_REQUEST
            assert body["message"] == ApiRouteConstants.MSG_PAYLOAD_TOO_LARGE
            assert (
                harness.m_request_json(
                    "POST", ApiRouteConstants.ROUTE_SETTINGS_IMPORT, "[1, 2, 3]"
                )[0]
                == TransferApiConstants.HTTP_BAD_REQUEST
            )
            malformed = harness.m_request_json(
                "POST", ApiRouteConstants.ROUTE_SETTINGS_IMPORT, "{not json"
            )
            assert malformed[0] == TransferApiConstants.HTTP_BAD_REQUEST
            assert (
                harness.m_request_json(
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
                harness.m_request_json("GET", ApiRouteConstants.ROUTE_SETTINGS)[0]
                == TransferApiConstants.HTTP_OK
            )
        except Exception:
            raise
        finally:
            harness.m_shutdown()

    def test_future_schema_version_is_refused_without_touching_anything(
        self, tmp_path: Path
    ) -> None:
        """Verify future schema_version returns 400 with zero store/disk mutation."""
        harness = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            before_doc = harness.m_request_json("GET", ApiRouteConstants.ROUTE_SETTINGS)[1]
            before_status = harness.m_state_store.m_get_sync_status()
            before_disk = TransferApiProbe.s_DiskSettings(harness)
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
            code, body = harness.m_request_json(
                "POST", ApiRouteConstants.ROUTE_SETTINGS_IMPORT, payload
            )
            assert code == TransferApiConstants.HTTP_BAD_REQUEST
            assert body["success"] is False
            assert body["message"] == SettingsImportConstants.MSG_VERSION_FUTURE
            assert ApiRouteConstants.NOT_FOUND_TOKEN not in body["message"].lower()
            report = body["data"][ApiResponseKeys.REPORT]
            assert TransferApiProbe.s_Count(report, ImportAction.REJECTED) == 1
            assert body["data"][ApiResponseKeys.LIVE_APPLIED] is False
            assert body["data"][ApiResponseKeys.PERSISTED] is False
            after_status = harness.m_state_store.m_get_sync_status()
            assert after_status.m_get_revision() == before_status.m_get_revision()
            assert after_status.m_get_save_count() == before_status.m_get_save_count()
            assert TransferApiProbe.s_AssertDiskUnchanged(harness, before_disk)
            assert (
                harness.m_request_json("GET", ApiRouteConstants.ROUTE_SETTINGS)[1]
                == before_doc
            )
        except Exception:
            raise
        finally:
            harness.m_shutdown()

    def test_live_rejection_persists_nothing_and_keeps_the_report(
        self, tmp_path: Path
    ) -> None:
        """Verify failed live apply returns 500 without persisting partial import changes."""
        harness = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            before_doc = harness.m_request_json("GET", ApiRouteConstants.ROUTE_SETTINGS)[1]
            before_status = harness.m_state_store.m_get_sync_status()
            before_disk = TransferApiProbe.s_DiskSettings(harness)
            harness.m_hydrator.m_executor = RecordingFailingExecutor()
            code, body = harness.m_request_json(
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
            assert TransferApiProbe.s_Count(report, ImportAction.APPLIED) == 1
            assert SettingsImportConstants.PATH_LIVE in TransferApiProbe.s_EntryPaths(
                report, ImportAction.REJECTED
            )
            after_status = harness.m_state_store.m_get_sync_status()
            assert after_status.m_get_revision() == before_status.m_get_revision()
            assert after_status.m_get_save_count() == before_status.m_get_save_count()
            assert TransferApiProbe.s_AssertDiskUnchanged(harness, before_disk)
            assert (
                harness.m_request_json("GET", ApiRouteConstants.ROUTE_SETTINGS)[1]
                == before_doc
            )
        except Exception:
            raise
        finally:
            harness.m_shutdown()

    def test_locked_node_edges_are_dropped_but_the_rest_imports(self, tmp_path: Path) -> None:
        """Verify locked stub node edges drop cleanly while rest of imported config applies."""
        harness = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            document = harness.m_request_json(
                "GET", ApiRouteConstants.ROUTE_SETTINGS_EXPORT
            )[1]["data"][ApiResponseKeys.DOCUMENT]
            graph_section = dict(document[SettingsJsonKeys.GRAPH])
            edges = list(graph_section[SettingsJsonKeys.EDGES])
            active = list(graph_section[SettingsJsonKeys.ACTIVE_NODES])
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
            code, body = harness.m_request_json(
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
            graph = harness.m_request_json("GET", ApiRouteConstants.ROUTE_GRAPH)[1]["data"]
            assert graph["ordered_ids"][0] == "input"
            assert graph["ordered_ids"][-1] == "output"
            assert TransferApiConstants.LOCKED_NODE_ID not in graph["ordered_ids"]
        except Exception:
            raise
        finally:
            harness.m_shutdown()

    def test_import_report_helper_contract(self) -> None:
        """Verify SettingsImportReport records paths and summarizes counts accurately."""
        try:
            report = SettingsImportReport()
            report.m_record("nodes.gate.params.thresh", ImportAction.APPLIED, 1, 1, "x")
            payload = report.m_to_dict()
            assert TransferApiProbe.s_Count(payload, ImportAction.APPLIED) == 1
            assert TransferApiProbe.s_EntryPaths(payload, ImportAction.APPLIED) == [
                "nodes.gate.params.thresh"
            ]
        except Exception:
            raise
        finally:
            pass
