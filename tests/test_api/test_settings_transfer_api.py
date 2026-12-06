"""API integration for Task 21-001A: GET /api/settings/export and POST /api/settings/import."""

from pathlib import Path

from src.api import ApiResponseKeys, ApiRouteConstants
from src.config import (
    ImportAction,
    ImportReportJsonKeys,
    SettingsExportConstants,
    SettingsExportSections,
    SettingsImportConstants,
    SettingsJsonKeys,
    SettingsSchemaConstants,
)
from src.dsp_core import NodeIds
from tests.support.m11_gate_api_harness import M11GateApiHarness
from tests.support.transfer_api_constants import TransferApiConstants
from tests.support.transfer_api_probe import TransferApiProbe


class TestSettingsTransferApi:
    """Export and import endpoints, route registration, and clean roundtrip behavior."""

    def test_export_route_returns_the_stamped_audio_document(self, tmp_path: Path) -> None:
        """Verify GET /api/settings/export returns stamped document and Content-Disposition."""
        harness = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            code, body = harness.m_request_json("GET", ApiRouteConstants.ROUTE_SETTINGS_EXPORT)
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
            assert data[ApiResponseKeys.SECTIONS] == SettingsExportSections.s_GetNames(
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
        except Exception:
            raise
        finally:
            harness.m_shutdown()

    def test_export_is_audio_only_and_never_mutates_the_store(self, tmp_path: Path) -> None:
        """Verify GET /api/settings/export omits UI state and leaves store revision untouched."""
        harness = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            status_before = harness.m_state_store.m_get_sync_status()
            code, settings_before = harness.m_request_json(
                "GET", ApiRouteConstants.ROUTE_SETTINGS
            )
            assert code == TransferApiConstants.HTTP_OK
            code, body = harness.m_request_json("GET", ApiRouteConstants.ROUTE_SETTINGS_EXPORT)
            assert code == TransferApiConstants.HTTP_OK
            document = body["data"][ApiResponseKeys.DOCUMENT]
            assert SettingsJsonKeys.UI not in document
            assert SettingsJsonKeys.SAVED_AT_ISO not in document
            assert SettingsExportConstants.EXPORTED_AT_ISO in document
            assert SettingsJsonKeys.AUDITION not in document[SettingsJsonKeys.GRAPH]
            assert document[SettingsJsonKeys.NODES] == settings_before["data"][
                ApiResponseKeys.SETTINGS
            ][SettingsJsonKeys.NODES]
            _, settings_after = harness.m_request_json(
                "GET", ApiRouteConstants.ROUTE_SETTINGS
            )
            assert settings_after == settings_before
            status_after = harness.m_state_store.m_get_sync_status()
            assert status_after.m_get_revision() == status_before.m_get_revision()
            assert status_after.m_get_save_count() == status_before.m_get_save_count()
        except Exception:
            raise
        finally:
            harness.m_shutdown()

    def test_both_new_routes_are_registered_once(self, tmp_path: Path) -> None:
        """Verify export and import route templates register cleanly once each."""
        harness = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            templates = TransferApiProbe.s_RouteTemplates(harness.m_router)
            assert templates.count(ApiRouteConstants.ROUTE_SETTINGS_EXPORT) == 1
            assert templates.count(ApiRouteConstants.ROUTE_SETTINGS_IMPORT) == 1
            assert harness.m_router.m_get_route_count() == len(templates)
        except Exception:
            raise
        finally:
            harness.m_shutdown()

    def test_verb_and_path_guards_hold(self, tmp_path: Path) -> None:
        """Verify unsupported verbs and unknown subpaths return 405 / 404."""
        harness = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert (
                harness.m_request_json("POST", ApiRouteConstants.ROUTE_SETTINGS_EXPORT, {})[0]
                == TransferApiConstants.HTTP_METHOD_NOT_ALLOWED
            )
            assert (
                harness.m_request_json("PUT", ApiRouteConstants.ROUTE_SETTINGS_IMPORT, {})[0]
                == TransferApiConstants.HTTP_METHOD_NOT_ALLOWED
            )
            assert (
                harness.m_request_json(
                    "GET", f"{ApiRouteConstants.ROUTE_SETTINGS_EXPORT}/extra"
                )[0]
                == TransferApiConstants.HTTP_NOT_FOUND
            )
        except Exception:
            raise
        finally:
            harness.m_shutdown()

    def test_export_then_import_roundtrip_is_clean(self, tmp_path: Path) -> None:
        """Verify importing a fresh export succeeds with zero clamps/rejections & matches."""
        harness = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            document = harness.m_request_json(
                "GET", ApiRouteConstants.ROUTE_SETTINGS_EXPORT
            )[1]["data"][ApiResponseKeys.DOCUMENT]
            code, body = harness.m_request_json(
                "POST", ApiRouteConstants.ROUTE_SETTINGS_IMPORT, document
            )
            assert code == TransferApiConstants.HTTP_OK
            assert body["success"] is True
            assert body["message"] == SettingsImportConstants.MSG_IMPORT_OK
            data = body["data"]
            report = data[ApiResponseKeys.REPORT]
            assert TransferApiProbe.s_Count(report, ImportAction.CLAMPED) == 0
            assert TransferApiProbe.s_Count(report, ImportAction.REJECTED) == 0
            assert TransferApiProbe.s_Count(report, ImportAction.APPLIED) > 0
            assert data[ApiResponseKeys.LIVE_APPLIED] is True
            assert data[ApiResponseKeys.PERSISTED] is True
            assert ApiResponseKeys.SETTINGS in data
            assert ApiResponseKeys.SETTINGS_STATUS in data
            assert ApiResponseKeys.HYDRATION in data
            re_exported = harness.m_request_json(
                "GET", ApiRouteConstants.ROUTE_SETTINGS_EXPORT
            )[1]["data"][ApiResponseKeys.DOCUMENT]
            assert TransferApiProbe.s_WithoutTimestamp(re_exported) == (
                TransferApiProbe.s_WithoutTimestamp(document)
            )
        except Exception:
            raise
        finally:
            harness.m_shutdown()

    def test_gate_only_file_keeps_every_other_node_at_its_current_value(
        self, tmp_path: Path
    ) -> None:
        """Verify partial node import merges gate without overwriting sibling nodes."""
        harness = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            current = harness.m_request_json("GET", ApiRouteConstants.ROUTE_SETTINGS)[1][
                "data"
            ][ApiResponseKeys.SETTINGS]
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
            code, body = harness.m_request_json(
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
            assert TransferApiProbe.s_Count(report, ImportAction.APPLIED) == 1
            live_gate = harness.m_graph.m_get_node(NodeIds.GATE).m_get_data()
            assert live_gate is not None
            assert (
                live_gate.m_get_parameter(TransferApiConstants.GATE_PARAM_KEY).m_get_data()
                == TransferApiConstants.TUNED_GATE_THRESH
            )
        except Exception:
            raise
        finally:
            harness.m_shutdown()

    def test_stripped_file_keeps_missing_sections_and_nodes(self, tmp_path: Path) -> None:
        """Verify missing nodes and global keys stay at their current saved values."""
        harness = M11GateApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            document = harness.m_request_json(
                "GET", ApiRouteConstants.ROUTE_SETTINGS_EXPORT
            )[1]["data"][ApiResponseKeys.DOCUMENT]
            current = harness.m_request_json("GET", ApiRouteConstants.ROUTE_SETTINGS)[1][
                "data"
            ][ApiResponseKeys.SETTINGS]
            stripped_nodes = dict(document[SettingsJsonKeys.NODES])
            stripped_nodes.pop(NodeIds.LIMITER, None)
            stripped_global = dict(document[SettingsJsonKeys.GLOBAL])
            stripped_global.pop(SettingsJsonKeys.BUFFER_SIZE, None)
            payload = dict(document)
            payload[SettingsJsonKeys.NODES] = stripped_nodes
            payload[SettingsJsonKeys.GLOBAL] = stripped_global
            code, body = harness.m_request_json(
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
            assert (
                body["data"][ApiResponseKeys.REPORT][ImportReportJsonKeys.SUMMARY][
                    ImportAction.REJECTED.value
                ]
                == 0
            )
        except Exception:
            raise
        finally:
            harness.m_shutdown()
