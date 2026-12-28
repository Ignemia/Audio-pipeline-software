"""Unit tests for the audio-only settings export document (Task 21-001A.1)."""

import copy
import json
import re

from src.api import ApiRouteConstants, HttpStatusMapper
from src.config import (
    InMemorySettingsRepository,
    PipelineStateStoreService,
    SettingsExportConstants,
    SettingsExportSections,
    SettingsExportService,
    SettingsJsonKeys,
    SettingsSchemaConstants,
    UserSettingsDocument,
)
from src.dsp_core import StatusCode
from tests.support.export_probe_constants import ExportProbeConstants


class TestSettingsExportService:
    """Export projects the audio setup only, stamps it, and never writes or mutates."""

    def setup_method(self) -> bool:
        """Create export service and initialized in-memory state store."""
        try:
            self.m_service: SettingsExportService = SettingsExportService()
            self.m_store: PipelineStateStoreService = PipelineStateStoreService(
                repository=InMemorySettingsRepository()
            )
            assert self.m_store.m_initialize().m_is_ok()
            return True
        except Exception:
            raise
        finally:
            pass

    def __m_document(self) -> UserSettingsDocument:
        """Return current user settings snapshot from store."""
        try:
            return self.m_store.m_get_document_snapshot()
        except Exception:
            raise
        finally:
            pass

    def test_export_document_is_a_stamped_object_root(self) -> None:
        """Verify exported document is JSON-serializable with version, kind, and timestamp."""
        try:
            result = self.m_service.m_build_export_document(self.__m_document())
            assert result.m_is_ok()
            assert result.m_get_code() == StatusCode.OK
            document = result.m_get_data()
            assert isinstance(document, dict)
            assert json.loads(json.dumps(document)) == document
            assert document[SettingsJsonKeys.SCHEMA_VERSION] == (
                SettingsSchemaConstants.CURRENT_SCHEMA_VERSION
            )
            assert document[SettingsExportConstants.DOCUMENT_KIND] == (
                SettingsExportConstants.DOCUMENT_KIND_VALUE
            )
            assert SettingsExportConstants.EXPORTED_AT_ISO in document
            assert document[SettingsExportConstants.SECTIONS] == (
                SettingsExportSections.s_GetNames(SettingsExportConstants.ALL_SECTIONS)
            )
        except Exception:
            raise
        finally:
            pass

    def test_export_is_audio_only(self) -> None:
        """Verify ephemeral UI layout/session keys are stripped from audio export."""
        try:
            document = self.m_service.m_build_export_document(self.__m_document()).m_get_data()
            assert document is not None
            assert SettingsJsonKeys.UI not in document
            assert SettingsJsonKeys.SAVED_AT_ISO not in document
            graph = document[SettingsJsonKeys.GRAPH]
            assert isinstance(graph, dict)
            assert SettingsJsonKeys.AUDITION not in graph
            assert SettingsJsonKeys.ACTIVE_NODES in graph
            assert SettingsJsonKeys.EDGES in graph
            layout = document[SettingsJsonKeys.LAYOUT]
            assert isinstance(layout, dict)
            assert SettingsJsonKeys.NODE_POSITIONS in layout
        except Exception:
            raise
        finally:
            pass

    def test_sections_match_the_emitted_payload(self) -> None:
        """Verify partial section selection emits only requested section keys."""
        try:
            nodes_only = self.m_service.m_build_export_document(
                self.__m_document(),
                frozenset({SettingsExportSections.NODES}),
            )
            assert nodes_only.m_is_ok()
            payload = nodes_only.m_get_data()
            assert payload is not None
            assert set(payload) == {
                SettingsExportConstants.DOCUMENT_KIND,
                SettingsJsonKeys.SCHEMA_VERSION,
                SettingsJsonKeys.APP_VERSION,
                SettingsExportConstants.EXPORTED_AT_ISO,
                SettingsExportConstants.SECTIONS,
                SettingsJsonKeys.NODES,
            }
            assert payload[SettingsExportConstants.SECTIONS] == [
                SettingsExportSections.NODES.value
            ]
        except Exception:
            raise
        finally:
            pass

    def test_empty_section_selection_is_invalid(self) -> None:
        """Verify empty frozenset section selection returns INVALID_PARAMETER."""
        try:
            result = self.m_service.m_build_export_document(self.__m_document(), frozenset())
            assert result.m_is_err()
            assert result.m_get_code() == StatusCode.INVALID_PARAMETER
            assert result.m_get_message() == SettingsExportConstants.MSG_EMPTY_SECTION
        except Exception:
            raise
        finally:
            pass

    def test_unrecognised_section_selector_is_reported_not_fatal(self) -> None:
        """Verify unrecognised section selector tokens are reported as non-fatal unknowns."""
        try:
            resolved, unknown = SettingsExportSections.s_Resolve(["nodes", "bogus"])
            assert unknown == ["bogus"]
            assert resolved == frozenset({SettingsExportSections.NODES})
            resolved_all, unknown_all = SettingsExportSections.s_Resolve(None)
            assert resolved_all == SettingsExportConstants.ALL_SECTIONS
            assert unknown_all == []
        except Exception:
            raise
        finally:
            pass

    def test_exported_nodes_match_the_document_models(self) -> None:
        """Verify exported node configs match document NodeSettingsModel dicts."""
        try:
            document = self.__m_document()
            payload = self.m_service.m_build_export_document(document).m_get_data()
            assert payload is not None
            exported_nodes = payload[SettingsJsonKeys.NODES]
            assert isinstance(exported_nodes, dict)
            for node_id, model in document.m_get_nodes().items():
                assert exported_nodes[node_id] == model.m_to_dict()
        except Exception:
            raise
        finally:
            pass

    def test_exported_positions_match_the_document_coordinates(self) -> None:
        """Verify exported layout coordinates match NodePosition2D dictionaries."""
        try:
            document = self.__m_document()
            payload = self.m_service.m_build_export_document(document).m_get_data()
            assert payload is not None
            layout = payload[SettingsJsonKeys.LAYOUT]
            assert isinstance(layout, dict)
            positions = layout[SettingsJsonKeys.NODE_POSITIONS]
            assert positions == {
                key: model.m_to_dict() for key, model in document.m_get_node_positions().items()
            }
        except Exception:
            raise
        finally:
            pass

    def test_filename_and_content_disposition_follow_the_templates(self) -> None:
        """Verify deterministic export filename and Content-Disposition header format."""
        try:
            filename = self.m_service.m_build_filename(ExportProbeConstants.FIXED_INSTANT)
            assert filename == ExportProbeConstants.EXPECTED_FILENAME
            assert re.match(ExportProbeConstants.FILENAME_PATTERN, filename)
            header = self.m_service.m_build_content_disposition(
                ExportProbeConstants.FIXED_INSTANT
            )
            assert header == SettingsExportConstants.CONTENT_DISPOSITION_TEMPLATE.format(
                filename=filename
            )
            assert filename in header
            assert header.startswith(
                SettingsExportConstants.CONTENT_DISPOSITION_TEMPLATE.split("{")[0]
            )
        except Exception:
            raise
        finally:
            pass

    def test_filename_suffix_is_bounded_and_slugified(self) -> None:
        """Verify custom export filename suffix sanitizes slashes and enforces length cap."""
        try:
            filename = self.m_service.m_build_filename(
                ExportProbeConstants.FIXED_INSTANT, ExportProbeConstants.RAW_SUFFIX
            )
            assert filename == ExportProbeConstants.EXPECTED_SUFFIXED_FILENAME
        except Exception:
            raise
        finally:
            pass

    def __m_empty(self, value: object) -> int:
        """Clear every dict and list inside value, innermost first; return the count cleared."""
        try:
            if not isinstance(value, (dict, list)):
                return 0
            children = value.values() if isinstance(value, dict) else value
            cleared = sum(self.__m_empty(child) for child in children)
            value.clear()
            return cleared + 1
        except Exception:
            raise
        finally:
            pass

    def test_changing_the_payload_leaves_the_document_unchanged(self) -> None:
        """Verify the export payload shares no container with the settings document."""
        try:
            document = self.__m_document()
            before = copy.deepcopy(document.m_to_dict())
            payload = self.m_service.m_build_export_document(document).m_get_data()
            assert payload is not None
            assert self.__m_empty(payload) > 1
            assert document.m_to_dict() == before
        except Exception:
            raise
        finally:
            pass

    def test_export_message_never_maps_to_http_404(self) -> None:
        """Verify export service error constants never trigger HTTP 404 mapping."""
        try:
            result = self.m_service.m_build_export_document(self.__m_document())
            assert HttpStatusMapper.s_MapStatus(result) != ExportProbeConstants.MISSING_PATH_STATUS
            for message in (
                result.m_get_message(),
                SettingsExportConstants.MSG_MISSING_SECTION,
                SettingsExportConstants.MSG_EMPTY_SECTION,
                SettingsExportConstants.MSG_UNKNOWN_SECTION,
            ):
                assert ApiRouteConstants.NOT_FOUND_TOKEN not in message.lower()
        except Exception:
            raise
        finally:
            pass
