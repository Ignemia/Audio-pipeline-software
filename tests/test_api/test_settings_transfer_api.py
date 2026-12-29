"""API integration for Task 21-001A: GET /api/settings/export and POST /api/settings/import."""

import copy
from http import HTTPStatus
from pathlib import Path

from src.api import ApiResponseKeys, ApiRouteConstants
from src.api.controller_constants import ControllerConstants
from src.config import (
    ImportAction,
    ImportReportJsonKeys,
    SettingsExportConstants,
    SettingsImportConstants,
    SettingsJsonKeys,
    SettingsSchemaConstants,
    StateStoreJsonKeys,
)
from src.dsp_core import NodeIds
from tests.support.api_harness import ApiHarness
from tests.support.sync_status_probe import SyncStatusProbe
from tests.support.transfer_api_constants import TransferApiConstants
from tests.support.transfer_api_probe import TransferApiProbe


class TestSettingsTransferApi:
    """Export and import endpoints, route registration, and clean roundtrip behavior."""

    def test_export_route_returns_the_stamped_audio_document(self, tmp_path: Path) -> None:
        """Verify GET /api/settings/export returns stamped document and Content-Disposition."""
        harness = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            code, body = harness.m_request_json("GET", ApiRouteConstants.ROUTE_SETTINGS_EXPORT)
            assert code == HTTPStatus.OK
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
            assert data[ApiResponseKeys.SECTIONS] == list(SettingsExportConstants.SECTION_NAMES)
            filename = data[ApiResponseKeys.FILENAME]
            assert filename.startswith(TransferApiConstants.FILENAME_PREFIX)
            assert data[ApiResponseKeys.DOWNLOAD_HEADERS] == {
                ControllerConstants.HEADER_CONTENT_DISPOSITION: (
                    ControllerConstants.CONTENT_DISPOSITION_TEMPLATE.format(filename=filename)
                )
            }
        except Exception:
            raise
        finally:
            harness.m_shutdown()

    def test_export_is_audio_only_and_never_mutates_the_store(self, tmp_path: Path) -> None:
        """Verify GET /api/settings/export omits UI state and leaves store revision untouched."""
        harness = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            status_before = harness.m_state_store.m_get_sync_status()
            code, settings_before = harness.m_request_json("GET", ApiRouteConstants.ROUTE_SETTINGS)
            assert code == HTTPStatus.OK
            code, body = harness.m_request_json("GET", ApiRouteConstants.ROUTE_SETTINGS_EXPORT)
            assert code == HTTPStatus.OK
            document = body["data"][ApiResponseKeys.DOCUMENT]
            assert SettingsJsonKeys.UI not in document
            assert SettingsJsonKeys.SAVED_AT_ISO not in document
            assert SettingsExportConstants.EXPORTED_AT_ISO in document
            assert SettingsJsonKeys.AUDITION not in document[SettingsJsonKeys.GRAPH]
            expected_nodes = copy.deepcopy(
                settings_before["data"][ApiResponseKeys.SETTINGS][SettingsJsonKeys.NODES]
            )
            for node_id, local_keys in SettingsExportConstants.LOCAL_PARAMS.items():
                for key in local_keys:
                    del expected_nodes[node_id][SettingsJsonKeys.PARAMS][key]
            assert document[SettingsJsonKeys.NODES] == expected_nodes
            _, settings_after = harness.m_request_json("GET", ApiRouteConstants.ROUTE_SETTINGS)
            assert settings_after == settings_before
            status_after = harness.m_state_store.m_get_sync_status()
            assert SyncStatusProbe.s_Revision(status_after) == (
                SyncStatusProbe.s_Revision(status_before)
            )
            assert SyncStatusProbe.s_SaveCount(status_after) == (
                SyncStatusProbe.s_SaveCount(status_before)
            )
        except Exception:
            raise
        finally:
            harness.m_shutdown()

    def test_both_new_routes_are_registered_once(self, tmp_path: Path) -> None:
        """Verify export and import route templates register cleanly once each."""
        harness = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            templates = TransferApiProbe.s_RouteTemplates(harness.m_router)
            assert templates.count(ApiRouteConstants.ROUTE_SETTINGS_EXPORT) == 1
            assert templates.count(ApiRouteConstants.ROUTE_SETTINGS_IMPORT) == 1
        except Exception:
            raise
        finally:
            harness.m_shutdown()

    def test_verb_and_path_guards_hold(self, tmp_path: Path) -> None:
        """Verify unsupported verbs and unknown subpaths return 405 / 404."""
        harness = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            assert (
                harness.m_request_json("POST", ApiRouteConstants.ROUTE_SETTINGS_EXPORT, {})[0]
                == HTTPStatus.METHOD_NOT_ALLOWED
            )
            assert (
                harness.m_request_json("PUT", ApiRouteConstants.ROUTE_SETTINGS_IMPORT, {})[0]
                == HTTPStatus.METHOD_NOT_ALLOWED
            )
            assert (
                harness.m_request_json("GET", f"{ApiRouteConstants.ROUTE_SETTINGS_EXPORT}/extra")[0]
                == HTTPStatus.NOT_FOUND
            )
        except Exception:
            raise
        finally:
            harness.m_shutdown()

    def test_export_then_import_roundtrip_is_clean(self, tmp_path: Path) -> None:
        """Verify importing a fresh export succeeds with zero clamps/rejections & matches."""
        harness = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            document = harness.m_request_json("GET", ApiRouteConstants.ROUTE_SETTINGS_EXPORT)[1][
                "data"
            ][ApiResponseKeys.DOCUMENT]
            code, body = harness.m_request_json(
                "POST", ApiRouteConstants.ROUTE_SETTINGS_IMPORT, document
            )
            assert code == HTTPStatus.OK
            assert body["success"] is True
            assert body["message"] == SettingsImportConstants.MSG_IMPORT_OK
            data = body["data"]
            report = data[SettingsImportConstants.REPORT]
            assert TransferApiProbe.s_Count(report, ImportAction.CLAMPED) == 0
            assert TransferApiProbe.s_Count(report, ImportAction.REJECTED) == 0
            assert TransferApiProbe.s_Count(report, ImportAction.APPLIED) > 0
            assert data[StateStoreJsonKeys.LIVE_APPLIED] is True
            assert data[StateStoreJsonKeys.PERSISTED] is True
            assert ApiResponseKeys.SETTINGS in data
            assert StateStoreJsonKeys.SETTINGS_STATUS in data
            assert StateStoreJsonKeys.HYDRATION in data
            re_exported = harness.m_request_json("GET", ApiRouteConstants.ROUTE_SETTINGS_EXPORT)[1][
                "data"
            ][ApiResponseKeys.DOCUMENT]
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
        harness = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            current = harness.m_request_json("GET", ApiRouteConstants.ROUTE_SETTINGS)[1]["data"][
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
            code, body = harness.m_request_json(
                "POST", ApiRouteConstants.ROUTE_SETTINGS_IMPORT, payload
            )
            assert code == HTTPStatus.OK
            merged = body["data"][ApiResponseKeys.SETTINGS]
            current_nodes = current[SettingsJsonKeys.NODES]
            merged_nodes = merged[SettingsJsonKeys.NODES]
            assert (
                merged_nodes[NodeIds.GATE][SettingsJsonKeys.PARAMS][
                    TransferApiConstants.GATE_PARAM_KEY
                ]
                == TransferApiConstants.TUNED_GATE_THRESH
            )
            assert set(merged_nodes) == set(current_nodes)
            for node_id in set(current_nodes) - {NodeIds.GATE}:
                assert merged_nodes[node_id] == current_nodes[node_id], node_id
            assert merged[SettingsJsonKeys.GRAPH] == current[SettingsJsonKeys.GRAPH]
            assert merged[SettingsJsonKeys.UI] == current[SettingsJsonKeys.UI]
            report = body["data"][SettingsImportConstants.REPORT]
            assert TransferApiProbe.s_Count(report, ImportAction.APPLIED) == 1
            live_gate = harness.m_graph.m_get_node(NodeIds.GATE).m_get_data()
            assert live_gate is not None
            assert (
                live_gate.m_parameters[TransferApiConstants.GATE_PARAM_KEY]
                == TransferApiConstants.TUNED_GATE_THRESH
            )
        except Exception:
            raise
        finally:
            harness.m_shutdown()

    def test_stripped_file_keeps_missing_sections_and_nodes(self, tmp_path: Path) -> None:
        """Verify missing nodes and global keys stay at their current saved values."""
        harness = ApiHarness(tmp_path / "cfg", tmp_path / "rec")
        try:
            document = harness.m_request_json("GET", ApiRouteConstants.ROUTE_SETTINGS_EXPORT)[1][
                "data"
            ][ApiResponseKeys.DOCUMENT]
            current = harness.m_request_json("GET", ApiRouteConstants.ROUTE_SETTINGS)[1]["data"][
                ApiResponseKeys.SETTINGS
            ]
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
            assert code == HTTPStatus.OK
            merged = body["data"][ApiResponseKeys.SETTINGS]
            assert (
                merged[SettingsJsonKeys.NODES][NodeIds.LIMITER]
                == current[SettingsJsonKeys.NODES][NodeIds.LIMITER]
            )
            assert (
                merged[SettingsJsonKeys.GLOBAL][SettingsJsonKeys.BUFFER_SIZE]
                == current[SettingsJsonKeys.GLOBAL][SettingsJsonKeys.BUFFER_SIZE]
            )
            assert (
                body["data"][SettingsImportConstants.REPORT][ImportReportJsonKeys.SUMMARY][
                    ImportAction.REJECTED.value
                ]
                == 0
            )
        except Exception:
            raise
        finally:
            harness.m_shutdown()
